import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Area, AreaChart } from 'recharts';

interface MLAnomaly {
    timestamp: string;
    sensor_id: string;
    temperature: number;
    humidity: number;
    pressure: number;
    anomaly_score: number;
}

interface MLStats {
    total_readings: number;
    total_anomalies: number;
    anomaly_rate: number;
    model_threshold: number;
    model_trained: boolean;
}

const MLDashboard: React.FC = () => {
    const [anomalies, setAnomalies] = useState<MLAnomaly[]>([]);
    const [stats, setStats] = useState<MLStats | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchMLData = async () => {
            try {
                // 이상탐지 결과 조회
                const anomaliesRes = await axios.get('/api/ml/predictions');
                setAnomalies(anomaliesRes.data.anomalies || []);

                // 통계 조회
                const statsRes = await axios.get('/api/ml/statistics');
                setStats(statsRes.data);

                setLoading(false);
            } catch (error) {
                console.error('Failed to fetch ML data:', error);
                setLoading(false);
            }
        };

        fetchMLData();
        const interval = setInterval(fetchMLData, 3000); // 3초마다

        return () => clearInterval(interval);
    }, []);

    if (loading) {
        return <div className="loading">ML 데이터 로딩 중...</div>;
    }

    // 이상 점수 차트 데이터
    const anomalyScoreData = anomalies.slice(0, 20).reverse().map((item) => ({
        time: new Date(item.timestamp).toLocaleTimeString('ko-KR', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        }),
        score: (item.anomaly_score * 100).toFixed(1),
        threshold: stats?.model_threshold ? stats.model_threshold * 100 : 70
    }));

    return (
        <div className="ml-dashboard-container">
            <div className="ml-header">
                <h2>🤖 머신러닝 이상탐지</h2>
                {stats && (
                    <div className="model-status">
                        <span className={`status-badge ${stats.model_trained ? 'trained' : 'untrained'}`}>
                            {stats.model_trained ? '✅ 모델 학습됨' : '⏳ 학습 중'}
                        </span>
                    </div>
                )}
            </div>

            {/* 통계 카드 */}
            {stats && (
                <div className="ml-stats-grid">
                    <div className="ml-stat-card">
                        <div className="stat-icon">📊</div>
                        <div className="stat-info">
                            <div className="stat-label">24시간 총 측정</div>
                            <div className="stat-value">{stats.total_readings.toLocaleString()}</div>
                        </div>
                    </div>

                    <div className="ml-stat-card anomaly">
                        <div className="stat-icon">🚨</div>
                        <div className="stat-info">
                            <div className="stat-label">감지된 이상</div>
                            <div className="stat-value">{stats.total_anomalies.toLocaleString()}</div>
                        </div>
                    </div>

                    <div className="ml-stat-card rate">
                        <div className="stat-icon">📈</div>
                        <div className="stat-info">
                            <div className="stat-label">이상 비율</div>
                            <div className="stat-value">{stats.anomaly_rate.toFixed(2)}%</div>
                        </div>
                    </div>

                    <div className="ml-stat-card threshold">
                        <div className="stat-icon">🎯</div>
                        <div className="stat-info">
                            <div className="stat-label">임계값</div>
                            <div className="stat-value">{((stats.model_threshold || 0.7) * 100).toFixed(0)}%</div>
                        </div>
                    </div>
                </div>
            )}

            {/* 이상 점수 차트 */}
            {anomalyScoreData.length > 0 && (
                <div className="ml-chart-section">
                    <h3>실시간 이상 점수</h3>
                    <ResponsiveContainer width="100%" height={300}>
                        <AreaChart data={anomalyScoreData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                            <XAxis dataKey="time" stroke="#888" />
                            <YAxis stroke="#888" domain={[0, 100]} label={{ value: '점수 (%)', angle: -90, position: 'insideLeft' }} />
                            <Tooltip
                                contentStyle={{
                                    backgroundColor: '#1a1a2e',
                                    border: '1px solid #16213e',
                                    borderRadius: '8px'
                                }}
                            />
                            <Legend />
                            <Area
                                type="monotone"
                                dataKey="threshold"
                                stroke="#ffe66d"
                                fill="rgba(255, 230, 109, 0.1)"
                                strokeDasharray="5 5"
                                name="임계값"
                            />
                            <Area
                                type="monotone"
                                dataKey="score"
                                stroke="#ff6b6b"
                                fill="rgba(255, 107, 107, 0.3)"
                                name="이상 점수"
                            />
                        </AreaChart>
                    </ResponsiveContainer>
                </div>
            )}

            {/* 최근 이상 목록 */}
            <div className="ml-anomalies-section">
                <h3>최근 감지된 이상 ({anomalies.length}개)</h3>
                {anomalies.length === 0 ? (
                    <div className="no-anomalies-ml">
                        <div className="no-anomalies-icon">✨</div>
                        <p>감지된 이상이 없습니다</p>
                    </div>
                ) : (
                    <div className="anomalies-table">
                        <table>
                            <thead>
                                <tr>
                                    <th>시간</th>
                                    <th>센서 ID</th>
                                    <th>온도</th>
                                    <th>습도</th>
                                    <th>압력</th>
                                    <th>이상 점수</th>
                                </tr>
                            </thead>
                            <tbody>
                                {anomalies.slice(0, 10).map((anomaly, index) => (
                                    <tr key={index} className={anomaly.anomaly_score > 0.85 ? 'high-risk' : ''}>
                                        <td>{new Date(anomaly.timestamp).toLocaleString('ko-KR')}</td>
                                        <td><span className="sensor-badge">{anomaly.sensor_id}</span></td>
                                        <td>{anomaly.temperature.toFixed(1)}°C</td>
                                        <td>{anomaly.humidity.toFixed(1)}%</td>
                                        <td>{anomaly.pressure.toFixed(1)} hPa</td>
                                        <td>
                                            <span className="score-badge" style={{
                                                background: anomaly.anomaly_score > 0.85 ? '#ff6b6b' : '#ffe66d',
                                                color: anomaly.anomaly_score > 0.85 ? 'white' : '#333'
                                            }}>
                                                {(anomaly.anomaly_score * 100).toFixed(1)}%
                                            </span>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>

            {/* 모델 정보 */}
            <div className="ml-model-info">
                <h3>모델 정보</h3>
                <div className="model-details">
                    <div className="model-detail-item">
                        <span className="detail-label">알고리즘:</span>
                        <span className="detail-value">Isolation Forest</span>
                    </div>
                    <div className="model-detail-item">
                        <span className="detail-label">특징(Features):</span>
                        <span className="detail-value">온도, 습도, 압력</span>
                    </div>
                    <div className="model-detail-item">
                        <span className="detail-label">학습 방식:</span>
                        <span className="detail-value">비지도 학습 (Unsupervised)</span>
                    </div>
                    <div className="model-detail-item">
                        <span className="detail-label">업데이트:</span>
                        <span className="detail-value">실시간 스트리밍</span>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default MLDashboard;
