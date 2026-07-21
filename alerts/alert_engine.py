import smtplib
import os
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

THRESHOLDS = {
    'cpu':    float(os.getenv('THRESHOLD_CPU',    85.0)),
    'memory': float(os.getenv('THRESHOLD_MEMORY', 85.0)),
    'disk':   float(os.getenv('THRESHOLD_DISK',   90.0)),
}

EMAIL_CONFIG = {
    'enabled':  os.getenv('EMAIL_ENABLED', 'false').lower() == 'true',
    'host':     'smtp.gmail.com',
    'port':     587,
    'sender':   os.getenv('EMAIL_SENDER', ''),
    'password': os.getenv('EMAIL_PASSWORD', ''),
    'receiver': os.getenv('EMAIL_RECEIVER', ''),
}

_last_alert: dict = {}
COOLDOWN_MINUTES  = 5

def _log(msg: str):
    print(msg, file=sys.stdout, flush=True)

def _severity(value: float, threshold: float) -> str:
    excess = value - threshold
    if excess >= 10: return 'CRITICAL'
    if excess >= 5:  return 'HIGH'
    return 'WARNING'

def _validate_metric(metric: str, value: float) -> bool:
    return (
        isinstance(metric, str) and
        metric in THRESHOLDS and
        isinstance(value, (int, float)) and
        0.0 <= value <= 100.0
    )

def check_alerts(predictions: dict) -> list:
    now, alerts = datetime.now(timezone.utc), []
    for metric, value in predictions.items():
        if not _validate_metric(metric, value):
            continue
        threshold = THRESHOLDS[metric]
        if value < threshold:
            continue
        last = _last_alert.get(metric)
        if last and (now - last) < timedelta(minutes=COOLDOWN_MINUTES):
            continue
        _last_alert[metric] = now
        alerts.append({
            'metric':          metric,
            'predicted_value': value,
            'threshold':       threshold,
            'severity':        _severity(value, threshold),
            'time':            now.isoformat(),
        })
    return alerts

def _build_html(alerts: list) -> str:
    rows = ''.join(f"""
        <tr>
          <td style='padding:8px;border:1px solid #ddd'>{a['metric'].upper()}</td>
          <td style='padding:8px;border:1px solid #ddd;color:red;font-weight:bold'>{a['predicted_value']}%</td>
          <td style='padding:8px;border:1px solid #ddd'>{a['threshold']}%</td>
          <td style='padding:8px;border:1px solid #ddd;color:orange;font-weight:bold'>{a['severity']}</td>
          <td style='padding:8px;border:1px solid #ddd'>{a['time']}</td>
        </tr>""" for a in alerts)
    return f"""
    <html><body style='font-family:Arial,sans-serif'>
      <h2 style='color:#c0392b'>!! OverloadShield - System Overload Predicted</h2>
      <p>The ML model has predicted the following resource overloads:</p>
      <table style='border-collapse:collapse;width:100%'>
        <tr style='background:#f2f2f2'>
          <th style='padding:8px;border:1px solid #ddd'>Metric</th>
          <th style='padding:8px;border:1px solid #ddd'>Predicted</th>
          <th style='padding:8px;border:1px solid #ddd'>Threshold</th>
          <th style='padding:8px;border:1px solid #ddd'>Severity</th>
          <th style='padding:8px;border:1px solid #ddd'>Time</th>
        </tr>{rows}
      </table>
      <p style='color:#888;font-size:12px;margin-top:20px'>Sent by OverloadShield - AI-Powered System Monitor</p>
    </body></html>"""

def process_alerts(predictions: dict) -> list:
    alerts = check_alerts(predictions)
    if not alerts:
        return alerts
    for a in alerts:
        _log(f"  [ALERT {a['severity']}] {a['metric'].upper()} predicted at "
             f"{a['predicted_value']}% (threshold: {a['threshold']}%)")
    if EMAIL_CONFIG['enabled']:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"[OverloadShield] {alerts[0]['severity']} - Overload Predicted"
        msg['From']    = EMAIL_CONFIG['sender']
        msg['To']      = EMAIL_CONFIG['receiver']
        msg.attach(MIMEText(_build_html(alerts), 'html', 'utf-8'))
        try:
            with smtplib.SMTP(EMAIL_CONFIG['host'], EMAIL_CONFIG['port']) as s:
                s.starttls()
                s.login(EMAIL_CONFIG['sender'], EMAIL_CONFIG['password'])
                s.sendmail(EMAIL_CONFIG['sender'], EMAIL_CONFIG['receiver'], msg.as_string())
            _log("  [OK] Email alert sent.")
        except Exception as e:
            _log(f"  [FAIL] Email failed: {e}")
    return alerts
