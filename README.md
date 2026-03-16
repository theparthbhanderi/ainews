# AI Fact-Checker 🔍

**AI-Powered Fake News Detection + Web Verification + LLM Analysis**

An intelligent fact-checking system that searches the internet for evidence, analyzes news articles using a RAG (Retrieval-Augmented Generation) pipeline, and returns a verdict with confidence score, explanation, and source links.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USER (Browser)                               │
│                   React Frontend (Vite)                              │
│           ┌─────────────────────────────┐                           │
│           │  Claim Input → "Check Fact" │                           │
│           │  Result Card (verdict, etc.)│                           │
│           └────────────┬────────────────┘                           │
└────────────────────────┼────────────────────────────────────────────┘
                         │ POST /api/fact-check
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                                  │
│                                                                      │
│  ┌──────────┐   ┌────────────┐   ┌─────────────┐   ┌────────────┐  │
│  │  News     │──▶│  Article    │──▶│  Embedding  │──▶│  Vector    │  │
│  │  Fetcher  │   │  Extractor │   │  Service    │   │  Store     │  │
│  │ (NewsAPI) │   │ (BS4)      │   │ (Sentence-  │   │ (FAISS)   │  │
│  └──────────┘   └────────────┘   │ Transformers)│   └─────┬──────┘  │
│                                   └─────────────┘         │         │
│                                                           ▼         │
│                                   ┌─────────────┐   ┌────────────┐  │
│                                   │  LLM         │◀──│  RAG       │  │
│                                   │  Analyzer    │   │  Pipeline  │  │
│                                   │ (GPT-4o-mini)│   │ (LangChain)│  │
│                                   └──────┬───────┘   └────────────┘  │
│                                          │                           │
│                                          ▼                           │
│                              ┌───────────────────┐                   │
│                              │ FactCheckResponse  │                  │
│                              │ verdict, confidence│                  │
│                              │ explanation, links │                  │
│                              └───────────────────┘                   │
└─────────────────────────────────────────────────────────────────────┘
```

### Pipeline Flow

```
User Claim
  → Backend API receives claim
  → System searches internet for news articles (NewsAPI)
  → Extracts article text (BeautifulSoup)
  → Converts articles into embeddings (Sentence-Transformers)
  → Stores embeddings in vector database (FAISS)
  → Retrieves most relevant articles (similarity search)
  → Sends evidence + claim to LLM (GPT-4o-mini via LangChain)
  → LLM performs fact-check analysis
  → Returns verdict, confidence score, explanation, and evidence links
  → Frontend dashboard displays results
```

---

## Technology Stack

| Layer            | Technology                          |
|------------------|-------------------------------------|
| **Backend**      | Python, FastAPI, Uvicorn            |
| **AI / ML**      | Sentence-Transformers, LangChain    |
| **LLM**          | OpenAI GPT-4o-mini                  |
| **Vector DB**    | FAISS (faiss-cpu)                   |
| **News Search**  | NewsAPI                             |
| **Scraping**     | newspaper3k, BeautifulSoup4         |
| **Frontend**     | React (Vite), Vanilla CSS           |
| **Deployment**   | Vercel (FE), Render/Railway (BE)    |

---

## Folder Structure

```
ai-fact-checker/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Environment configuration
│   │   ├── models/
│   │   │   ├── request_models.py    # Pydantic request schemas
│   │   │   └── response_models.py   # Pydantic response schemas
│   │   ├── routes/
│   │   │   └── factcheck.py     # POST /api/fact-check endpoint
│   │   ├── services/
│   │   │   ├── news_fetcher.py      # NewsAPI search ✅
│   │   │   ├── article_extractor.py # newspaper3k extraction ✅
│   │   │   ├── evidence_collector.py # Combined pipeline ✅
│   │   │   ├── embedding_service.py # Sentence-Transformer embeddings
│   │   │   ├── vector_store.py      # FAISS vector operations
│   │   │   ├── rag_pipeline.py      # RAG retrieval + analysis
│   │   │   └── llm_analyzer.py      # LLM verdict generation
│   │   └── utils/
│   │       └── helpers.py       # Utility functions
│   ├── vector_db/               # FAISS index storage
│   ├── .env.example             # Environment variable template
│   └── requirements.txt         # Python dependencies
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   └── ResultCard.jsx   # Verdict display card
│   │   ├── pages/
│   │   │   └── Home.jsx         # Main fact-check page
│   │   ├── services/
│   │   │   └── api.js           # Backend API client
│   │   ├── App.jsx              # Root component
│   │   ├── main.jsx             # React entry point
│   │   └── index.css            # Global styles
│   ├── package.json
│   └── vite.config.js
│
├── README.md                    # This file
└── .gitignore
```

---

## Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **NewsAPI key** — [Get one free](https://newsapi.org)
- **OpenAI API key** — [Get one here](https://platform.openai.com)

### Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Start the server
uvicorn app.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000` with docs at `/docs`.

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

