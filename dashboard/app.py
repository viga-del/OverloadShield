import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import requests
import time
from datetime import datetime, timezone

API        = "http://localhost:8000"
COLORS     = {'cpu': '#00b4d8', 'memory': '#7b2ff7', 'disk': '#f77f00'}
THRESHOLDS = {'cpu': 90.0, 'memory': 95.0, 'disk': 85.0}
FILL_COLORS = {
    'cpu':    'rgba(0,180,216,0.08)',
    'memory': 'rgba(123,47,247,0.08)',
    'disk':   'rgba(247,127,0,0.08)'
}

st.set_page_config(page_title="OverloadShield", page_icon="🛡️", layout="wide")
st.markdown("""
<style>
[data-testid="stAppViewContainer"]{background:#0d1117;color:#e6edf3}
[data-testid="stSidebar"]{background:#161b22}
.metric-card{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:16px;text-align:center}
.alert-box{background:#3d1a1a;border:1px solid #f85149;border-radius:8px;padding:12px;margin:4px 0}
.anomaly-box{background:#3d2a1a;border:1px solid #f0a500;border-radius:8px;padding:12px;margin:4px 0}
.normal-box{background:#1a3d2b;border:1px solid #3fb950;border-radius:8px;padding:12px}
.llm-box{background:#1a1f2e;border:1px solid #388bfd;border-radius:8px;padding:14px;margin:4px 0;line-height:1.6}
.chat-q{background:#21262d;border-radius:8px;padding:10px;margin:4px 0}
.chat-a{background:#1a1f2e;border-left:3px solid #388bfd;padding:10px;margin:4px 0;border-radius:0 8px 8px 0}
</style>
""", unsafe_allow_html=True)

if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

def fetch(endpoint, method='GET', payload=None):
    try:
        if method == 'POST':
            r = requests.post(f"{API}{endpoint}", json=payload, timeout=30)
        else:
            r = requests.get(f"{API}{endpoint}", timeout=5)
        return r.json() if r.status_code == 200 else None
    except:
        return None

def history_chart(df):
    fig = go.Figure()
    for m in ['cpu', 'memory', 'disk']:
        fig.add_trace(go.Scatter(x=df['timestamp'], y=df[m], name=m.upper(),
                                 line=dict(color=COLORS[m], width=2),
                                 fill='tozeroy', fillcolor=FILL_COLORS[m]))
    for m, t in THRESHOLDS.items():
        fig.add_hline(y=t, line_dash='dash', line_color=COLORS[m], opacity=0.5,
                      annotation_text=f"{m.upper()} limit", annotation_font_color=COLORS[m])
    fig.update_layout(title='📈 Historical Metrics', height=380,
                      paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='#0d1117',
                      font_color='#e6edf3', legend=dict(orientation='h', y=-0.2),
                      xaxis=dict(gridcolor='#21262d'), yaxis=dict(gridcolor='#21262d', range=[0, 105]))
    return fig

def correlation_chart(df):
    fig = px.scatter_matrix(df[['cpu', 'memory', 'disk']], color_discrete_sequence=['#00b4d8'])
    fig.update_layout(height=350, paper_bgcolor='rgba(0,0,0,0)',
                      plot_bgcolor='#0d1117', font_color='#e6edf3', title='🔗 Metric Correlations')
    return fig

def anomaly_score_chart(score: float):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=round(score, 4),
        title={'text': 'Anomaly Score', 'font': {'color': '#e6edf3', 'size': 14}},
        number={'font': {'color': '#e6edf3', 'size': 24}},
        gauge={
            'axis': {'range': [-0.5, 0.5], 'tickcolor': '#8b949e'},
            'bar': {'color': '#f0a500' if score < 0 else '#3fb950'},
            'bgcolor': '#161b22',
            'bordercolor': '#30363d',
            'steps': [
                {'range': [-0.5, 0],   'color': '#3d2a1a'},
                {'range': [0,    0.5], 'color': '#1a3d2b'}
            ],
            'threshold': {'line': {'color': '#f85149', 'width': 3}, 'value': 0}
        }
    ))
    fig.update_layout(height=200, margin=dict(t=40, b=10, l=20, r=20),
                      paper_bgcolor='rgba(0,0,0,0)', font_color='#e6edf3')
    return fig

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/shield.png", width=60)
    st.title("OverloadShield")
    st.caption("AI-Powered System Monitor v3.0")
    st.divider()
    refresh = st.slider("Refresh interval (s)", 3, 30, 5)
    auto    = st.checkbox("Auto Refresh", value=True)
    st.divider()
    health = fetch("/health")
    if health:
        st.success("✅ API Connected")
        st.caption(f"Uptime: {health.get('uptime', 'N/A')}")
    else:
        st.error("❌ API Offline — run run.py")
    st.divider()
    if st.button("🔄 Refresh RAG Index"):
        fetch("/rag/refresh", method='POST')
        st.success("RAG index refreshed!")
    st.divider()
    st.caption(f"Last update: {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}")

# ── Main Loop ─────────────────────────────────────────────────────────────────
placeholder = st.empty()

