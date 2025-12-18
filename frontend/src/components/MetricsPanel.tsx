import React, { useState, useEffect } from 'react';
import { getSensorLatest, SensorData } from '../services/api';

const MetricsPanel: React.FC = () => {
    const [latest, setLatest] = useState<SensorData | null>(null);
    const [stats, setStats] = useState({
        requests: 0,
        avgTemp: 0,
        uptimeSeconds: 0,
    });

    useEffect(() => {
        const fetchLatest = async () => {
            try {
                const data = await getSensorLatest();
                setLatest(data);

                // 통계 업데이트 (시뮬레이션)
                setStats((prev) => ({
                    requests: prev.requests + 1,
                    avgTemp: data.temperature,
                    uptimeSeconds: prev.uptimeSeconds + 2,
                }));
            } catch (error) {
                console.error('Failed to fetch latest data:', error);
            }
        };

        fetchLatest();
        const interval = setInterval(fetchLatest, 2000);

        return () => clearInterval(interval);
    }, []);

    const formatUptime = (seconds: number) => {
        const minutes = Math.floor(seconds / 60);
        const hours = Math.floor(minutes / 60);
        if (hours > 0) return `${hours}시간 ${minutes % 60}분`;
        return `${minutes}분 ${seconds % 60}초`;
    };

    return (
        <div className="metrics-panel-container">
            <h2>📈 실시간 메트릭</h2>

            <div className="metrics-grid">
                <div className="metric-card">
                    <div className="metric-icon">🔢</div>
                    <div className="metric-info">
                        <div className="metric-label">API 요청 수</div>
                        <div className="metric-value">{stats.requests.toLocaleString()}</div>
                    </div>
                </div>

                <div className="metric-card">
                    <div className="metric-icon">⏱️</div>
                    <div className="metric-info">
                        <div className="metric-label">평균 응답 시간</div>
                        <div className="metric-value">~50ms</div>
                    </div>
                </div>

                <div className="metric-card">
                    <div className="metric-icon">📊</div>
                    <div className="metric-info">
                        <div className="metric-label">메시지 처리율</div>
                        <div className="metric-value">100%</div>
                    </div>
                </div>

                <div className="metric-card">
                    <div className="metric-icon">⏰</div>
                    <div className="metric-info">
                        <div className="metric-label">시스템 가동 시간</div>
                        <div className="metric-value">{formatUptime(stats.uptimeSeconds)}</div>
                    </div>
                </div>
            </div>

            {latest && (
                <div className="current-readings">
                    <h3>현재 센서 값</h3>
                    <div className="readings-grid">
                        <div className="reading-item">
                            <span className="reading-label">🌡️ 온도</span>
                            <span className="reading-value">{latest.temperature.toFixed(2)}°C</span>
                        </div>
                        <div className="reading-item">
                            <span className="reading-label">💧 습도</span>
                            <span className="reading-value">{latest.humidity.toFixed(2)}%</span>
                        </div>
                        <div className="reading-item">
                            <span className="reading-label">🌀 압력</span>
                            <span className="reading-value">{latest.pressure.toFixed(2)} hPa</span>
                        </div>
                    </div>
                    <div className="last-update">
                        마지막 업데이트: {new Date(latest.timestamp).toLocaleString('ko-KR')}
                    </div>
                </div>
            )}
        </div>
    );
};

export default MetricsPanel;
