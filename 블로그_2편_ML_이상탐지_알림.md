# IoT 센서 모니터링 시스템 개발 일지 (2편)
## ML 이상탐지 + TimescaleDB 저장 + 알림까지 붙이기

**작성일**: 2025-12-17  
**버전**: v2.0 (ML 통합 완료)

---

## 0. 이 글에서 다루는 범위

2편은 **"스트리밍으로 흘러온 데이터를"** 실제로 의미 있게 쓰는 단계.

1. **Consumer → ML Service(FastAPI) 호출**
2. **ML Service가 Isolation Forest로 이상 점수 계산**
3. **TimescaleDB에 저장**
4. **Prometheus Alertmanager로 이메일 알림**(임계값 기반)

---

## 1. ML은 왜 Django 안에 안 넣고 FastAPI로 뺐나

처음엔 Consumer 안에서 scikit-learn을 돌려도 된다.  
근데 해보면 금방 불편해진다.

- **ML 라이브러리는 무겁고 의존성이 빡셈**
- **모델 업데이트/재학습 주기가 API랑 다름**
- **장애 분리**(ML이 죽어도 스트리밍 파이프라인은 살아야 함)

그래서 **ML을 FastAPI로 독립**시켰다.

---

## 2. ML Service API 설계 (초보 기준으로 "왜 이 엔드포인트가 필요한지")

실시간 예측만 필요하면 `/predict` 하나로도 되는데, 실습/운영 생각하면 아래가 편하다.

| 엔드포인트 | 역할 | 언제 쓰나 |
|-----------|------|----------|
| `POST /predict` | 실시간 예측 (이상 점수 계산) | Consumer가 매 메시지마다 호출 |
| `GET /anomalies` | 이상 리스트 조회 | 프론트에서 대시보드에 표시 |
| `GET /statistics` | 모델 상태/통계 | 모니터링, 디버깅 |
| `POST /retrain` | 재학습 트리거 | 데이터 충분히 쌓였을 때 |

---

## 3. FastAPI ML Service 코드 해부

실제로 사용 중인 `ml_service/app/main.py`의 핵심 부분을 뜯어보자.

### (1) 서비스 초기화 부분

```python
# ml_service/app/main.py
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

# CORS 설정 - 프론트엔드에서 직접 호출할 수 있게
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 전역 인스턴스 - 서비스 전체에서 공유
detector = AnomalyDetector()  # ML 모델
db = Database()               # TimescaleDB 연결

# Pydantic 모델 (요청/응답 검증)
class SensorReading(BaseModel):
    sensor_id: str
    timestamp: str
    temperature: float
    humidity: float
    pressure: float

class PredictionResponse(BaseModel):
    sensor_id: str
    timestamp: str
    anomaly_score: float      # 이상 점수 (높을수록 이상)
    is_anomaly: bool          # 임계값 기준 이상 여부
    values: dict
    threshold: float = 0.7
```

**초보 포인트**:
- **Pydantic 모델**: 타입 검증 + 자동 문서화
- **전역 인스턴스**: 모델을 매번 로딩하면 느려서 한 번만 로딩

### (2) 시작 시 모델 자동 학습

```python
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
```

**초보 포인트**:
- `@app.on_event("startup")`: FastAPI 시작 시 자동 실행
- 최소 50개 샘플이 있어야 학습 (너무 적으면 의미 없음)
- 재시작할 때마다 자동으로 최신 데이터로 학습됨

### (3) 실시간 예측 엔드포인트

```python
@app.post("/predict", response_model=PredictionResponse)
async def predict_anomaly(reading: SensorReading):
    """실시간 이상탐지 예측"""
    try:
        if not detector.is_trained:
            raise HTTPException(status_code=503, detail="Model not trained yet")
        
        # 예측 수행 - 온도/습도/압력을 2D 배열로 변환
        features = np.array([[
            reading.temperature,
            reading.humidity,
            reading.pressure
        ]])
        
        anomaly_score = detector.predict(features)
        is_anomaly = anomaly_score > detector.threshold
        
        # 데이터베이스에 저장 (비동기로 처리)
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
```

