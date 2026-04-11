import os
import pandas as pd
from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

DATA_PATH  = os.path.join(os.path.dirname(__file__), '..', 'data', 'metrics.csv')
INDEX_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'faiss_index')

_vectorstore = None
_embeddings  = None

def _get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(model_name='all-MiniLM-L6-v2')
    return _embeddings

def _row_to_text(row) -> str:
    return (
        f"At {row['timestamp']}, "
        f"CPU was {row['cpu']}% ({'HIGH' if row['cpu'] > 85 else 'NORMAL'}), "
        f"Memory was {row['memory']}% ({'HIGH' if row['memory'] > 90 else 'NORMAL'}), "
        f"Disk was {row['disk']}% ({'HIGH' if row['disk'] > 80 else 'NORMAL'})."
    )

def build_index():
    print("[RAG] Building FAISS index from metrics.csv ...")
    df   = pd.read_csv(DATA_PATH).dropna()
    docs = [
        Document(page_content=_row_to_text(row), metadata={'timestamp': str(row['timestamp'])})
        for _, row in df.iterrows()
    ]
    vs = FAISS.from_documents(docs, _get_embeddings())
    vs.save_local(INDEX_PATH)
    print(f"[RAG] Index built with {len(docs)} documents.")
    return vs

def load_index():
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore
    if os.path.exists(INDEX_PATH):
        _vectorstore = FAISS.load_local(INDEX_PATH, _get_embeddings(),
                                        allow_dangerous_deserialization=True)
    else:
        _vectorstore = build_index()
    return _vectorstore

def retrieve(query: str, k: int = 8) -> list:
    docs = load_index().similarity_search(query, k=k)
    return [d.page_content for d in docs]

def refresh_index():
    global _vectorstore
    _vectorstore = build_index()

if __name__ == '__main__':
    build_index()
