# PMIS Lab: Docker + Nginx + Kafka + Prometheus + Grafana + Django

이 프로젝트는 **실습용 템플릿**입니다.

- Nginx: `http://localhost/` → Django(Gunicorn)로 reverse proxy
- Kafka: 메시지 브로커 (Bitnami Kafka, KRaft 모드)
- Django: `/publish`로 Kafka에 메시지 발행, `/metrics` 메트릭 제공
- Prometheus: Django `/metrics`를 scrape
- Grafana: Prometheus 데이터소스 자동 등록 (admin/admin)
- **🆕 IoT Sensor Simulator**: 실시간 온도/습도/압력 데이터 생성 및 스트리밍

---

## 1) 구조(시각화)

```
[Client]
   |
   v
[Nginx:80]  ----->  [Django+Gunicorn:8000]  ----->  [Kafka:9092]  <----- [Consumer worker:8001]
   |                                                       ^                      |
   v                                                       |                      |
/metrics  ----->  [Prometheus:9090]  ----->  [Grafana:3001]                     |
                         ^                                                       |
                         |                                                       |
                         +----------- 센서 메트릭 수집 -------------------------+
                                                  ^
                                                  |
                                          [IoT Sensor Simulator]
                                          (온도/습도/압력 데이터 1초마다 생성)
```

폴더 구조:

```
pmis-lab/
  docker-compose.yml
  nginx/default.conf
  prometheus/prometheus.yml
  grafana/provisioning/
    datasources/datasource.yml
    dashboards/
      dashboard.yml
      iot-sensors.json  (IoT 대시보드)
  backend/
    Dockerfile
    requirements.txt
    manage.py
    iot_sensor_simulator.py  (IoT 센서 시뮬레이터)
    config/
    app/
```

---

## 2) 실습 A: Docker로 전체 스택 한 번에 실행 (가장 쉬움)

### (1) 준비물
- Docker Desktop 설치
- Windows라면 PowerShell 권장

### (2) 실행
프로젝트 루트에서:

```bash
docker compose up --build
```

### (3) 접속 확인
- Django health: http://localhost/health/
- Kafka publish(POST): http://localhost/publish/?msg=hi
  - 예시:
    - PowerShell:
      ```powershell
      curl -X POST "http://localhost/publish/?msg=hi"
      ```
- Prometheus: http://localhost:9090
  - Status → Targets 에서 `django`와 `consumer`가 UP인지 확인
- Grafana: http://localhost:3001 (admin / admin)
  - 좌측 메뉴 → **Dashboards** → **"IoT Sensor Monitoring"** 대시보드 확인
  - 실시간으로 업데이트되는 온도/습도/압력 그래프 확인

### (4) IoT 센서 스트리밍 확인

**센서 시뮬레이터 로그**:
```bash
docker logs -f iot-simulator --tail 20
```
예상 출력:
```
[SENT] 2025-12-17T21:30:00Z | Temp:  23.45°C | Humidity: 65.20% | Pressure: 1013.25 hPa
[SENT] 2025-12-17T21:30:01Z | Temp:  23.47°C | Humidity: 65.18% | Pressure: 1013.24 hPa
```

**Consumer 로그 (센서 데이터 처리)**:
```bash
docker logs -f consumer --tail 20
```
예상 출력:
```
[IoT] 2025-12-17T21:30:00Z | Temp: 23.45°C | Humidity: 65.20% | Pressure: 1013.25 hPa
```

**Prometheus에서 메트릭 쿼리**:
- http://localhost:9090 접속
- Query 입력: `iot_temperature_celsius` 또는 `iot_humidity_percent` 또는 `iot_pressure_hpa`
- Execute 클릭 → Graph 탭에서 실시간 데이터 확인

**Grafana 대시보드**:
- http://localhost:3001 접속 (admin / admin)
- 좌측 메뉴 → Dashboards → **IoT Sensor Monitoring**
- 다음 패널 확인:
  - 🌡️ Temperature (°C): 온도 시계열 그래프
  - 💧 Humidity (%): 습도 시계열 그래프
  - 🌀 Atmospheric Pressure (hPa): 압력 시계열 그래프
  - Current Temp/Humidity/Pressure: 현재 값 게이지
- 자동 새로고침: 5초 간격

### (5) Consumer 로그 보기 (기존 demo-events)
```bash
docker logs -f consumer
```

---

## 3) 실습 B: Python 3.12.10 가상환경(venv)에서 Django만 로컬 실행

