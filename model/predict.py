import numpy as np
import pandas as pd
import os
import joblib

DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'metrics.csv')
MODEL_DIR = os.path.join(os.path.dirname(__file__), 'saved_model')
FEATURES  = ['cpu', 'memory', 'disk']
SEQ_LEN   = 10

class ModelRegistry:
    """Encapsulates model and scaler loading to avoid dangerous global state."""
    def __init__(self):
        self._model            = None
        self._scaler           = None
        self._anomaly_detector = None

    def _load(self):
        if self._model is None:
            self._model            = joblib.load(os.path.join(MODEL_DIR, 'model.pkl'))
            self._scaler           = joblib.load(os.path.join(MODEL_DIR, 'scaler.pkl'))
            self._anomaly_detector = joblib.load(os.path.join(MODEL_DIR, 'anomaly_detector.pkl'))

    def predict_next(self) -> dict | None:
        self._load()
        df     = pd.read_csv(DATA_PATH)
        recent = df[FEATURES].dropna().tail(SEQ_LEN).values
        if len(recent) < SEQ_LEN:
            return None
        scaled = self._scaler.transform(recent).flatten().reshape(1, -1)
        pred   = self._scaler.inverse_transform(self._model.predict(scaled))[0]
        return {feat: round(float(pred[i]), 2) for i, feat in enumerate(FEATURES)}

    def detect_anomaly(self, metrics: dict) -> dict:
        self._load()
        values = np.array([[metrics['cpu'], metrics['memory'], metrics['disk']]])
        label  = self._anomaly_detector.predict(values)[0]
        score  = round(float(self._anomaly_detector.decision_function(values)[0]), 4)
        return {
            'is_anomaly': bool(label == -1),
            'anomaly_score': score
        }

registry = ModelRegistry()

def predict_next() -> dict | None:
    return registry.predict_next()

def detect_anomaly(metrics: dict) -> dict:
    return registry.detect_anomaly(metrics)

if __name__ == '__main__':
    print(predict_next())