**초보 포인트**:
- `np.array([[...]])`: 2D 배열 필요 (scikit-learn 규칙)
- `await db.store_prediction()`: 비동기로 DB 저장 (속도 향상)
- 예측과 저장을 한 번에 처리 (일관성 보장)

---

## 4. Consumer가 ML Service를 호출하는 부분

1편에서 본 Consumer 코드에 ML 호출 부분을 추가했다.

```python
# backend/app/management/commands/consume_kafka.py (일부)

for msg in consumer:
    try:
        data = json.loads(msg.value.decode("utf-8"))
        
        if msg.topic == iot_topic and isinstance(data, dict):
            if all(k in data for k in ['sensor_id', 'temperature', 'humidity', 'pressure']):
                sensor_id = data['sensor_id']
                
                # Prometheus 메트릭 업데이트 (1편에서 본 부분)
                iot_temperature.labels(sensor_id=sensor_id).set(data['temperature'])
                iot_humidity.labels(sensor_id=sensor_id).set(data['humidity'])
                iot_pressure.labels(sensor_id=sensor_id).set(data['pressure'])
                
                # ML 서비스로 예측 요청 (여기가 2편에서 추가된 부분!)
                try:
                    import requests
                    ml_response = requests.post(
                        'http://ml_service:8002/predict',  # docker-compose 서비스명
                        json={
                            'sensor_id': sensor_id,
                            'timestamp': data['timestamp'],
                            'temperature': data['temperature'],
                            'humidity': data['humidity'],
                            'pressure': data['pressure']
                        },
                        timeout=2  # 2초 안에 응답 없으면 포기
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
                    # ML 서비스 실패해도 계속 진행 (장애 격리)
                    pass
    except Exception as e:
        self.stdout.write(self.style.WARNING(f"[ERROR] Failed to process message: {e}"))
```

**초보 포인트**:
- **timeout=2**: ML이 느려지면 Consumer가 줄줄이 밀리므로 타임아웃 필수
- **try-except로 감싸기**: ML 서비스가 죽어도 Consumer는 계속 동작
- **http://ml_service:8002**: docker-compose 서비스명으로 통신

---

## 5. Isolation Forest는 왜 골랐나

실무에서 이상탐지는 **"라벨이 없다"**가 기본값인 경우가 많다.  
Isolation Forest는 **비지도(unsupervised)**라 시작하기 좋다.

- (온도, 습도, 압력) 같이 **다변량**도 가능
- 실시간 점수로 **"얼마나 이상한지"** 값을 뽑기 쉬움
- scikit-learn에 내장되어 있어서 설치 간단

### Isolation Forest 개념 (1줄 요약)

> "정상 데이터는 분리하기 어렵고, 이상 데이터는 분리하기 쉽다"

트리를 랜덤하게 만들어서 데이터를 분리하는데,  
적은 분할로 고립되는 데이터 = 이상치

### (예시) 이상 점수 개념

```
anomaly_score = 0.2  →  정상 (낮음)
anomaly_score = 0.5  →  경계선
anomaly_score = 0.8  →  이상! (높음)
```

점수 기준(threshold)을 정하면 알림 규칙 만들기 쉬움.

---

## 6. TimescaleDB는 왜 쓰냐 (PostgreSQL이면 안 되나?)

안 되는 건 아니다.  
다만 센서 데이터는 **전형적인 시계열**이라 TimescaleDB가 편한 부분이 있다.

- **시간 기준 조회/압축/파티셔닝**이 쉬움
- **오래 쌓이는 데이터**를 다루기 적합
- **Grafana 연동**이 자연스럽다

### Docker Compose에서 TimescaleDB 설정