> 이 모드는 Django를 로컬에서 띄우고, Kafka/Prometheus/Grafana는 Docker로 띄워서 붙이는 방식입니다.

### (1) Kafka/Prometheus/Grafana만 Docker로 실행
루트에서:

```bash
docker compose up -d kafka prometheus grafana
```

### (2) Python 3.12.10 가상환경 생성 & 활성화 (Windows)
루트에서:

```bat
py -3.12 -m venv venv
venv\Scripts\activate
```

버전 확인:

```bat
python --version
```

### (3) Django 의존성 설치
```bat
cd backend
python -m pip install -U pip
pip install -r requirements.txt
```

### (4) Django 실행
로컬 실행은 8000 포트를 사용:

```bat
python manage.py runserver 0.0.0.0:8000
```

### (5) 동작 확인
- http://localhost:8000/health/
- Kafka publish:
  - PowerShell:
    ```powershell
    curl -X POST "http://localhost:8000/publish/?msg=hello"
    ```

> 로컬 실행 시 `KAFKA_BOOTSTRAP_SERVERS` 기본값은 `localhost:9092`로 되어 있습니다.

---

## 4) 종료/정리

- Docker 종료:
```bash
docker compose down
```

- 볼륨까지 제거(데이터 초기화):
```bash
docker compose down -v
```

---

## 5) 자주 겪는 문제

### Kafka가 바로 준비되지 않아 첫 publish가 실패할 수 있음
- 조금 기다렸다가 다시 호출하면 됩니다.
- 또는 consumer 로그에서 정상 구독되었는지 확인하세요.

### Windows에서 80 포트 사용 중이면 Nginx가 못 뜰 수 있음
- 이미 IIS 등이 80을 점유하는 경우가 있습니다.
- 그럴 땐 docker-compose.yml에서 nginx 포트를 `8080:80`으로 바꾸세요.

---

## 6) IoT 센서 데이터 구조

### 센서 데이터 형식 (JSON)
```json
{
  "sensor_id": "sensor_001",
  "timestamp": "2025-12-17T21:30:00Z",
  "temperature": 23.45,
  "humidity": 65.20,
  "pressure": 1013.25
}
```

### 센서 값 범위
| 센서 | 범위 | 단위 | 설명 |
|------|------|------|------|
| 온도 (Temperature) | 15 ~ 35 | °C | 섭씨 |
| 습도 (Humidity) | 30 ~ 80 | % | 상대 습도 |
| 압력 (Pressure) | 980 ~ 1030 | hPa | 헥토파스칼(백파스칼) |

### Kafka 토픽
- **demo-events**: 기존 demo 메시지 (수동 publish)
- **iot-sensors**: IoT 센서 데이터 (자동 생성, 1초마다)

### Prometheus 메트릭
- `iot_temperature_celsius{sensor_id="sensor_001"}`: 현재 온도
- `iot_humidity_percent{sensor_id="sensor_001"}`: 현재 습도
- `iot_pressure_hpa{sensor_id="sensor_001"}`: 현재 기압

### 실행 중인 서비스
```bash
docker ps
```
예상 출력:
```
CONTAINER ID   IMAGE                    STATUS         PORTS
xxxxx          pmis-lab-backend         Up 1 minute    0.0.0.0:80->80/tcp
xxxxx          pmis-lab-consumer        Up 1 minute    0.0.0.0:8001->8001/tcp
xxxxx          pmis-lab-iot-simulator   Up 1 minute
xxxxx          bitnami/kafka:3.6        Up 1 minute    0.0.0.0:9092->9092/tcp
xxxxx          prom/prometheus:latest   Up 1 minute    0.0.0.0:9090->9090/tcp
xxxxx          grafana/grafana:latest   Up 1 minute    0.0.0.0:3001->3000/tcp
xxxxx          nginx:alpine             Up 1 minute    0.0.0.0:80->80/tcp
```

---

## 7) 학습 포인트

이 프로젝트를 통해 배울 수 있는 것:

1. **Docker Compose**: 멀티 컨테이너 애플리케이션 오케스트레이션
2. **Kafka**: 실시간 메시지 스트리밍 및 이벤트 처리
3. **Prometheus**: 시계열 메트릭 수집 및 저장
4. **Grafana**: 실시간 데이터 시각화 대시보드
5. **IoT 데이터 파이프라인**: 센서 데이터 생성 → 전송 → 처리 → 시각화
6. **관측성(Observability)**: 시스템 모니터링 및 메트릭 기반 운영
