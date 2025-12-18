import os
from sqlalchemy import create_engine, text
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class Database:
    """TimescaleDB 연동"""
    
    def __init__(self):
        # 환경변수에서 DB 설정 가져오기
        db_host = os.getenv("DB_HOST", "timescaledb")
        db_port = os.getenv("DB_PORT", "5432")
        db_name = os.getenv("DB_NAME", "iot_db")
        db_user = os.getenv("DB_USER", "postgres")
        db_password = os.getenv("DB_PASSWORD", "postgres")
        
        self.connection_string = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        self.engine = None
    
    async def connect(self):
        """데이터베이스 연결"""
        try:
            self.engine = create_engine(self.connection_string)
            # 테이블 초기화
            self._create_tables()
            logger.info("Database connected")
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            # 연결 실패해도 계속 진행 (메모리 모드)
    
    async def disconnect(self):
        """연결 종료"""
        if self.engine:
            self.engine.dispose()
    
    def _create_tables(self):
        """테이블 생성"""
        if not self.engine:
            return
        
        with self.engine.connect() as conn:
            # 센서 데이터 테이블
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS sensor_readings (
                    time TIMESTAMPTZ NOT NULL,
                    sensor_id TEXT NOT NULL,
                    temperature DOUBLE PRECISION,
                    humidity DOUBLE PRECISION,
                    pressure DOUBLE PRECISION,
                    anomaly_score DOUBLE PRECISION,
                    is_anomaly BOOLEAN
                )
            """))
            
            # TimescaleDB hypertable 설정
            try:
                conn.execute(text("""
                    SELECT create_hypertable('sensor_readings', 'time', 
                                              if_not_exists => TRUE)
                """))
            except:
                pass  # 이미 hypertable이면 무시
            
            conn.commit()
            logger.info("Tables created/verified")
    
    async def fetch_training_data(self, limit: int = 1000) -> List[Dict]:
        """학습용 데이터 가져오기"""
        if not self.engine:
            return []
        
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT temperature, humidity, pressure
                    FROM sensor_readings
                    WHERE anomaly_score IS NULL OR is_anomaly = FALSE
                    ORDER BY time DESC
                    LIMIT :limit
                """), {"limit": limit})
                
                data = [
                    {
                        "temperature": row[0],
                        "humidity": row[1],
                        "pressure": row[2]
                    }
                    for row in result
                ]
                return data
        except Exception as e:
            logger.error(f"Error fetching training data: {e}")
            return []
    
    async def store_prediction(self, sensor_id: str, timestamp: str,
                                temperature: float, humidity: float, pressure: float,
                                anomaly_score: float, is_anomaly: bool):
        """예측 결과 저장"""
        if not self.engine:
            return
        
        try:
            with self.engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO sensor_readings 
                    (time, sensor_id, temperature, humidity, pressure, anomaly_score, is_anomaly)
                    VALUES (:time, :sensor_id, :temperature, :humidity, :pressure, :anomaly_score, :is_anomaly)
                """), {
                    "time": timestamp,
                    "sensor_id": sensor_id,
                    "temperature": temperature,
                    "humidity": humidity,
                    "pressure": pressure,
                    "anomaly_score": anomaly_score,
                    "is_anomaly": is_anomaly
                })
                conn.commit()
        except Exception as e:
            logger.error(f"Error storing prediction: {e}")
    
    async def fetch_anomalies(self, limit: int = 50) -> List[Dict]:
        """최근 이상 탐지 결과 조회"""
        if not self.engine:
            return []
        
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT time, sensor_id, temperature, humidity, pressure, anomaly_score
                    FROM sensor_readings
                    WHERE is_anomaly = TRUE
                    ORDER BY time DESC
                    LIMIT :limit
                """), {"limit": limit})
                
                anomalies = [
                    {
                        "timestamp": row[0].isoformat(),
                        "sensor_id": row[1],
                        "temperature": row[2],
                        "humidity": row[3],
                        "pressure": row[4],
                        "anomaly_score": row[5]
                    }
                    for row in result
                ]
                return anomalies
        except Exception as e:
            logger.error(f"Error fetching anomalies: {e}")
            return []
    
    async def get_statistics(self) -> Dict:
        """통계 정보 조회"""
        if not self.engine:
            return {"total_readings": 0, "total_anomalies": 0, "anomaly_rate": 0}
        
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT 
                        COUNT(*) as total,
                        SUM(CASE WHEN is_anomaly = TRUE THEN 1 ELSE 0 END) as anomalies
                    FROM sensor_readings
                    WHERE time > NOW() - INTERVAL '24 hours'
                """))
                
                row = result.fetchone()
                total = row[0] or 0
                anomalies = row[1] or 0
                
                return {
                    "total_readings": total,
                    "total_anomalies": anomalies,
                    "anomaly_rate": round(anomalies / total * 100, 2) if total > 0 else 0
                }
        except Exception as e:
            logger.error(f"Error fetching statistics: {e}")
            return {"total_readings": 0, "total_anomalies": 0, "anomaly_rate": 0}
