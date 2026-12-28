# MSc AI Project Viva Defense & Technical Questions Guide

This document provides technical preparation, mathematical justifications, architecture diagrams, and anticipated questions/answers for defending the **Cloud-Based Intelligent AI Resume Screening, Skill Gap Analysis and Job Recommendation System** in your MSc AI viva presentation.

---

## 1. Project Summary & Core Research Problem

### Problem Statement
Traditional automated resume screening systems often rely on rigid keyword matching or opaque black-box machine learning algorithms. Keyword matchers fail to capture semantic context (e.g., recognizing that "PyTorch expert" aligns with "Deep Learning Developer"), while black-box models lack transparency, raise algorithmic bias concerns, and provide no actionable skill feedback to candidates.

### Proposed Solution
This MSc AI project implements a hybrid **Explainable AI (XAI)** decision-support framework:
1. **Semantic Similarity (60% Weight)**: Uses Sentence-Transformers (`all-MiniLM-L6-v2`) to generate 384-dimensional dense vector embeddings of resume text and job role descriptions, computing cosine similarity.
2. **Skill Coverage (40% Weight)**: Uses regular expression boundary-aware taxonomy matching to measure explicit coverage of mandatory job role requirements.
3. **Cloud Architecture & Multi-User Isolation**: Integrates Firebase Authentication, Firestore NoSQL, and Cloud Storage under strict user-level access controls.
4. **Fairness Safeguards**: Filters demographic/protected personal attributes prior to model vectorization to prevent algorithmic bias.

---

## 2. Technical & Mathematical Architecture

### A. Matching Formula
The overall recommendation score \(S_{combined}\) for a candidate resume \(R\) against job role \(J\) is given by:

\[
S_{combined} = w_{semantic} \cdot S_{semantic}(R, J) + w_{skill} \cdot S_{coverage}(R, J)
\]

Where:
- \(w_{semantic} = 0.60\) (Configurable weight for semantic similarity)
- \(w_{skill} = 0.40\) (Configurable weight for explicit skill coverage)

### B. Cosine Semantic Similarity
Sentence Transformer embeddings \(\mathbf{v}_R, \mathbf{v}_J \in \mathbb{R}^{384}\) are L2-normalized dense representations:

\[
S_{semantic}(R, J) = \max\left(0, \frac{\mathbf{v}_R \cdot \mathbf{v}_J}{\|\mathbf{v}_R\|_2 \|\mathbf{v}_J\|_2}\right)
\]

### C. Skill Coverage Ratio
Let \(\mathcal{S}_{cand}\) be the set of skills extracted from candidate text, and \(\mathcal{S}_{req}\) be mandatory required skills for role \(J\):

\[
S_{coverage}(R, J) = \frac{|\mathcal{S}_{cand} \cap \mathcal{S}_{req}|}{|\mathcal{S}_{req}|}
\]

If \(\mathcal{S}_{req} = \emptyset\), then \(S_{coverage} = 1.0\).

---

## 3. High-Frequency Viva Questions & Defense Answers

### Q1: Why did you choose `all-MiniLM-L6-v2` over larger LLMs like GPT-4 or Llama?
**Answer**:
> "`all-MiniLM-L6-v2` offers an optimal trade-off between semantic representation quality, latency, and resource footprint. It maps sentences to a 384-dimensional dense vector space and runs locally with sub-50ms inference times without external API dependencies or costs. For an academic decision-support tool, it delivers consistent, deterministic cosine embeddings that can be verified and evaluated locally without privacy leaks to third-party APIs."

### Q2: How do you handle non-standard resume formats or scanned PDFs?
**Answer**:
> "The system currently supports native `.pdf`, `.docx`, and `.txt` files using `PyMuPDF` (`fitz`) and `python-docx` for layout-aware text extraction. For scanned image-only PDFs, the text extraction pipeline catches low word-count signals and reports that human review or OCR preprocessing (e.g., Tesseract OCR) is required, preserving graceful degradation."

### Q3: How is algorithmic bias prevented in your candidate scoring?
**Answer**:
> "Bias is mitigated at two levels: First, the `explainability_engine` pre-filters demographic variables (such as age, gender, marital status, nationality, address, and photo metadata) before passing clean professional text to the Sentence-Transformer embedding engine. Second, scoring is transparent—broken down explicitly into 60% semantic similarity and 40% skill coverage—ensuring recruiters see exactly why a score was produced."

### Q4: Explain your Cloud Architecture and Data Isolation Strategy.
**Answer**:
> "The application implements a multi-tenant cloud architecture using Firebase Admin SDK. Candidate data is stored in isolated Firestore subcollections under `users/{uid}/analyses/{analysis_id}` and Storage files under `resumes/{uid}/{timestamp}_{file}`. Security rules enforced at both Firestore and Storage layers restrict access exclusively to the authenticated owner (`request.auth.uid == userId`). Furthermore, if cloud credentials are absent, the application gracefully falls back to local SQLite dual persistence without failing."

### Q5: How did you evaluate the performance of your recommendation engine?
**Answer**:
> "We evaluated the system using a unit and regression test suite (14 automated pytest cases). End-to-end integration tests verify NLP extraction, embedding generation, Firestore persistence, PDF generation, and cascade deletion. For academic evaluation, precision@k and recall@k can be measured against a human-annotated dataset of candidate resumes and ground-truth role labels."

---

## 4. Key Viva Presentation Checklist

- [x] Streamlit web application running cleanly at `http://localhost:8501`.
- [x] All 14 pytest unit tests passing via `.\.venv\Scripts\pytest.exe`.
- [x] Firebase authentication modal working in sidebar (Login/Register/Guest mode).
- [x] Interactive skill gap charts & match metric gauges rendering via Plotly.
- [x] One-click executive PDF summary download functioning cleanly.
- [x] Architecture & security rules (`firestore.rules`, `storage.rules`) ready to show examiners.
