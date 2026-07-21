import numpy as np
import pandas as pd
import os
import joblib
from sklearn.ensemble import GradientBoostingRegressor, IsolationForest
from sklearn.multioutput import MultiOutputRegressor
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

DATA_PATH  = os.path.join(os.path.dirname(__file__), '..', 'data', 'metrics.csv')
MODEL_DIR  = os.path.join(os.path.dirname(__file__), 'saved_model')
REPORT_PATH = os.path.join(MODEL_DIR, 'model_report.txt')
FEATURES   = ['cpu', 'memory', 'disk']
SEQ_LEN    = 10

def build_sequences(data, seq_len):
    X, y = [], []
    for i in range(len(data) - seq_len):
        X.append(data[i:i + seq_len].flatten())
        y.append(data[i + seq_len])
    return np.array(X), np.array(y)

def train():
    print("[OverloadShield] Loading data...")
    df     = pd.read_csv(DATA_PATH, parse_dates=['timestamp'])
    values = df[FEATURES].dropna().values

    # ── Scaler ────────────────────────────────────────────────────────────────
    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(values)

    # ── Forecasting Model (Gradient Boosting) ─────────────────────────────────
    X, y  = build_sequences(scaled, SEQ_LEN)
    split = int(len(X) * 0.85)
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    print(f"[OverloadShield] Forecasting — Train: {len(X_train)} | Test: {len(X_test)}")
    forecaster = MultiOutputRegressor(
        GradientBoostingRegressor(n_estimators=200, max_depth=4, learning_rate=0.05, random_state=42),
        n_jobs=-1
    )
    forecaster.fit(X_train, y_train)

    pred   = scaler.inverse_transform(forecaster.predict(X_test))
    actual = scaler.inverse_transform(y_test)

    report_lines = ["=" * 50, "OverloadShield — Model Evaluation Report", "=" * 50, ""]
    report_lines.append("[ Forecasting Model: Gradient Boosting Regressor ]")
    print("\n[OverloadShield] Forecasting Evaluation:")
    for i, feat in enumerate(FEATURES):
        mae  = mean_absolute_error(actual[:, i], pred[:, i])
        rmse = mean_squared_error(actual[:, i], pred[:, i]) ** 0.5
        line = f"  {feat.upper():8s} -> MAE: {mae:.2f}%  |  RMSE: {rmse:.2f}%"
        print(line)
        report_lines.append(line)

    # ── Anomaly Detection Model (IsolationForest) ─────────────────────────────
    print("\n[OverloadShield] Training anomaly detector (IsolationForest)...")
    anomaly_detector = IsolationForest(n_estimators=100, contamination=0.05, random_state=42)
    anomaly_detector.fit(values)

    scores     = anomaly_detector.decision_function(values)
    n_anomalies = (anomaly_detector.predict(values) == -1).sum()
    report_lines += [
        "",
        "[ Anomaly Detection Model: IsolationForest ]",
        f"  Training samples : {len(values)}",
        f"  Anomalies found  : {n_anomalies} ({100*n_anomalies/len(values):.1f}%)",
        f"  Avg anomaly score: {scores.mean():.4f}",
        "",
        "=" * 50
    ]
    print(f"  Anomalies detected in training data: {n_anomalies}/{len(values)}")

    # ── Save everything ───────────────────────────────────────────────────────
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(forecaster,       os.path.join(MODEL_DIR, 'model.pkl'))
    joblib.dump(scaler,           os.path.join(MODEL_DIR, 'scaler.pkl'))
    joblib.dump(anomaly_detector, os.path.join(MODEL_DIR, 'anomaly_detector.pkl'))

    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report_lines))

    print(f"\n[OverloadShield] All models saved. Report -> {REPORT_PATH}")

if __name__ == '__main__':
    train()
