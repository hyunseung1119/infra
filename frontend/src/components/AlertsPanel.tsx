import React, { useState, useEffect } from 'react';
import axios from 'axios';

interface Alert {
    name: string;
    severity: string;
    sensor_id: string;
    description: string;
    starts_at: string;
    status: string;
}

const AlertsPanel: React.FC = () => {
    const [alerts, setAlerts] = useState<Alert[]>([]);
    const [total, setTotal] = useState(0);

    useEffect(() => {
        const fetchAlerts = async () => {
            try {
                const response = await axios.get('/api/alerts');
                setAlerts(response.data.alerts || []);
                setTotal(response.data.total || 0);
            } catch (error) {
                console.error('Failed to fetch alerts:', error);
            }
        };

        fetchAlerts();
        const interval = setInterval(fetchAlerts, 5000); // 5초마다

        return () => clearInterval(interval);
    }, []);

    const getSeverityColor = (severity: string) => {
        switch (severity) {
            case 'critical':
                return 'severity-critical';
            case 'warning':
                return 'severity-warning';
            default:
                return 'severity-info';
        }
    };

    const getSeverityIcon = (severity: string) => {
        switch (severity) {
            case 'critical':
                return '🚨';
            case 'warning':
                return '⚠️';
            default:
                return 'ℹ️';
        }
    };

    const formatTime = (isoString: string) => {
        try {
            return new Date(isoString).toLocaleString('ko-KR');
        } catch {
            return isoString;
        }
    };

    return (
        <div className="alerts-panel-container">
            <div className="alerts-header">
                <h2>🔔 실시간 알림</h2>
                <div className="alerts-count">
                    {total > 0 ? (
                        <span className="count-badge active">{total}개 활성</span>
                    ) : (
                        <span className="count-badge normal">정상</span>
                    )}
                </div>
            </div>

            {total === 0 ? (
                <div className="no-alerts">
                    <div className="no-alerts-icon">✅</div>
                    <p>모든 센서가 정상 범위 내에 있습니다</p>
                </div>
            ) : (
                <div className="alerts-list">
                    {alerts.map((alert, index) => (
                        <div key={index} className={`alert-item ${getSeverityColor(alert.severity)}`}>
                            <div className="alert-icon">{getSeverityIcon(alert.severity)}</div>
                            <div className="alert-content">
                                <div className="alert-title">
                                    {alert.name}
                                    <span className="alert-sensor">{alert.sensor_id}</span>
                                </div>
                                <div className="alert-description">{alert.description}</div>
                                <div className="alert-time">{formatTime(alert.starts_at)}</div>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            <div className="thresholds-info">
                <h3>임계값 설정</h3>
                <div className="threshold-grid">
                    <div className="threshold-item">
                        <span className="threshold-label">🌡️ 온도</span>
                        <span className="threshold-value">18-30°C (정상)</span>
                    </div>
                    <div className="threshold-item">
                        <span className="threshold-label">💧 습도</span>
                        <span className="threshold-value">35-75% (정상)</span>
                    </div>
                    <div className="threshold-item">
                        <span className="threshold-label">🌀 압력</span>
                        <span className="threshold-value">985-1025 hPa (정상)</span>
                    </div>
                </div>
                <div className="email-notice">
                    📧 임계값 초과 시 <strong>dnclgk9@p6ix.co.kr</strong>로 이메일 알림 발송
                </div>
            </div>
        </div>
    );
};

export default AlertsPanel;
