from django.urls import path
from .views import (
    health, publish,
    api_sensor_latest, api_sensor_history,
    api_kafka_status, api_system_health,
    api_alerts,
    api_ml_predictions, api_ml_statistics
)

urlpatterns = [
    path("health/", health),
    path("publish/", publish),
    
    # API endpoints
    path("api/sensor-data/latest", api_sensor_latest),
    path("api/sensor-data/history", api_sensor_history),
    path("api/kafka/status", api_kafka_status),
    path("api/system/health", api_system_health),
    path("api/alerts", api_alerts),
    
    # ML endpoints
    path("api/ml/predictions", api_ml_predictions),
    path("api/ml/statistics", api_ml_statistics),
]
