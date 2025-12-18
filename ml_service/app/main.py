from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import numpy as np
from datetime import datetime
import logging

from .models.anomaly_detector import AnomalyDetector
from .database import Database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="IoT ML Service", version="1.0.0")

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 전역 인스턴스
detector = AnomalyDetector()
db = Database()

class SensorReading(BaseModel):
    sensor_id: str
    timestamp: str
    temperature: float
    humidity: float
    pressure: float

class PredictionResponse(BaseModel):
    sensor_id: str
    timestamp: str
    anomaly_score: float
    is_anomaly: bool
    values: dict
    threshold: float = 0.7

@app.on_event("startup")
async def startup_event():
    """시작 시 모델 초기화"""
    logger.info("ML Service starting up...")
    await db.connect()
    
    # 데이터베이스에서 학습 데이터 가져오기
    historical_data = await db.fetch_training_data(limit=1000)
    
    if len(historical_data) > 50:
        logger.info(f"Training model with {len(historical_data)} samples...")
        detector.train(historical_data)
        logger.info("Model training completed")
    else:
        logger.warning("Not enough data for training, using default model")

@app.on_event("shutdown")
async def shutdown_event():
    """종료 시 정리"""
    await db.disconnect()
    logger.info("ML Service shutting down...")

@app.get("/")
async def root():
    return {
        "service": "IoT ML Service",
        "status": "running",
        "model_trained": detector.is_trained
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "model_trained": detector.is_trained,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/predict", response_model=PredictionResponse)
async def predict_anomaly(reading: SensorReading):
    """실시간 이상탐지 예측"""
    try:
        if not detector.is_trained:
            raise HTTPException(status_code=503, detail="Model not trained yet")
        
        # 예측 수행
        features = np.array([[
            reading.temperature,
            reading.humidity,
            reading.pressure
        ]])
        
        anomaly_score = detector.predict(features)
        is_anomaly = anomaly_score > detector.threshold
        
        # 데이터베이스에 저장
        await db.store_prediction(
            sensor_id=reading.sensor_id,
            timestamp=reading.timestamp,
            temperature=reading.temperature,
            humidity=reading.humidity,
            pressure=reading.pressure,
            anomaly_score=anomaly_score,
            is_anomaly=is_anomaly
        )
        
        return PredictionResponse(
            sensor_id=reading.sensor_id,
            timestamp=reading.timestamp,
            anomaly_score=float(anomaly_score),
            is_anomaly=bool(is_anomaly),
            values={
                "temperature": reading.temperature,
                "humidity": reading.humidity,
                "pressure": reading.pressure
            },
            threshold=detector.threshold
        )
    
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/anomalies")
async def get_recent_anomalies(limit: int = 50):
    """최근 감지된 이상 조회"""
    try:
        anomalies = await db.fetch_anomalies(limit=limit)
        return {
            "anomalies": anomalies,
            "total": len(anomalies)
        }
    except Exception as e:
        logger.error(f"Error fetching anomalies: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/statistics")
async def get_statistics():
    """모델 통계 및 성능 지표"""
    try:
        stats = await db.get_statistics()
        return {
            **stats,
            "model_threshold": detector.threshold,
            "model_trained": detector.is_trained
        }
    except Exception as e:
        logger.error(f"Error fetching statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/retrain")
async def retrain_model():
    """모델 재학습"""
    try:
        logger.info("Retraining model...")
        historical_data = await db.fetch_training_data(limit=5000)
        
        if len(historical_data) < 50:
            raise HTTPException(
                status_code=400,
                detail="Not enough data for retraining"
            )
        
        detector.train(historical_data)
        logger.info(f"Model retrained with {len(historical_data)} samples")
        
        return {
            "status": "success",
            "samples_used": len(historical_data),
            "threshold": detector.threshold
        }
    
    except Exception as e:
        logger.error(f"Retraining error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