The UI will be available at `http://localhost:5173`.

---

## API Reference

### `POST /api/fact-check`

**Request:**
```json
{
  "claim": "NASA discovered alien life"
}
```

**Response (Full RAG Pipeline):**
```json
{
  "claim": "NASA discovered alien life",
  "verdict": "FALSE",
  "confidence": 0.91,
  "explanation": "No verified scientific or governmental source confirms this claim.",
  "evidence": [
    {
      "title": "NASA denies alien discovery rumors",
      "url": "https://...",
      "source": "Reuters"
    }
  ]
}
```

| Field          | Type     | Description                           |
|----------------|----------|---------------------------------------|
| `verdict`      | string   | `TRUE`, `FALSE`, or `UNVERIFIED`      |
| `confidence`   | float    | 0.0 – 1.0 confidence score           |
| `explanation`  | string   | LLM's reasoning for the verdict       |
| `evidence`     | array    | Source articles used in analysis      |

---

## Development Progress

- [x] **STEP 0** — Project foundation & architecture
- [x] **STEP 1** — News search (NewsAPI) & article extraction (newspaper3k)
- [x] **STEP 2** — Embeddings (Sentence-Transformers) & vector search (FAISS)
- [x] **STEP 3** — LLM fact-checking engine (RAG with GPT-4o-mini)
- [x] **STEP 4** — Confidence scoring & source credibility engine
- [x] **STEP 5** — React dashboard UI
- [x] **STEP 6** — Screenshot Fact-Checking (OCR)
- [x] **STEP 7** — Claim History Database System
- [x] **STEP 8** — Fake News Analytics

---

## STEP 1 — News Evidence Collection

| Service | File | Technology | Purpose |
|---------|------|------------|---------|
| News Fetcher | `news_fetcher.py` | NewsAPI | Search for relevant articles by keyword |
| Article Extractor | `article_extractor.py` | newspaper3k | Download & extract full article text |
| Evidence Collector | `evidence_collector.py` | — | Orchestrates search + extraction pipeline |

```
Claim → NewsAPI Search → Top 5 Articles → newspaper3k Extraction → Structured Evidence
```

---

## STEP 2 — Embeddings & Vector Search

| Service | File | Technology | Purpose |
|---------|------|------------|---------|
| Embedding Service | `embedding_service.py` | Sentence-Transformers (`all-MiniLM-L6-v2`) | Convert text → 384-dim vectors |
| Vector Store | `vector_store.py` | FAISS (`IndexFlatIP`) | Store & search embeddings |
| Evidence Retriever | `evidence_retriever.py` | — | Orchestrate embed → store → search |

```
Articles → Sentence-Transformer → FAISS Index → Claim Embedding → Top 3 Relevant
```

---

## STEP 3 — LLM Fact-Checking Engine (RAG)

| Service | File | Technology | Purpose |
|---------|------|------------|---------|
| LLM Analyzer | `llm_analyzer.py` | OpenRouter / OpenAI | Analyze claim + evidence → verdict |
| Fact-Check Engine | `factcheck_engine.py` | — | Orchestrate full pipeline |

```
Claim + Top 3 Evidence → Structured Prompt → LLM → Verdict + Explanation
```

