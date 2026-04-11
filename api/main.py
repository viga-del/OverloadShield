import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from collector.metrics_collector import collect_metrics
from model.predict import predict_next, detect_anomaly
from alerts.alert_engine import process_alerts, THRESHOLDS
from rag.llm_engine import explain_alert, answer_question
from rag.rag_engine import refresh_index
from datetime import datetime, timezone
import pandas as pd

DATA_PATH  = os.path.join(os.path.dirname(__file__), '..', 'data', 'metrics.csv')
START_TIME = datetime.now(timezone.utc)

app = FastAPI(
    title="OverloadShield API",
    description="Real-time system monitoring with ML forecasting, anomaly detection and LLM-powered insights",
    version="3.0.0"
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class QuestionRequest(BaseModel):
    question: str

@app.get("/health")
def health():
    return {
        "status":    "healthy",
        "uptime":    str(datetime.now(timezone.utc) - START_TIME).split('.')[0],
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/metrics/live")
def live_metrics():
    return collect_metrics()

@app.get("/metrics/history")
def history(limit: int = 100):
    if not os.path.exists(DATA_PATH):
        return []
    return pd.read_csv(DATA_PATH).tail(limit).to_dict(orient='records')

@app.get("/metrics/stats")
def stats():
    if not os.path.exists(DATA_PATH):
        raise HTTPException(404, "No data collected yet.")
    df = pd.read_csv(DATA_PATH)[['cpu', 'memory', 'disk']]
    return {
        feat: {
            'mean': round(df[feat].mean(), 2),
            'max':  round(df[feat].max(), 2),
            'min':  round(df[feat].min(), 2),
            'std':  round(df[feat].std(), 2)
        } for feat in ['cpu', 'memory', 'disk']
    }

@app.get("/predict")
def predict():
    result = predict_next()
    if result is None:
        raise HTTPException(400, "Not enough data. Collect 10+ readings and train the model.")
    return {"predictions": result, "thresholds": THRESHOLDS, "timestamp": datetime.now(timezone.utc).isoformat()}

@app.get("/anomaly")
def anomaly():
    live   = collect_metrics()
    result = detect_anomaly(live)
    return {
        "metrics":       {k: live[k] for k in ['cpu', 'memory', 'disk']},
        "is_anomaly":    result['is_anomaly'],
        "anomaly_score": result['anomaly_score'],
        "status":        "ANOMALY DETECTED" if result['is_anomaly'] else "NORMAL",
        "timestamp":     datetime.now(timezone.utc).isoformat()
    }

@app.get("/alerts")
def alerts():
    result = predict_next()
    if result is None:
        raise HTTPException(400, "Not enough data.")
    triggered = process_alerts(result)
    return {
        "predictions": result,
        "alerts":      triggered,
        "alert_count": len(triggered),
        "status":      "ALERT" if triggered else "NORMAL",
        "timestamp":   datetime.now(timezone.utc).isoformat()
    }

@app.get("/alerts/explain")
def alerts_explain():
    result = predict_next()
    if result is None:
        raise HTTPException(400, "Not enough data.")
    triggered   = process_alerts(result)
    explanation = explain_alert(result, triggered)
    return {
        "predictions": result,
        "alerts":      triggered,
        "explanation": explanation,
        "timestamp":   datetime.now(timezone.utc).isoformat()
    }

@app.post("/chat")
def chat(req: QuestionRequest):
    if not req.question.strip():
        raise HTTPException(400, "Question cannot be empty.")
    answer = answer_question(req.question)
    return {
        "question":  req.question,
        "answer":    answer,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.post("/rag/refresh")
def rag_refresh():
    refresh_index()
    return {"status": "RAG index refreshed successfully."}
