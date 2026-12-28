import streamlit as st
import numpy as np
from config.settings import EMBEDDING_MODEL

@st.cache_resource
def get_model():
    """
    Lazy loads SentenceTransformer inside cached function so top-level module imports
    run instantly (< 50ms) when launching the Streamlit app.
    """
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL)

@st.cache_data
def get_role_embeddings(role_texts: tuple) -> np.ndarray:
    model = get_model()
    return model.encode(list(role_texts), normalize_embeddings=True)

def semantic_similarity_batch(resume_text: str, role_texts: list) -> list:
    model = get_model()
    resume_emb = model.encode(resume_text, normalize_embeddings=True)
    role_embs = get_role_embeddings(tuple(role_texts))
    scores = np.dot(role_embs, resume_emb)
    return [max(0.0, min(1.0, float(s))) for s in scores]

def semantic_similarity(text_a: str, text_b: str) -> float:
    return semantic_similarity_batch(text_a, [text_b])[0]
