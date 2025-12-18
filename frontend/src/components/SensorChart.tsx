import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { getSensorHistory, SensorData } from '../services/api';

const SensorChart: React.FC = () => {
    const [data, setData] = useState<SensorData[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchData = async () => {
            try {
                const history = await getSensorHistory(60); // 최근 60개
                setData(history);
                setLoading(false);
            } catch (error) {
                console.error('Failed to fetch sensor data:', error);
                setLoading(false);
            }
        };

        fetchData();
        const interval = setInterval(fetchData, 2000); // 2초마다 업데이트

        return () => clearInterval(interval);
    }, []);

    if (loading) {
        return <div className="loading">데이터 로딩 중...</div>;
    }

    // 차트 데이터 포맷
    const chartData = data.map((item) => ({
        time: new Date(item.timestamp).toLocaleTimeString('ko-KR', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        }),
        온도: item.temperature,
        습도: item.humidity,
        압력: item.pressure,
    }));

    const latest = data[data.length - 1];

    return (
        <div className="sensor-chart-container">
            <div className="chart-header">
                <h2>🌡️ 실시간 센서 데이터</h2>
                {latest && (
                    <div className="current-values">
                        <span className="value-badge temp">{latest.temperature.toFixed(1)}°C</span>
                        <span className="value-badge humidity">{latest.humidity.toFixed(1)}%</span>
                        <span className="value-badge pressure">{latest.pressure.toFixed(1)} hPa</span>
                    </div>
                )}
            </div>

            <ResponsiveContainer width="100%" height={300}>
                <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                    <XAxis dataKey="time" stroke="#888" />
                    <YAxis stroke="#888" />
                    <Tooltip
                        contentStyle={{
                            backgroundColor: '#1a1a2e',
                            border: '1px solid #16213e',
                            borderRadius: '8px'
                        }}
                    />
                    <Legend />
                    <Line
                        type="monotone"
                        dataKey="온도"
                        stroke="#ff6b6b"
                        strokeWidth={2}
                        dot={false}
                    />
                    <Line
                        type="monotone"
                        dataKey="습도"
                        stroke="#4ecdc4"
                        strokeWidth={2}
                        dot={false}
                    />
                    <Line
                        type="monotone"
                        dataKey="압력"
                        stroke="#ffe66d"
                        strokeWidth={2}
                        dot={false}
                    />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
};

export default SensorChart;