**Supported LLM providers** (via `OPENAI_BASE_URL` config):
- OpenRouter (default) — free models available
- OpenAI GPT-4o-mini
- Any OpenAI-API-compatible endpoint (Llama, Mistral, etc.)

---

## STEP 4 — Confidence Scoring & Source Credibility

Multi-signal confidence scoring system similar to professional fact-checking platforms:

| Service | File | Purpose |
|---------|------|---------|
| Source Credibility | `source_credibility.py` | Trust scores for 30+ news sources (0.6–0.95) |
| Confidence Engine | `confidence_engine.py` | Weighted multi-signal confidence scoring |

**Confidence formula:**
```
Final = 0.50 × LLM confidence
      + 0.30 × avg similarity score
      + 0.20 × avg source credibility
      + 0.05 (bonus if 2+ credible sources agree)
```

**Signals used:**
- 🤖 **LLM reasoning confidence** — the model's self-reported certainty
- 🔍 **Semantic similarity** — how relevant the evidence is to the claim
- 📰 **Source credibility** — editorial trustworthiness of publishers
- 🤝 **Multi-source agreement** — bonus when credible sources corroborate

---

## STEP 5 — React Dashboard

Full-stack AI dashboard where users can submit claims and view AI-generated fact-checking results with evidence.

| Component | File | Purpose |
|-----------|------|---------|
| ClaimInput | `ClaimInput.jsx` | Input field + submit button |
| LoadingSpinner | `LoadingSpinner.jsx` | Animated loading state |
| ResultCard | `ResultCard.jsx` | Verdict badge + explanation |
| ConfidenceMeter | `ConfidenceMeter.jsx` | Visual confidence bar + breakdown |
| EvidenceList | `EvidenceList.jsx` | Clickable source article cards |

**User Flow:** Enter claim → Click "Check Fact" → Loading spinner → Verdict + confidence + evidence

**Design:** Premium dark theme, Inter font, glassmorphic input, gradient accents, responsive layout.

---

## STEP 6 — Screenshot Fact-Checking OCR

Allows users to upload an image of a news claim or social media post and automatically extract the text for fact-checking.

| File | Purpose |
|------|---------|
| `ocr_service.py` | Runs Tesseract OCR on uploaded images with PIL preprocessing |
| `ocr_factcheck.py`| Exposes `POST /api/fact-check-image` endpoint for multipart uploads |
| `ImageUpload.jsx` | React component for drag-drop/uploading screenshots |

**Pipeline:** Screenshot uploaded → `pytesseract`/Cloud API extraction → Claim detected → Passed into existing RAG fact-checking pipeline → Final verdict displayed.

---

## STEP 7 — Claim History Database System

Stores every fact-check result securely in a relational database so users can browse, search, and retrieve previous fact checks instantly.

**Tech Used:** SQLite + SQLAlchemy + FastAPI

1. **Database Persistence:** Every time a verdict is generated by the LLM, the claim, verdict, multi-signal confidence score, reasoning explanation, and the exact articles used as evidence are serialized and stored.
2. **Dashboard History Panel:** The React frontend now includes a "Recent Fact Checks" section displaying the latest records.
3. **Database Search API:** Users can query `/api/history/search?q=keyword` using the UI to quickly verify if a claim has already been debunked in the past.

---

## STEP 8 — Fake News Analytics

The system features real-time metric tracking based on the facts verified in the SQLite database. Designed using robust SQL aggregations and visually mapped via Recharts on an independent `/analytics` React page.

**Features Available:**
1. **Fact-Check Activity Over Time:** A timeline plotting usage density and historical verifications.
2. **Trending Claims:** Most frequently checked statements algorithmically ranked.
3. **Most Common False Claims:** Highlights the most frequently proven misinformation pieces directly filtering for `FALSE` LLM output states.

---

## Future Improvements

- [ ] Persist FAISS index to disk across requests
- [ ] Add claim history and caching
- [ ] Implement user authentication
- [ ] Add batch fact-checking support
- [ ] Deploy to Vercel (frontend) + Render (backend)
- [ ] Add automated tests (pytest + React Testing Library)
- [ ] Implement WebSocket for real-time pipeline progress

---

## License

MIT
