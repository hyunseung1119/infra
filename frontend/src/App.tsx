import SensorChart from './components/SensorChart';
import KafkaFlow from './components/KafkaFlow';
import SystemStatus from './components/SystemStatus';
import MetricsPanel from './components/MetricsPanel';
import AlertsPanel from './components/AlertsPanel';
import MLDashboard from './components/MLDashboard';
import './App.css';

function App() {
    return (
        <div className="App">
            <header className="app-header">
                <h1>🚀 IoT 센서 모니터링 대시보드</h1>
                <p className="subtitle">실시간 데이터 스트리밍 & AI 이상탐지 시스템</p>
            </header>

            <main className="app-main">
                <div className="dashboard-grid">
                    {/* 알림 패널 - 전체 너비 */}
                    <div className="grid-item full-width">
                        <AlertsPanel />
                    </div>

                    {/* ML 대시보드 - 전체 너비 */}
                    <div className="grid-item full-width">
                        <MLDashboard />
                    </div>

                    {/* 센서 차트 - 전체 너비 */}
                    <div className="grid-item full-width">
                        <SensorChart />
                    </div>

                    {/* Kafka 흐름 - 2/3 너비 */}
                    <div className="grid-item two-thirds">
                        <KafkaFlow />
                    </div>

                    {/* 시스템 상태 - 1/3 너비 */}
                    <div className="grid-item one-third">
                        <SystemStatus />
                    </div>

                    {/* 메트릭 패널 - 전체 너비 */}
                    <div className="grid-item full-width">
                        <MetricsPanel />
                    </div>
                </div>
            </main>

            <footer className="app-footer">
                <p>© 2025 PMIS Lab - Powered by React + Django + Kafka + ML (Isolation Forest)</p>
            </footer>
        </div>
    );
}

export default App;
