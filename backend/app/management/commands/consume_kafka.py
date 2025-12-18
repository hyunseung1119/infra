import json
import os
from django.core.management.base import BaseCommand
from kafka import KafkaConsumer
from prometheus_client import Gauge

# Prometheus Gauge 메트릭 정의
iot_temperature = Gauge('iot_temperature_celsius', 'Current temperature in Celsius', ['sensor_id'])
iot_humidity = Gauge('iot_humidity_percent', 'Current humidity percentage', ['sensor_id'])
iot_pressure = Gauge('iot_pressure_hpa', 'Current atmospheric pressure in hPa', ['sensor_id'])

class Command(BaseCommand):
    help = "Consume Kafka messages and print them."

    def handle(self, *args, **options):
        servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
        topic = os.getenv("KAFKA_TOPIC", "demo-events")
        iot_topic = os.getenv("KAFKA_IOT_TOPIC", "iot-sensors")

        self.stdout.write(self.style.SUCCESS(f"Consuming from {topic} and {iot_topic} @ {servers}"))

        consumer = KafkaConsumer(
            topic,
            iot_topic,  # IoT 센서 토픽도 함께 구독
            bootstrap_servers=servers,
            group_id="demo-consumer",
            auto_offset_reset="earliest",
            enable_auto_commit=True,
        )

        for msg in consumer:
            try:
                data = json.loads(msg.value.decode("utf-8"))
                
                # IoT 센서 데이터 처리
                if msg.topic == iot_topic and isinstance(data, dict):
                    if all(k in data for k in ['sensor_id', 'temperature', 'humidity', 'pressure']):
                        sensor_id = data['sensor_id']
                        
                        # Prometheus 메트릭 업데이트
                        iot_temperature.labels(sensor_id=sensor_id).set(data['temperature'])
                        iot_humidity.labels(sensor_id=sensor_id).set(data['humidity'])
                        iot_pressure.labels(sensor_id=sensor_id).set(data['pressure'])
                        
                        # 센서 데이터를 캐시에 저장
                        try:
                            from app.views import add_sensor_data_to_cache
                            add_sensor_data_to_cache(data)
                        except:
                            pass  # 캐시 저장 실패해도 계속 진행
                        
                        # ML 서비스로 예측 요청
                        try:
                            import requests
                            ml_response = requests.post(
                                'http://ml_service:8002/predict',
                                json={
                                    'sensor_id': sensor_id,
                                    'timestamp': data['timestamp'],
                                    'temperature': data['temperature'],
                                    'humidity': data['humidity'],
                                    'pressure': data['pressure']
                                },
                                timeout=2
                            )
                            if ml_response.status_code == 200:
                                ml_data = ml_response.json()
                                if ml_data['is_anomaly']:
                                    self.stdout.write(
                                        self.style.WARNING(
                                            f"[ML ANOMALY] Score: {ml_data['anomaly_score']:.2f}"
                                        )
                                    )
                        except Exception as e:
                            # ML 서비스 실패해도 계속 진행
                            pass
                        
                        self.stdout.write(
                            f"[IoT] {data.get('timestamp', 'N/A')} | "
                            f"Temp: {data['temperature']:.2f}°C | "
                            f"Humidity: {data['humidity']:.2f}% | "
                            f"Pressure: {data['pressure']:.2f} hPa"
                        )
                    else:
                        self.stdout.write(f"[IoT] Incomplete data: {data}")
                else:
                    # 기존 demo-events 토픽 처리
                    self.stdout.write(f"[Kafka] {data}")
                    
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"[ERROR] Failed to process message: {e}"))
                data = msg.value.decode("utf-8")
                self.stdout.write(f"[Raw] {data}")