while True:
    live      = fetch("/metrics/live")
    alert_res = fetch("/alerts")
    anomaly   = fetch("/anomaly")
    history   = fetch("/metrics/history?limit=120")
    stats     = fetch("/metrics/stats")

    with placeholder.container():
        st.markdown("## 🛡️ OverloadShield — Real-Time System Intelligence")

        # ── Status Banners ────────────────────────────────────────────────────
        if alert_res and alert_res.get('alerts'):
            for a in alert_res['alerts']:
                st.markdown(
                    f"<div class='alert-box'>⚠️ <b>{a['severity']}</b> — "
                    f"{a['metric'].upper()} predicted at <b>{a['predicted_value']}%</b> "
                    f"(threshold: {a['threshold']}%)</div>", unsafe_allow_html=True)
        elif alert_res:
            st.markdown("<div class='normal-box'>✅ All systems operating within normal parameters</div>",
                        unsafe_allow_html=True)

        if anomaly and anomaly.get('is_anomaly'):
            st.markdown(
                f"<div class='anomaly-box'>🔍 <b>ANOMALY DETECTED</b> — "
                f"Unusual system behaviour detected (score: {anomaly['anomaly_score']})</div>",
                unsafe_allow_html=True)

        st.divider()

        # ── Live Metrics + Predictions ────────────────────────────────────────
        st.markdown("#### ⚡ Live Metrics")
        if live:
            c1, c2, c3 = st.columns(3)
            for col, m in zip([c1, c2, c3], ['cpu', 'memory', 'disk']):
                val       = live[m]
                threshold = THRESHOLDS[m]
                bar_pct   = int(val)
                bar_color = '#f85149' if val >= threshold else COLORS[m]
                status    = '🔴 HIGH' if val >= threshold else '🟢 OK'
                col.markdown(f"""
                <div class='metric-card'>
                  <div style='font-size:13px;color:#8b949e;margin-bottom:4px'>{m.upper()}</div>
                  <div style='font-size:48px;font-weight:700;color:{bar_color};line-height:1'>{val}%</div>
                  <div style='font-size:12px;color:#8b949e;margin:6px 0'>Threshold: {threshold}%</div>
                  <div style='background:#21262d;border-radius:4px;height:8px;margin-top:6px'>
                    <div style='width:{bar_pct}%;background:{bar_color};height:8px;border-radius:4px'></div>
                  </div>
                  <div style='font-size:12px;margin-top:6px'>{status}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown("#### 🤖 ML Predictions (Next Interval)")
        if alert_res and 'predictions' in alert_res:
            pred = alert_res['predictions']
            p1, p2, p3 = st.columns(3)
            for col, m in zip([p1, p2, p3], ['cpu', 'memory', 'disk']):
                delta = round(pred[m] - (live[m] if live else pred[m]), 2)
                col.metric(m.upper(), f"{pred[m]}%", f"{delta:+.2f}%")
        else:
            st.info("Train the model first: `python model/train.py`")

        st.divider()

        # ── Anomaly Detection Panel ───────────────────────────────────────────
        st.markdown("#### 🔍 Anomaly Detection (IsolationForest)")
        if anomaly:
            a1, a2, a3 = st.columns(3)
            a1.plotly_chart(anomaly_score_chart(anomaly['anomaly_score']), width='stretch')
            a2.metric("Status",        anomaly['status'])
            a3.metric("Anomaly Score", anomaly['anomaly_score'],
                      delta="⚠ Anomalous" if anomaly['is_anomaly'] else "✓ Normal",
                      delta_color="inverse")
        else:
            st.info("Train the model first: `python model/train.py`")

        st.divider()

        # ── Stats Row ─────────────────────────────────────────────────────────
        if stats:
            st.markdown("#### 📊 Session Statistics")
            s1, s2, s3 = st.columns(3)
            for col, m in zip([s1, s2, s3], ['cpu', 'memory', 'disk']):
                col.markdown(f"""<div class='metric-card'>
                  <b style='color:{COLORS[m]}'>{m.upper()}</b><br>
                  Avg: {stats[m]['mean']}% &nbsp;|&nbsp; Max: {stats[m]['max']}%<br>
                  Min: {stats[m]['min']}% &nbsp;|&nbsp; Std: {stats[m]['std']}%
                </div>""", unsafe_allow_html=True)

        st.divider()

        # ── LLM Alert Explanation ─────────────────────────────────────────────
        if alert_res and alert_res.get('alerts'):
            st.markdown("#### 🧠 LLM Alert Analysis")
            with st.spinner("Analyzing alert with LLM..."):
                explained = fetch("/alerts/explain")
            if explained and explained.get('explanation'):
                st.markdown(
                    f"<div class='llm-box'>🤖 <b>AI Analysis:</b><br>{explained['explanation']}</div>",
                    unsafe_allow_html=True)
            st.divider()

        # ── Charts ────────────────────────────────────────────────────────────
        if history:
            df = pd.DataFrame(history)
            tab1, tab2 = st.tabs(["📈 Time Series", "🔗 Correlations"])
            with tab1:
                st.plotly_chart(history_chart(df), width='stretch')
            with tab2:
                st.plotly_chart(correlation_chart(df), width='stretch')

        st.divider()

        # ── RAG Chat Assistant ────────────────────────────────────────────────
        st.markdown("#### 💬 Ask Your System Data (RAG + LLM)")
        st.caption("Ask anything about your CPU, memory and disk history")

        with st.form(key='chat_form', clear_on_submit=True):
            user_q = st.text_input("Your question", placeholder="e.g. When was CPU highest? Why is memory always high?", label_visibility="collapsed")
            submit = st.form_submit_button("Ask")

        if submit and user_q.strip():
            with st.spinner("Thinking..."):
                resp = fetch("/chat", method='POST', payload={'question': user_q})
            if resp:
                st.session_state.chat_history.append({
                    'q': user_q,
                    'a': resp.get('answer', 'No answer returned.')
                })

        for item in reversed(st.session_state.chat_history[-6:]):
            st.markdown(f"<div class='chat-q'>🙋 {item['q']}</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='chat-a'>🤖 {item['a']}</div>", unsafe_allow_html=True)

    if not auto:
        break
    time.sleep(refresh)
    st.rerun()
