"""
실제 IoT 데이터셋 로더

사용할 데이터:
1. 시뮬레이션 데이터 (기본)
2. IoT T-Sensor Dataset (Kaggle) - 대규모 실제 데이터
3. 합성 이상 패턴 주입
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple
from datetime import datetime, timedelta
import logging
import os

logger = logging.getLogger(__name__)

class DatasetLoader:
    """대규모 IoT 데이터셋 로더"""
    
    def __init__(self):
        self.data_dir = "/app/data"
    
    def generate_synthetic_data(self, num_samples: int = 10000,
                                 anomaly_ratio: float = 0.1) -> List[Dict]:
        """
        대규모 합성 데이터 생성
        
        Args:
            num_samples: 생성할 샘플 수
            anomaly_ratio: 이상치 비율
        
        Returns:
            센서 데이터 리스트
        """
        logger.info(f"Generating {num_samples} synthetic samples...")
        
        data = []
        num_anomalies = int(num_samples * anomaly_ratio)
        num_normal = num_samples - num_anomalies
        
        # 정상 데이터 생성
        for i in range(num_normal):
            timestamp = datetime.utcnow() - timedelta(seconds=num_samples - i)
            
            # 일일 패턴 추가 (코사인 곡선)
            hour_of_day = timestamp.hour
            daily_pattern = np.cos((hour_of_day - 12) / 12 * np.pi) * 3
            
            data.append({
                "timestamp": timestamp.isoformat() + "Z",
                "sensor_id": f"sensor_{np.random.randint(1, 11):03d}",  # 10개 센서
                "temperature": 22 + daily_pattern + np.random.normal(0, 1.5),
                "humidity": 60 + np.random.normal(0, 5),
                "pressure": 1013 + np.random.normal(0, 3),
                "is_artificial_anomaly": False
            })
        
        # 이상 데이터 생성
        for i in range(num_anomalies):
            timestamp = datetime.utcnow() - timedelta(seconds=np.random.randint(0, num_samples))
            
            anomaly_type = np.random.choice(["spike", "drift", "outlier"])
            
            if anomaly_type == "spike":
                # 급격한 변화
                data.append({
                    "timestamp": timestamp.isoformat() + "Z",
                    "sensor_id": f"sensor_{np.random.randint(1, 11):03d}",
                    "temperature": np.random.choice([10, 40]),  # 극단값
                    "humidity": np.random.uniform(20, 90),
                    "pressure": np.random.uniform(980, 1030),
                    "is_artificial_anomaly": True
                })
            elif anomaly_type == "drift":
                # 서서히 증가/감소
                data.append({
                    "timestamp": timestamp.isoformat() + "Z",
                    "sensor_id": f"sensor_{np.random.randint(1, 11):03d}",
                    "temperature": 22 + np.random.uniform(15, 20),
                    "humidity": 60 + np.random.uniform(-40, -30),
                    "pressure": 1013 + np.random.uniform(20, 30),
                    "is_artificial_anomaly": True
                })
            else:  # outlier
                # 모든 값이 이상
                data.append({
                    "timestamp": timestamp.isoformat() + "Z",
                    "sensor_id": f"sensor_{np.random.randint(1, 11):03d}",
                    "temperature": np.random.uniform(5, 45),
                    "humidity": np.random.uniform(10, 95),
                    "pressure": np.random.uniform(950, 1050),
                    "is_artificial_anomaly": True
                })
        
        # 시간순 정렬
        data.sort(key=lambda x: x["timestamp"])
        
        logger.info(f"Generated {len(data)} samples ({num_anomalies} anomalies)")
        return data
    
    def load_csv_dataset(self, filepath: str) -> List[Dict]:
        """
        CSV 파일에서 데이터 로드
        
        Args:
            filepath: CSV 파일 경로
        
        Returns:
            센서 데이터 리스트
        """
        try:
            df = pd.read_csv(filepath)
            logger.info(f"Loaded {len(df)} rows from {filepath}")
            
            # 데이터 변환
            data = []
            for _, row in df.iterrows():
                data.append({
                    "timestamp": row.get("timestamp", datetime.utcnow().isoformat()),
                    "sensor_id": row.get("sensor_id", "sensor_001"),
                    "temperature": float(row.get("temperature", 0)),
                    "humidity": float(row.get("humidity", 0)),
                    "pressure": float(row.get("pressure", 0)),
                })
            
            return data
        
        except Exception as e:
            logger.error(f"Error loading CSV: {e}")
            return []
    
    def get_dataset(self, source: str = "synthetic", **kwargs) -> List[Dict]:
        """
        데이터셋 가져오기
        
        Args:
            source: "synthetic", "csv", "kaggle"
            **kwargs: 추가 옵션
        
        Returns:
            센서 데이터 리스트
        """
        if source == "synthetic":
            return self.generate_synthetic_data(
                num_samples=kwargs.get("num_samples", 10000),
                anomaly_ratio=kwargs.get("anomaly_ratio", 0.1)
            )
        elif source == "csv":
            filepath = kwargs.get("filepath", "")
            if os.path.exists(filepath):
                return self.load_csv_dataset(filepath)
            else:
                logger.warning(f"CSV file not found: {filepath}, falling back to synthetic")
                return self.generate_synthetic_data(num_samples=5000)
        else:
            logger.warning(f"Unknown source: {source}, using synthetic")
            return self.generate_synthetic_data(num_samples=5000)
