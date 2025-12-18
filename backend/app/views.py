import json
import time
from collections import deque
from datetime import datetime
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from .kafka_client import get_producer, topic_name, bootstrap_servers
from kafka import KafkaConsumer
from kafka.errors import KafkaError
import threading
import requests

# 센서 데이터 캐시 (최근 100개)
sensor_data_cache = deque(maxlen=100)
cache_lock = threading.Lock()

@require_http_methods(["GET"])
def health(request):
    return JsonResponse({"ok": True})

@require_http_methods(["POST"])
def publish(request):
    producer = get_producer()

    payload = {
        "event": "demo",
        "message": request.GET.get("msg", "hello from django"),
    }

    producer.send(topic_name(), json.dumps(payload).encode("utf-8"))
    producer.flush(5)

    return JsonResponse({"sent": True, "payload": payload})


# API 엔드포인트: 최신 센서 데이터
@csrf_exempt
@require_http_methods(["GET"])
def api_sensor_latest(request):
    """최신 센서 데이터 반환"""
    with cache_lock:
        if sensor_data_cache:
            latest = sensor_data_cache[-1]
            return JsonResponse(latest)
        else:
            return JsonResponse({
                "sensor_id": "sensor_001",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "temperature": 0,
                "humidity": 0,
                "pressure": 0
            })


# API 엔드포인트: 센서 데이터 이력
@csrf_exempt
@require_http_methods(["GET"])
def api_sensor_history(request):
    """최근 N개의 센서 데이터 반환"""
    limit = int(request.GET.get('limit', 50))
    with cache_lock:
        data = list(sensor_data_cache)[-limit:]
    return JsonResponse({"data": data})


# API 엔드포인트: Kafka 상태
@csrf_exempt
@require_http_methods(["GET"])
def api_kafka_status(request):
    """Kafka 연결 상태 확인"""
    try:
        producer = get_producer()
        # Kafka에 연결 확인
        return JsonResponse({
            "status": "connected",
            "broker": bootstrap_servers(),
            "topic": topic_name()
        })
    except Exception as e:
        return JsonResponse({
            "status": "error",
            "error": str(e)
        }, status=500)


# API 엔드포인트: 시스템 Health Check
@csrf_exempt
@require_http_methods(["GET"])
def api_system_health(request):
    """전체 시스템 상태 확인"""
    services = {
        "backend": {"status": "healthy", "uptime": int(time.time())},
        "kafka": {"status": "unknown"},
    }
    
    # Kafka 상태 확인
    try:
        producer = get_producer()
        services["kafka"] = {"status": "healthy"}
    except:
        services["kafka"] = {"status": "unhealthy"}
    
    return JsonResponse({"services": services})


# 센서 데이터를 캐시에 추가하는 헬퍼 함수
def add_sensor_data_to_cache(data):
    """센서 데이터를 캐시에 추가"""
    with cache_lock:
        sensor_data_cache.append(data)


# API 엔드포인트: 활성 알림 조회
@csrf_exempt
@require_http_methods(["GET"])
def api_alerts(request):
    """Alertmanager에서 활성 알림 조회"""
    try:
        # Alertmanager API 호출
        response = requests.get('http://alertmanager:9093/api/v2/alerts', timeout=5)
        alerts = response.json()
        
        # 활성 알림만 필터링
        active_alerts = [
            {
                'name': alert['labels'].get('alertname', 'Unknown'),
                'severity': alert['labels'].get('severity', 'info'),
                'sensor_id': alert['labels'].get('sensor_id', 'N/A'),
                'description': alert['annotations'].get('description', ''),
                'starts_at': alert['startsAt'],
                'status': alert['status']['state']
            }
            for alert in alerts
            if alert['status']['state'] == 'active'
        ]
        
        return JsonResponse({
            'alerts': active_alerts,
            'total': len(active_alerts)
        })
    except Exception as e:
        return JsonResponse({
            'alerts': [],
            'total': 0,
            'error': str(e)
        }, status=500)


# API 엔드포인트: ML 예측 조회
@csrf_exempt
@require_http_methods(["GET"])
def api_ml_predictions(request):
    """ML 서비스에서 최근 예측 결과 조회"""
    try:
        response = requests.get('http://ml_service:8002/anomalies?limit=50', timeout=5)
        data = response.json()
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({
            'anomalies': [],
            'total': 0,
            'error': str(e)
        }, status=500)


# API 엔드포인트: ML 통계
@csrf_exempt
@require_http_methods(["GET"])
def api_ml_statistics(request):
    """ML 모델 통계 조회"""
    try:
        response = requests.get('http://ml_service:8002/statistics', timeout=5)
        data = response.json()
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({
            'error': str(e)
        }, status=500)
