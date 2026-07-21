import subprocess, sys, os, time

BASE   = os.path.dirname(__file__)
PYTHON = sys.executable

print("""
╔══════════════════════════════════════════════════════╗
║          OverloadShield v2.0 — Starting Up           ║
║   AI-Powered Real-Time System Overload Prevention    ║
╚══════════════════════════════════════════════════════╝
""")

model_path = os.path.join(BASE, 'model', 'saved_model', 'model.pkl')
if not os.path.exists(model_path):
    print("[!] No trained model found.")
    print("[!] After collecting 10+ rows, run:")
    print(f"    {PYTHON} model/train.py\n")

print("[1/3] Starting metrics collector...")
p1 = subprocess.Popen([PYTHON, '-X', 'utf8', os.path.join(BASE, 'collector', 'metrics_collector.py')])
time.sleep(2)

print("[2/3] Starting FastAPI backend  -> http://localhost:8000/docs")
p2 = subprocess.Popen([PYTHON, '-X', 'utf8', '-m', 'uvicorn', 'api.main:app', '--port', '8000', '--reload'], cwd=BASE)
time.sleep(3)

print("[3/3] Launching Streamlit dashboard -> http://localhost:8501")
p3 = subprocess.Popen([PYTHON, '-X', 'utf8', '-m', 'streamlit', 'run', os.path.join(BASE, 'dashboard', 'app.py')])

print("""
✓ All services running.
  Dashboard → http://localhost:8501
  API Docs  → http://localhost:8000/docs

Press Ctrl+C to stop.
""")

try:
    p1.wait()
except KeyboardInterrupt:
    print("\nShutting down OverloadShield...")
    for p in [p1, p2, p3]:
        p.terminate()
    print("Goodbye.")
