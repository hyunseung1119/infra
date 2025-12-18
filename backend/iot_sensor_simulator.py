#!/usr/bin/env python3
"""
IoT 센서 시뮬레이터
실시간으로 온도, 습도, 압력 센서 데이터를 생성하여 Kafka로 전송합니다.
"""
import os
import json
import time
import random
from datetime import datetime
from kafka import KafkaProducer

def bootstrap_servers():
    """Kafka 서버 주소 반환"""
    return os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")

def topic_name():
    """Kafka 토픽 이름 반환"""
    return os.getenv("KAFKA_TOPIC", "iot-sensors")

def create_producer():
    """Kafka Producer 생성"""
    servers = bootstrap_servers()
    print(f"[INFO] Connecting to Kafka: {servers}")
    
    # Kafka 연결 재시도 로직
    max_retries = 10
    for attempt in range(max_retries):
        try:
            producer = KafkaProducer(
                bootstrap_servers=servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            print(f"[SUCCESS] Connected to Kafka: {servers}")
            return producer
        except Exception as e:
            print(f"[WARNING] Kafka connection attempt {attempt + 1}/{max_retries} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(5)
            else:
                raise

class SensorSimulator:
    """센서 데이터 시뮬레이터"""
    
    def __init__(self, sensor_id="sensor_001"):
        self.sensor_id = sensor_id
        # 초기 센서 값 (현실적인 범위)
        self.temperature = 22.0  # °C
        self.humidity = 55.0     # %
        self.pressure = 1013.25  # hPa
        
    def generate_data(self):
        """센서 데이터 생성 (랜덤 변동)"""
        # 온도: ±0.5°C 변동 (15-35°C 범위)
        self.temperature += random.uniform(-0.5, 0.5)
        self.temperature = max(15.0, min(35.0, self.temperature))
        
        # 습도: ±2% 변동 (30-80% 범위)
        self.humidity += random.uniform(-2.0, 2.0)
        self.humidity = max(30.0, min(80.0, self.humidity))
        
        # 압력: ±1 hPa 변동 (980-1030 hPa 범위)
        self.pressure += random.uniform(-1.0, 1.0)
        self.pressure = max(980.0, min(1030.0, self.pressure))
        
        return {
            "sensor_id": self.sensor_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "temperature": round(self.temperature, 2),
            "humidity": round(self.humidity, 2),
            "pressure": round(self.pressure, 2)
        }

def main():
    """메인 실행 함수"""
    print("=" * 60)
    print("IoT Sensor Simulator Starting...")
    print("=" * 60)
    
    # Kafka Producer 생성
    producer = create_producer()
    topic = topic_name()
    
    # 센서 시뮬레이터 생성
    simulator = SensorSimulator()
    
    print(f"[INFO] Publishing sensor data to topic: {topic}")
    print(f"[INFO] Sensor ID: {simulator.sensor_id}")
    print("[INFO] Generating data every 1 second...")
    print("=" * 60)
    
    try:
        while True:
            # 센서 데이터 생성
            sensor_data = simulator.generate_data()
            
            # Kafka로 전송
            producer.send(topic, value=sensor_data)
            producer.flush()
            
            # 로그 출력
            print(f"[SENT] {sensor_data['timestamp']} | "
                  f"Temp: {sensor_data['temperature']:6.2f}°C | "
                  f"Humidity: {sensor_data['humidity']:5.2f}% | "
                  f"Pressure: {sensor_data['pressure']:7.2f} hPa")
            
            # 1초 대기
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[INFO] Simulator stopped by user")
    except Exception as e:
        print(f"\n[ERROR] Simulator error: {e}")
        raise
    finally:
        producer.close()
        print("[INFO] Kafka producer closed")

if __name__ == "__main__":
    main()
