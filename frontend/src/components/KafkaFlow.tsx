import React, { useState, useEffect } from 'react';
import { getKafkaStatus, KafkaStatus } from '../services/api';

const KafkaFlow: React.FC = () => {
    const [status, setStatus] = useState<KafkaStatus | null>(null);
    const [messageCount, setMessageCount] = useState(0);
    const [animating, setAnimating] = useState(false);

    useEffect(() => {
        const fetchStatus = async () => {
            try {
                const kafkaStatus = await getKafkaStatus();
                setStatus(kafkaStatus);
            } catch (error) {
                console.error('Failed to fetch Kafka status:', error);
            }
        };

        fetchStatus();
        const interval = setInterval(fetchStatus, 5000);

        return () => clearInterval(interval);
    }, []);

    // 메시지 애니메이션 효과
    useEffect(() => {
        const messageInterval = setInterval(() => {
            setAnimating(true);
            setMessageCount((prev) => prev + 1);
            setTimeout(() => setAnimating(false), 800);
        }, 1000);

        return () => clearInterval(messageInterval);
    }, []);

    const isConnected = status?.status === 'connected';

    return (
        <div className="kafka-flow-container">
            <h2>🔄 Kafka 메시지 흐름</h2>

            <div className="flow-diagram">
                <div className="flow-node simulator">
                    <div className="node-icon">📡</div>
                    <div className="node-label">IoT Simulator</div>
                    <div className="node-status active">활성</div>
                </div>

                <div className={`flow-arrow ${animating ? 'flowing' : ''}`}>
                    <div className="arrow-line"></div>
                    <div className="arrow-head">→</div>
                    {animating && <div className="message-dot"></div>}
                </div>

                <div className={`flow-node kafka ${isConnected ? 'connected' : 'disconnected'}`}>
                    <div className="node-icon">📨</div>
                    <div className="node-label">Kafka</div>
                    <div className="node-status">{isConnected ? '연결됨' : '연결 끊김'}</div>
                    {status?.topic && <div className="node-info">토픽: {status.topic}</div>}
                </div>

                <div className={`flow-arrow ${animating ? 'flowing' : ''}`}>
                    <div className="arrow-line"></div>
                    <div className="arrow-head">→</div>
                    {animating && <div className="message-dot"></div>}
                </div>

                <div className="flow-node consumer">
                    <div className="node-icon">⚙️</div>
                    <div className="node-label">Consumer</div>
                    <div className="node-status active">처리 중</div>
                </div>
            </div>

            <div className="flow-stats">
                <div className="stat-card">
                    <div className="stat-label">총 메시지</div>
                    <div className="stat-value">{messageCount.toLocaleString()}</div>
                </div>
                <div className="stat-card">
                    <div className="stat-label">초당 메시지</div>
                    <div className="stat-value">~1 msg/s</div>
                </div>
                <div className="stat-card">
                    <div className="stat-label">Broker</div>
                    <div className="stat-value">{status?.broker || 'N/A'}</div>
                </div>
            </div>
        </div>
    );
};

export default KafkaFlow;
