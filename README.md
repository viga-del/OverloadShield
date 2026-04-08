# OverloadShield v2.0

Real-time system monitoring with ML-based overload forecasting and anomaly detection.

## Architecture

```
collector/  → psutil metrics every 5s → data/metrics.csv
model/      → Gradient Boosting forecaster + IsolationForest anomaly detector
alerts/     → severity-based alerting (WARNING / HIGH / CRITICAL) + HTML email
api/        → FastAPI REST backend (6 endpoints)
dashboard/  → Streamlit live dashboard with dark theme
```

## Setup

```bash
pip install -r requirements.txt
```

## Usage

### 1. Collect Metrics (min 20 rows)
```bash
python collector/metrics_collector.py
```

### 2. Train Both Models
```bash
python model/train.py
```
Outputs `model/saved_model/model_report.txt` with MAE/RMSE scores.

### 3. Run Everything
```bash
python run.py
```
- Dashboard → http://localhost:8501
- API Docs  → http://localhost:8000/docs

## Email Alerts
Edit `.env`:
```
EMAIL_ENABLED=true
EMAIL_SENDER=your_email@gmail.com
EMAIL_PASSWORD=your_16_char_app_password
EMAIL_RECEIVER=receiver@gmail.com
```

## API Endpoints
| Endpoint           | Description                              |
|--------------------|------------------------------------------|
| GET /health        | API health + uptime                      |
| GET /metrics/live  | Current CPU, memory, disk, network       |
| GET /metrics/history | Last N stored readings                 |
| GET /metrics/stats | Min, max, mean, std per metric           |
| GET /predict       | Gradient Boosting forecast (next values) |
| GET /anomaly       | IsolationForest anomaly detection        |
| GET /alerts        | Predictions + triggered severity alerts  |

## ML Models
- **Forecasting**: Gradient Boosting Regressor (MultiOutput) with sliding window sequences
- **Anomaly Detection**: IsolationForest (contamination=5%) on raw metric values

## Resume Bullet Points
- Built real-time system monitoring platform collecting CPU/memory/disk metrics via psutil
- Trained Gradient Boosting forecasting model to predict resource overloads with MAE < 5%
- Integrated IsolationForest anomaly detection to flag unusual system behaviour in real-time
- Designed severity-based alert engine (WARNING/HIGH/CRITICAL) with HTML email notifications
- Exposed 7-endpoint FastAPI REST backend with CORS, timezone-aware timestamps, input validation
- Built interactive Streamlit dashboard with live gauges, time-series charts, and anomaly score panel
