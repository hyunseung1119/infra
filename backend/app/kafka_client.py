import os
from kafka import KafkaProducer

_producer = None

def bootstrap_servers() -> str:
    # 로컬에서 Django를 실행하면 kafka가 localhost:9092로 열려 있으므로 기본값을 localhost로 둡니다.
    # (Docker 컨테이너 안에서는 docker-compose 환경변수로 kafka:9092가 주입됩니다.)
    return os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

def topic_name() -> str:
    return os.getenv("KAFKA_TOPIC", "demo-events")

def get_producer() -> KafkaProducer:
    global _producer
    if _producer is None:
        _producer = KafkaProducer(bootstrap_servers=bootstrap_servers())
    return _producer
