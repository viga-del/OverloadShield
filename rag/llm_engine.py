import os
from dotenv import load_dotenv
from langchain_ollama import OllamaLLM
from rag.rag_engine import retrieve

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

OLLAMA_MODEL    = os.getenv('OLLAMA_MODEL', 'llama3.2')
OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')

_llm = None

def _get_llm():
    global _llm
    if _llm is None:
        _llm = OllamaLLM(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)
    return _llm

def explain_alert(predictions: dict, alerts: list) -> str:
    if not alerts:
        return ""
    alert_text = "\n".join(
        f"- {a['metric'].upper()}: predicted {a['predicted_value']}% (threshold: {a['threshold']}%, severity: {a['severity']})"
        for a in alerts
    )
    context = retrieve(f"high CPU memory disk spike anomaly", k=6)
    context_text = "\n".join(context)

    prompt = f"""You are a system monitoring assistant. Analyze this alert and explain it clearly.

TRIGGERED ALERTS:
{alert_text}

RECENT SYSTEM HISTORY (last similar readings):
{context_text}

Give a short 3-4 sentence explanation:
1. What is happening
2. Why it might be happening
3. What the user should do

Be concise and practical. No bullet points, just plain sentences."""

    try:
        return _get_llm().invoke(prompt)
    except Exception as e:
        return f"LLM unavailable: {e}"

def answer_question(question: str) -> str:
    context = retrieve(question, k=10)
    context_text = "\n".join(context)

    prompt = f"""You are a system monitoring assistant with access to historical CPU, memory and disk data.

QUESTION: {question}

RELEVANT SYSTEM DATA:
{context_text}

Answer the question based only on the data above. Be concise and specific.
If the data doesn't contain enough information, say so."""

    try:
        return _get_llm().invoke(prompt)
    except Exception as e:
        return f"LLM unavailable: {e}"

if __name__ == '__main__':
    print(answer_question("When was CPU usage highest?"))
