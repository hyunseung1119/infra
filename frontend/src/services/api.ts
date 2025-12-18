import axios from 'axios';

const API_BASE_URL = '/api';

export interface SensorData {
    sensor_id: string;
    timestamp: string;
    temperature: number;
    humidity: number;
    pressure: number;
}

export interface KafkaStatus {
    status: string;
    broker?: string;
    topic?: string;
    error?: string;
}

export interface SystemHealth {
    services: {
        [key: string]: {
            status: string;
            uptime?: number;
        };
    };
}

// 최신 센서 데이터 가져오기
export const getSensorLatest = async (): Promise<SensorData> => {
    const response = await axios.get(`${API_BASE_URL}/sensor-data/latest`);
    return response.data;
};

// 센서 데이터 이력 가져오기
export const getSensorHistory = async (limit: number = 50): Promise<SensorData[]> => {
    const response = await axios.get(`${API_BASE_URL}/sensor-data/history?limit=${limit}`);
    return response.data.data;
};

// Kafka 상태 확인
export const getKafkaStatus = async (): Promise<KafkaStatus> => {
    const response = await axios.get(`${API_BASE_URL}/kafka/status`);
    return response.data;
};

// 시스템 Health Check
export const getSystemHealth = async (): Promise<SystemHealth> => {
    const response = await axios.get(`${API_BASE_URL}/system/health`);
    return response.data;
};
