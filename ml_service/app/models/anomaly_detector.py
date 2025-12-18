from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import numpy as np
import joblib
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class AnomalyDetector:
    """Isolation Forest 기반 이상탐지 모델"""
    
    def __init__(self, contamination=0.1, threshold=0.7):
        """
        Args:
            contamination: 예상 이상치 비율 (0.1 = 10%)
            threshold: 이상 판단 임계값
        """
        self.model = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=100
        )
        self.scaler = StandardScaler()
        self.threshold = threshold
        self.is_trained = False
    
    def train(self, data: List[Dict]):
        """
        모델 학습
        
        Args:
            data: [{"temperature": 25.0, "humidity": 60.0, "pressure": 1013.0}, ...]
        """
        try:
            if len(data) < 10:
                logger.warning("Not enough data for training")
                return
            
            # 데이터 준비
            X = np.array([
                [d['temperature'], d['humidity'], d['pressure']]
                for d in data
            ])
            
            # 정규화
            X_scaled = self.scaler.fit_transform(X)
            
            # 모델 학습
            self.model.fit(X_scaled)
            self.is_trained = True
            
            logger.info(f"Model trained on {len(data)} samples")
            
        except Exception as e:
            logger.error(f"Training error: {e}")
            raise
    
    def predict(self, X: np.ndarray) -> float:
        """
        이상 점수 예측
        
        Args:
            X: numpy array of shape (n_samples, 3) - [temperature, humidity, pressure]
        
        Returns:
            anomaly_score: 0.0 (정상) ~ 1.0 (이상)
        """
        if not self.is_trained:
            raise ValueError("Model not trained yet")
        
        try:
            # 정규화
            X_scaled = self.scaler.transform(X)
            
            # 이상 점수 계산
            # Isolation Forest의 decision_function: 음수면 이상, 양수면 정상
            scores = self.model.decision_function(X_scaled)
            
            # 0~1 범위로 정규화 (높을수록 이상)
            # Min-Max scaling
            anomaly_score = 1 / (1 + np.exp(scores[0]))  # Sigmoid 변환
            
            return np.clip(anomaly_score, 0, 1)
            
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            raise
    
    def save_model(self, path: str):
        """모델 저장"""
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler,
            'threshold': self.threshold
        }, path)
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """모델 로드"""
        try:
            checkpoint = joblib.load(path)
            self.model = checkpoint['model']
            self.scaler = checkpoint['scaler']
            self.threshold = checkpoint['threshold']
            self.is_trained = True
            logger.info(f"Model loaded from {path}")
        except Exception as e:
            logger.error(f"Model loading error: {e}")
            raise
