import React, { useState, useEffect } from 'react';
import { getSystemHealth, SystemHealth } from '../services/api';

const SystemStatus: React.FC = () => {
    const [health, setHealth] = useState<SystemHealth | null>(null);

    useEffect(() => {
        const fetchHealth = async () => {
            try {
                const systemHealth = await getSystemHealth();
                setHealth(systemHealth);
            } catch (error) {
                console.error('Failed to fetch system health:', error);
            }
        };

        fetchHealth();
        const interval = setInterval(fetchHealth, 3000);

        return () => clearInterval(interval);
    }, []);

    const services = [
        { name: 'ZooKeeper', key: 'zookeeper', icon: '🔧' },
        { name: 'Kafka', key: 'kafka', icon: '📨' },
        { name: 'Backend', key: 'backend', icon: '⚙️' },
        { name: 'Prometheus', key: 'prometheus', icon: '📊' },
        { name: 'Grafana', key: 'grafana', icon: '📈' },
    ];

    const getStatusColor = (status: string) => {
        switch (status) {
            case 'healthy':
            case 'connected':
                return 'status-healthy';
            case 'unhealthy':
            case 'error':
                return 'status-unhealthy';
            default:
                return 'status-unknown';
        }
    };

    const getStatusIcon = (status: string) => {
        switch (status) {
            case 'healthy':
            case 'connected':
                return '🟢';
            case 'unhealthy':
            case 'error':
                return '🔴';
            default:
                return '🟡';
        }
    };

    return (
        <div className="system-status-container">
            <h2>💚 시스템 상태</h2>

            <div className="services-grid">
                {services.map((service) => {
                    const serviceData = health?.services?.[service.key];
                    const status = serviceData?.status || 'unknown';

                    return (
                        <div key={service.key} className={`service-card ${getStatusColor(status)}`}>
                            <div className="service-header">
                                <span className="service-icon">{service.icon}</span>
                                <span className="service-name">{service.name}</span>
                            </div>
                            <div className="service-status">
                                <span className="status-indicator">{getStatusIcon(status)}</span>
                                <span className="status-text">{status}</span>
                            </div>
                            {serviceData?.uptime && (
                                <div className="service-uptime">
                                    Uptime: {Math.floor(serviceData.uptime / 60)}분
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>

            <div className="system-info">
                <div className="info-item">
                    <span className="info-label">모니터링 중인 서비스</span>
                    <span className="info-value">{services.length}개</span>
                </div>
                <div className="info-item">
                    <span className="info-label">정상 서비스</span>
                    <span className="info-value">
                        {health ?
                            Object.values(health.services).filter(s => s.status === 'healthy').length : 0}개
                    </span>
                </div>
            </div>
        </div>
    );
};

export default SystemStatus;