```yaml
  timescaledb:
    image: timescale/timescaledb:latest-pg15
    container_name: timescaledb
    environment:
      - POSTGRES_DB=iot_db
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
    ports:
      - "5432:5432"  # PostgreSQL 기본 포트
    volumes:
      - timescale_data:/var/lib/postgresql/data  # 데이터 영구 저장

  ml_service:
    build: ./ml_service
    container_name: ml_service
    depends_on:
      - timescaledb  # DB가 먼저 떠야 함
    environment:
      # ML Service에서 DB 연결 정보를 환경변수로 주입
      - DB_HOST=timescaledb
      - DB_PORT=5432
      - DB_NAME=iot_db
      - DB_USER=postgres
      - DB_PASSWORD=postgres
    ports:
      - "8002:8002"
```

**초보 팁**:
- "처음엔 PostgreSQL로 시작하고 나중에 Timescale로 바꿔도 됨"
- 근데 이 프로젝트는 시계열 특성을 살리려고 아예 Timescale로 갔다

---

## 7. Prometheus Alert Rules — 조건 + 지속 시간이 핵심

Prometheus Alert는 단순히 **"값이 넘었다"**가 아니라,  
**"얼마나 오래 넘었는지(for)"**가 중요하다.

예를 들어 온도가 순간 튄 건 알림으로 안 보내고,  
30초 이상 지속될 때만 보내는 식.

### (예시) 실제 alert_rules.yml

```yaml
# prometheus/alert_rules.yml
groups:
  - name: iot_sensor_alerts
    interval: 10s  # 10초마다 규칙 평가
    rules:
      # 온도 임계값 알림
      - alert: HighTemperature
        expr: iot_temperature_celsius > 30  # 30°C 초과
        for: 30s  # 30초 이상 지속되어야 알림
        labels:
          severity: warning
          sensor_id: '{{ $labels.sensor_id }}'
        annotations:
          summary: "높은 온도 감지"
          description: "센서 {{ $labels.sensor_id }}의 온도가 {{ $value }}°C로 30°C를 초과했습니다."

      - alert: CriticalHighTemperature
        expr: iot_temperature_celsius > 33  # 33°C 초과
        for: 30s
        labels:
          severity: critical  # 더 심각한 레벨
          sensor_id: '{{ $labels.sensor_id }}'
        annotations:
          summary: "위험: 매우 높은 온도"
          description: "센서 {{ $labels.sensor_id }}의 온도가 {{ $value }}°C로 위험 수준입니다!"

      # 습도 임계값 알림
      - alert: HighHumidity
        expr: iot_humidity_percent > 75
        for: 30s
        labels:
          severity: warning
        annotations:
          summary: "높은 습도 감지"
          description: "센서 {{ $labels.sensor_id }}의 습도가 {{ $value }}%로 75%를 초과했습니다."

      - alert: LowHumidity
        expr: iot_humidity_percent < 35
        for: 30s
        labels:
          severity: warning
        annotations:
          summary: "낮은 습도 감지"
          description: "센서 {{ $labels.sensor_id }}의 습도가 {{ $value }}%로 35% 미만입니다."

      # 센서 연결 끊김 알림
      - alert: SensorDisconnected
        expr: absent(iot_temperature_celsius)  # 메트릭이 아예 없을 때
        for: 1m  # 1분 이상 데이터 안 들어오면
        labels:
          severity: critical
        annotations:
          summary: "센서 연결 끊김"
          description: "IoT 센서로부터 데이터를 1분 이상 수신하지 못했습니다."
```

**초보 포인트**:
- `for: 30s`: 30초 지속되어야 알림 (순간 튐 필터링)
- `{{ $labels.sensor_id }}`: Prometheus template (센서 ID 동적 삽입)
- `absent()`: 메트릭이 아예 없을 때 (센서 연결 끊김 감지)

### Alertmanager 설정 (이메일 알림)

```yaml
  alertmanager:
    image: prom/alertmanager:latest
    container_name: alertmanager
    command:
      - '--config.file=/etc/alertmanager/alertmanager.yml'
      - '--storage.path=/alertmanager'
    ports:
      - "9093:9093"  # http://localhost:9093 으로 접속
    volumes:
      - ./alertmanager/alertmanager.yml:/etc/alertmanager/alertmanager.yml
      - alertmanager_data:/alertmanager
```

**실전 팁**:
- `alertmanager.yml`에 이메일/Slack/Discord 웹훅 설정 가능
- 테스트는 Alertmanager UI(`localhost:9093`)에서 확인

---

## 8. 실행 순서 (초보용 단계별)

아래는 **"처음 켰을 때"** 기준이다.

```bash
# 1) 프로젝트 폴더 이동
cd c:\Users\user\Desktop\pmis-lab

# 2) (최초 1회) 이미지 빌드
docker compose build

# 3) 전체 기동
docker compose up -d

# 4) 상태 확인
docker ps

# 5) 로그로 흐름 확인 (스트리밍이 잘 도는지)
docker compose logs -f iot-simulator
docker compose logs -f consumer
docker compose logs -f ml_service
```

### 서비스별 확인 포인트

| 컨테이너 | 확인할 로그 | 정상 시그널 |
|---------|-----------|-----------|
| `iot-simulator` | 1초마다 센서 데이터 전송 | `[SENT] ... Temp: ...` |
| `consumer` | Kafka 메시지 소비 + ML 호출 | `[IoT] ... Temp: ...` |
| `ml_service` | 모델 학습 완료 | `Model training completed` |
| `timescaledb` | DB 준비 완료 | `database system is ready` |

---

## 9. 접속 URL 정리 (실습할 때 제일 많이 보는 것들)

| 서비스 | URL | 용도 | 계정 |
|--------|-----|------|------|
| **React 대시보드** | http://localhost/ | 센서 데이터 시각화 | - |
| **Grafana** | http://localhost:3001 | 메트릭 대시보드 | admin / admin |
| **Prometheus** | http://localhost:9090 | 메트릭 쿼리/알림 확인 | - |
| **Alertmanager** | http://localhost:9093 | 알림 상태 확인 | - |
| **ML Service** | http://localhost:8002/docs | FastAPI 자동 문서 | - |

---

## 10. 전체 아키텍처 다이어그램

```
┌─────────────┐     ┌──────────┐     ┌──────────┐
│ IoT Sensor  │────▶│  Kafka   │────▶│ Consumer │
│ Simulator   │     │ (Topic)  │     │          │
└─────────────┘     └──────────┘     └────┬─────┘
                                          │
                                          ├─▶ Prometheus (메트릭)
                                          │
                                          ├─▶ ML Service (예측)
                                          │      │
                                          │      ▼
                                          │  TimescaleDB (저장)
                                          │
                                          ▼
                                    [콘솔 출력]

Prometheus ────▶ Alertmanager ────▶ Email/Slack
     │
     ▼
  Grafana (시각화)

Nginx ────▶ Frontend / Backend / ML Service
```

---

## 11. 다음에 해볼 만한 실습 아이디어

(여기부터는 **"프로젝트 확장 과제"** 느낌)

1. **Kaggle 센서 데이터셋 CSV 리플레이**(파일 → 스트림처럼 흘리기)
2. **consumer를 2개로 늘려서 group_id 실험** (처리 분배 확인)
3. **Flink/Spark Streaming 붙여서 윈도우 집계**
4. **Slack/Discord 웹훅 알림 추가**
5. **HTTPS + 인증(토큰) 붙이기**
6. **LSTM/Transformer 기반 시계열 예측 모델로 업그레이드**
7. **Grafana 대시보드에 ML 예측 그래프 추가**

---

## 12. 마무리

**2편에서 추가된 내용 요약:**

✅ FastAPI로 ML 서비스 분리 (Isolation Forest 이상탐지)  
✅ Consumer → ML Service 호출 (timeout + 장애 격리)  
✅ TimescaleDB에 예측 결과 저장 (시계열 특화)  
✅ Prometheus Alert Rules로 임계값 알림 (for 지속 시간)  
✅ Alertmanager 연동 (이메일/Slack 가능)

이제 **"데이터가 흐르는 것"**을 넘어서,  
**"이상을 감지하고 알림까지 자동화"**한 시스템이 완성되었다.

**고생하셨습니다!** 🎉
