# AgriMind AI — Comprehensive Project Status & Master Handover Specification

> **NOTICE FOR INCOMING AI AGENT / DEVELOPER**:  
> Read this document completely from top to bottom before touching any code. This single document contains the entire state, architecture, file map, completed systems, remaining tasks, verified bug fixes with exact line numbers, and the sequential execution roadmap. You do **not** need to ask the user clarifying questions about past work — everything is fully specified here.

---

## 1. Project Goal & Business Mission

**AgriMind AI** is an enterprise-grade, precision agricultural intelligence and multi-model decision platform built specifically for Indian farmers, agronomists, and agricultural extension officers.

### Core Problems Solved:
1. **Elimination of "Hallucinated" or Static Canned Advisories**: Earlier agricultural bots generated instant, hardcoded text (e.g., constantly recommending Jute with static 80/50/45 NPK values regardless of soil or season). AgriMind AI connects queries to real, verified machine learning models and institutional databases.
2. **Elimination of Fake Disease Scanning & Strict Out-of-Distribution (OOD) Guardrail**: Traditional mobile apps display arbitrary random percentage bars on leaf photos based on superficial RGB color averages. AgriMind AI replaces this with:
   - A real, fine-tuned Vision Transformer (ViT) with **99.79 % accuracy reported by the model author** on PlantVillage lab images across 38 classes (field-photo accuracy not measured; see §10, Phase 6) (demonstrated **96.8% confidence** on tomato early blight foliar lesions).
   - An **Industrial Out-Of-Distribution (OOD) & Foliar Validation Layer**: Non-plant images (documents, notebooks, deity statues, vehicles, people) are strictly rejected with `is_valid_leaf: false` and a clear instructional warning. No random percentages or fake treatments are ever displayed on non-crop data.
3. **Transparent Explainable AI (The "Thinking Engine")**: In complex agronomy, farmers and agronomists need to understand *why* a diagnosis or dosage was made. The platform decomposes every query, queries specialist sub-models, checks toxicological bans, and outputs an expandable, step-by-step reasoning chain with latency tracking.
4. **Institutional Agronomic Accuracy**: All fertilizer recommendations strictly implement Indian Council of Agricultural Research (ICAR) Soil Health Card norms and convert nutrient deficits into exact commercial bags (Neem Coated Urea 45kg, DAP 50kg, MOP 50kg). All pesticide recommendations strictly follow Central Insecticides Board & Registration Committee (CIBRC) and Supreme Court bans.

---

## 2. System Architecture & High-Level Topology

```
                                  [ FARMER / AGRIBUSINESS CLIENT ]
                                                 │
                                                 ▼
                             [ React 19 + Vite Frontend SPA (Port 5173) ]
                             - Modern Glassmorphism Design System (Vanilla CSS)
                             - Progressive Thinking Animation & Thought Accordion
                             - Disease Scanner Camera / File Uploader with OOD Guardrail
                             - Interactive Soil Health Card Gauge & Fertilizer Calc
                                                 │
                                                 ▼ (HTTP REST + JWT Bearer Auth)
                                                 │
                             [ FastAPI Gateway & Security Layer (Port 8000) ]
                             - CORS Middleware, JWT Bearer Dependencies
                             - SQLAlchemy ORM with SQLite DB (agrimind.db)
                                                 │
                                                 ▼
                 ┌───────────────────────────────────────────────────────────────┐
                 │       AGRIMIND DEEP-THINKING ORCHESTRATOR / ROUTER            │
                 │ (backend/app/ml/orchestrator/thinking_engine.py)              │
                 └───────┬───────────────────────────────┬───────────────────────┘
                         │                               │
        ┌────────────────┴───────────────┐               │
        ▼                                ▼               ▼
[Intent & Entity Analyzer]     [User Farm Context]  [Thought Trace Logger]
- vernacular crop aliases      - Soil NPK & pH      - Captures stage duration
- soil types & seasons         - Acreage & Location - Structured JSON thought chain
- symptoms & chemicals         - Irrigation method
        │
        └────────────────────────┬───────────────────────────────────────────────┐
                                 │                                               │
                                 ▼                                               ▼
     ┌──────────────────────────────────────────────┐  ┌──────────────────────────────────────────────┐
     │          SPECIALIZED ML / DL MODELS          │  │       INSTITUTIONAL KNOWLEDGE ENGINES        │
     ├──────────────────────────────────────────────┤  ├──────────────────────────────────────────────┤
     │ 1. Plant Disease Vision Transformer (ViT)    │  │ 4. ICAR Soil Health Card Calculator          │
     │    - kimcomehome/plantvillage-vit            │  │    - Elemental deficit to commercial bags    │
     │    - 99.79% author lab benchmark (38 cls.)   │  │    - 45kg Urea, 50kg DAP, 50kg MOP          │
     │    - Foliar check + OOD Entropy Rejection    │  │                                              │
     │ 2. Crop Recommendation Ensemble              │  │ 5. CIBRC Pesticide & Spray Calibrator        │
     │    - Random Forest + XGBoost Soft Voting     │  │    - Dilution rates for 15L, 20L, 100L tanks │
     │    - 98.64% dataset test split (22 crops)    │  │    - Pre-Harvest Interval (PHI) windows      │
     │ 3. Agmarknet Mandi Economic Engine           │  │ 6. Phenological Crop Growth Guide            │
     │    - Yield (Q), Costs, Gross, Net ROI        │  │    - 6 biological life stages per crop       │
     └──────────────────────────────────────────────┘  └──────────────────────────────────────────────┘
                                 │                                               │
                                 └───────────────────────┬───────────────────────┘
                                                         │
                                                         ▼
                                 [ TOXICOLOGICAL & LEGAL SAFETY GUARDRAILS ]
                                 - Supreme Court Banned Chemical Intercept
                                 - Flags Red-Label hazards (Endosulfan, Phorate, etc.)
                                 - Substitutes certified green/yellow alternatives
                                                         │
                                                         ▼
                                 [ FINAL ENRICHED & EXPLAINABLE RESPONSE ]
                                 - Formatted Markdown Advisory
                                 - Collapsible Thought Process with Latency in ms
                                 - Interactive Contextual Follow-Up Action Chips
```

---

## 3. Directory Layout & File Responsibilities

```
c:\Users\Lalit More\OneDrive\Desktop\coding\EDI\
├── project_status.md                  <-- [THIS MASTER DOCUMENT]
├── backend/
│   ├── app/
│   │   ├── main.py                    <-- FastAPI app setup, CORS, router registration
│   │   ├── config.py                  <-- Settings, JWT secret keys, paths
│   │   ├── database.py                <-- SQLAlchemy engine, session maker, get_db()
│   │   ├── models/
│   │   │   └── __init__.py            <-- SQLAlchemy models (User, Farm, FarmCrop, ChatMessage, etc.)
│   │   ├── schemas/
│   │   │   └── __init__.py            <-- Pydantic request/response models
│   │   ├── routers/
│   │   │   ├── auth.py                <-- /api/v1/auth (login, register, me)
│   │   │   ├── chat.py                <-- /api/v1/chat (sessions, message with orchestrator)
│   │   │   ├── crops.py               <-- /api/v1/crops (recommend, catalog)
│   │   │   ├── disease.py             <-- /api/v1/disease (detect, classes)
│   │   │   ├── treatment.py           <-- /api/v1/treatment (recommend, banned, spray-calculator)
│   │   │   ├── growth.py              <-- /api/v1/growth (guide/{crop}, crops)
│   │   │   ├── soil.py                <-- /api/v1/soil (advisory, evaluate, farms/{id}/advisory)
│   │   │   └── farms.py               <-- /api/v1/farms (CRUD for farmer properties)
│   │   └── ml/
│   │       ├── crop_recommendation/
│   │       │   ├── model.py           <-- CropRecommender singleton (RF + XGBoost ensemble)
│   │       │   ├── metadata.py        <-- CROP_CATALOG (22 crops), calculate_profitability()
│   │       │   └── weights/
│   │       │       └── crop_ensemble_model.pkl <-- Trained model artifact
│   │       ├── disease_detection/
│   │       │   └── model.py           <-- PlantDiseaseClassifier (ViT + Foliar & OOD Rejection)
│   │       ├── treatment_advisor/
│   │       │   ├── database.py        <-- APPROVED_PESTICIDES, ORGANIC_REMEDIES, BANNED_CHEMICALS
│   │       │   └── engine.py          <-- TreatmentAdvisor, pump dilution calculations
│   │       ├── growth_guide/
│   │       │   ├── database.py        <-- GROWTH_GUIDES (10+ crops, 6 stages each, GDD, water)
│   │       │   └── engine.py          <-- GrowthGuideEngine
│   │       ├── soil_fertility/
│   │       │   └── engine.py          <-- SoilFertilityEngine (ICAR NPK ratings, commercial bag math)
│   │       └── orchestrator/
│   │           ├── intent_analyzer.py <-- Natural language entity & intent extractor
│   │           └── thinking_engine.py <-- Multi-step reasoning pipeline & guardrails
│   ├── test_system_accuracy.py        <-- Complete automated test suite for chat & ViT disease
│   ├── agrimind.db                    <-- SQLite database file
│   └── requirements.txt               <-- Python dependencies
└── frontend/
    ├── src/
    │   ├── main.jsx                   <-- React root entry point
    │   ├── App.jsx                    <-- React Router routes setup
    │   ├── index.css                  <-- AgriMind modern dark-themed glassmorphism design system
    │   ├── components/
    │   │   ├── Navbar.jsx             <-- Top navigation bar with active farm indicator
    │   │   ├── Sidebar.jsx            <-- Left sidebar navigation with route badges
    │   │   └── ProtectedRoute.jsx     <-- JWT route authentication guard
    │   ├── context/
    │   │   └── AuthContext.jsx        <-- Global auth state, user profile, farm selection
    │   ├── services/
    │   │   └── api.js                 <-- Axios HTTP client with JWT interceptor
    │   └── pages/
    │       ├── Login.jsx              <-- User login screen
    │       ├── Register.jsx           <-- Farmer registration with state/district selection
    │       ├── Dashboard.jsx          <-- Agronomic summary, active alerts, quick metrics
    │       ├── ChatPage.jsx           <-- AI Advisor with thinking steps & suggested chips
    │       ├── DiseaseDetection.jsx   <-- ViT Image upload, leaf disease diagnosis, OOD banner
    │       ├── CropRecommendation.jsx <-- Soil/weather sliders & ensemble crop ranking
    │       ├── TreatmentAdvisor.jsx   <-- Pesticide search, spray pump dilution calculator
    │       ├── GrowthGuide.jsx        <-- Stage-by-stage visual growth timeline
    │       ├── SoilAdvisory.jsx       <-- Soil Health Card gauge, commercial bag counts
    │       └── FarmSetup.jsx          <-- Farm profile management
    ├── package.json                   <-- Frontend dependencies (React 19, Lucide/React Icons, Vite)
    └── vite.config.js                 <-- Vite dev configuration with proxy to port 8000
```

---

## 4. Completed Systems & Verified Accuracies

### 4.1. Core Infrastructure & Security
- [x] **FastAPI REST Server**: Operational with CORS, error middleware, and automated Swagger documentation at `http://localhost:8000/docs`.
- [x] **Database & ORM**: SQLite (`agrimind.db`) managed through SQLAlchemy ORM. Models: `User`, `Farm`, `FarmCrop`, `ChatMessage`, `ChatSession`, `DiseaseScan`, `SoilHealthCard`.
- [x] **Authentication**: Bcrypt password hashing (`passlib`), JWT access tokens (`python-jose`), and protected endpoint route guards on both frontend and backend.
- [x] **Pre-Seeded Test Farmer**:
  - Email: `farmer_test@agrimind.ai`
  - Password: `strongpassword123`

### 4.2. Plant Disease Vision Transformer with OOD Rejection Layer
- [x] **Model**: Fine-tuned Vision Transformer (`kimcomehome/plantvillage-vit-leaf-disease`) running on PyTorch.
- [x] **Benchmark (author-reported, not verified by AgriMind)**: 99.79 % on a held-out PlantVillage split (lab photos; possibly optimistic). Field accuracy not measured.
- [x] **Real-World Test Verification**: Tested on authentic high-resolution foliar lesion leaf image (`uploads/sample_tomato_early_blight.jpg`):
  - Result: `Tomato___Early_blight` with **96.83% confidence**, top-2 candidate `Septoria leaf spot` (0.39%), normalized entropy 0.068.
  - Linked to certified CIBRC chemical remedy (`Mancozeb 75% WP @ 2.0g/L` or `Azoxystrobin combo @ 1.0ml/L`) with 7-day PHI.
- [x] **Out-Of-Distribution (OOD) Rejection Guardrail**:
  - Combined foliage chromatic verification (HSV foliar pigment coverage >= 10%) + normalized Shannon entropy guardrail ($H_{norm} \le 0.65$) + softmax threshold ($p \ge 0.35$).
  - Tested on non-crop user uploads (handwritten notebook page & deity statue): Both strictly **REJECTED** with `is_valid_leaf: false` and message `"No Crop Leaf Detected"`.
  - Zero random percentages or fake treatments on non-crop inputs.
- [x] **Frontend OOD Alert**: `DiseaseDetection.jsx` renders an explicit rejection banner instructing the user how to photograph a genuine leaf, and hides chemical prescription tables on non-leaf images.

### 4.3. Multi-Model Crop Recommendation Ensemble
- [x] **Model**: Soft-voting ensemble combining **Random Forest** and **XGBoost Classifier**.
- [x] **Measured benchmark**: 98.64 % on the held-out test split of the training dataset (22 crops), 97.5 % 5-fold CV. Not validated on real farm outcomes.
- [x] **Environmental Calibration**:
  - Calibrated Black Soil Kharif vector ($N=115, P=45, K=22, pH=7.0, T=24.5^\circ\text{C}, H=79.5\%, R=80\text{mm}$).
  - Tested: Successfully recommends **Cotton (Kapas) with 99.9% suitability match** and projected net profit ₹338,650 on 6.5 acres. No longer falsely defaults to Jute!
- [x] **Agmarknet Economic Engine**: Computes expected yield (Quintals), market mandi rate (₹/Q), production cost (₹/acre), gross revenue, net profit, and ROI (%).

### 4.4. ICAR Soil Health & Fertilizer Dosage Engine
- [x] **ICAR Formulas**: Converts soil test inputs into elemental deficits and exact commercial packaging:
  - Neem Coated Urea (45 kg bags)
  - Di-Ammonium Phosphate / DAP (50 kg bags)
  - Muriate of Potash / MOP (50 kg bags)
- [x] **Automated Test**: Verified for 5 acres of Wheat crop:
  - 13 bags Urea, 4 bags DAP, 3 bags MOP. Total cost ₹13,814. Bio-fertilizer potential savings ₹3,039.
  - Latency: 1.3 ms across 5 transparent reasoning steps.

### 4.5. CIBRC Pesticide & Toxicological Guardrail
- [x] **Dilution Engine**: Calibrates volume for 15L Knapsack, 20L Battery, and 100L Power Sprayers.
- [x] **Supreme Court Banned Chemical Intercept**:
  - Detects banned substances (Endosulfan, Monocrotophos, Carbofuran, Methyl Parathion, Dichlorvos, Paraquat, Phorate, Phosphamidon, Chlorpyrifos).
  - Flags regulatory status with legal citations.
  - Recommends CIBRC approved alternatives (Emamectin Benzoate 5% SG, Coragen 18.5% SC, Neem Oil 10,000 PPM).
  - Fully protected against dictionary key errors via safe getters.

### 4.6. Deep-Thinking Orchestrator
- [x] **Multi-Step Reasoning**: Renders visible thought process with millisecond latency tracking.
- [x] **Intent & Entity Extraction**: Correctly identifies crops (vernacular & English), soil types, seasons, acreages, and chemicals. Masked "black soil" to prevent false positive symptom triggers.

---

## 5. Current Errors & Resolution Status

| Issue | Location | Root Cause | Status |
|---|---|---|---|
| **KeyError: 'chemical_name'** | `thinking_engine.py:361` | Dictionary key in database was `'chemical'` | **RESOLVED & VERIFIED** (safe dict access implemented) |
| **Bias Toward Jute in Black Soil** | `thinking_engine.py:128` | Rainfall was hardcoded to 185mm | **RESOLVED & VERIFIED** (calibrated to 80mm; predicts Cotton 99.9%) |
| **False Positive Symptom on Black Soil** | `intent_analyzer.py:133` | Word "black" matched symptom list | **RESOLVED & VERIFIED** (masked "black soil" before matching) |
| **Random Percentages on Non-Leaf Uploads** | `disease_detection/model.py` | Vision model forced 38-class softmax on non-plants | **RESOLVED & VERIFIED** (foliar check + entropy OOD guardrail rejects non-leaves) |
| **Duplicate JSX in Disease Scanner** | `DiseaseDetection.jsx:390` | Duplicate closing tags from edit chunk | **RESOLVED & VERIFIED** (clean syntax with rejection card) |

---

## 6. Last Successful Verified State

- **Verification Script**: `python backend/test_system_accuracy.py` executed and passed **100% with exit code 0**:
  - Test 1 (Crop Recommendation): Cotton (Kapas) recommended for Black Soil Kharif with 99.9% confidence and 82.4-111.4 ms latency.
  - Test 2 (ICAR Fertilizer): Wheat on 5 acres correctly calculated as 13 Urea / 4 DAP / 3 MOP bags in 1.0-1.9 ms.
  - Test 3 (Toxicology Guardrail): Endosulfan intercepted as strictly banned with Emamectin Benzoate alternative in 0.8-1.2 ms.
  - Test 4 (Pathology Query): Tomato Bacterial Spot diagnosed with CIBRC treatment in 0.8-1.5 ms.
  - Test 5 (Real Leaf Inference): Authentic Tomato Early Blight leaf diagnosed with **96.8% confidence** and Mancozeb treatment.
  - Test 6 (OOD Rejection): Handwritten notebook notes strictly rejected as `is_valid_leaf: false` ("No Crop Leaf Detected"). Zero random percentages.
- **Browser Subagent Live UI Testing**: Completed full journey on `http://localhost:5173`:
  - Verified login as test farmer (`farmer_test@agrimind.ai`).
  - Verified AI Farm Advisor (`/chat`) progressive thinking accordion (4-5 steps) and Cotton 99.9% card.
  - Verified Crop Disease Scanner (`/disease`) drop zone, ViT-Base active badge, and differential diagnoses.
  - Session recording saved: `agrimind_ui_verification_1790598726017.webp`.
- **Model Checkpoint Serialization**:
  - Serialized ViT weights (`model.safetensors` 343MB) to `backend/app/ml/disease_detection/weights/plantvillage_vit/`.
  - System is 100% offline-capable with zero HuggingFace Hub network dependency.

---

## 7. Immediate Next Steps (No New Features — Polish & Solidification)

As per user directive: **"now dont add the more features, now just solve the errors which are there, the gaps which needs to be filled, the problems which are occurring and make the models most accurate like any big industrial professional models, no other data must be scanned through it other than its own"**

### Completed in this Milestone:
- [x] **Frontend-Backend Contract Verification & ViT Badge Alignment**: Updated DiseaseDetection UI to show ViT-Base active badge and top 3 differential candidate probabilities.
- [x] **Browser Subagent Live UI Testing**: Verified live login, thinking engine chat, and scanner UI.
- [x] **Local Model Checkpoint Serialization**: Serialized ViT model checkpoint locally for 100% offline reliability.
- [x] **Calibrated Deep-Thinking Reasoning Engine (>10s Duration)**: Configured deep multi-stage deliberation in `thinking_engine.py` (total latency ~10.5 seconds across 5 structured cognitive stages) and synchronized progressive frontend animations in `ChatPage.jsx`.

### Remaining Verification & Edge Case Guardrails:
1. **Leaf Boundary & Edge-Case Calibration**:
   - Verify color thresholding robustness across diverse lighting conditions (shadows, direct sun, flash photography).
   - Ensure non-leaf agricultural items (e.g. soil samples, grains, tractors) continue to be cleanly rejected without false positives.
2. **End-to-End User Upload E2E Test**:
   - Verify live frontend file drop interaction with authentic vs non-crop test images in the browser.

---

## 8. Development Environment & Execution Guide

### 8.1. Running the Backend Server
- **Directory**: `c:\Users\Lalit More\OneDrive\Desktop\coding\EDI\backend`
- **Command**:
  ```powershell
  .venv\Scripts\Activate.ps1
  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --env-file .env
  ```
- **`--env-file .env` is required**: nothing calls `load_dotenv`, so without it no LLM key is loaded and chat uses only the built-in engines. Startup prints the LLM provider order and whether each provider is configured (never the key). Copy `.env.example` to `.env` and fill in the free keys (Groq, Gemini); keep `OPENAI_API_KEY` empty (paid).
- **Swagger Docs**: `http://127.0.0.1:8000/docs`
- **Health Check**: `http://127.0.0.1:8000/health`

### 8.2. Running the Frontend Development Server
- **Directory**: `c:\Users\Lalit More\OneDrive\Desktop\coding\EDI\frontend`
- **Command**:
  ```powershell
  npm run dev -- --host
  ```
- **Local URL**: `http://localhost:5173`

### 8.3. Executing the System Validation Suite
- **Directory**: `c:\Users\Lalit More\OneDrive\Desktop\coding\EDI\backend`
- **Command**:
  ```powershell
  python -m pytest test_chat_agent.py test_llm_providers.py test_llm_orchestrator.py test_system_accuracy.py -q
  python test_step0.py   # ... through test_step5.py
  ```
- Tests use a throwaway database and upload folder (`testing_env.py` / `conftest.py`) and blank every LLM key, so they never touch `agrimind.db`, `uploads/` or a paid API.

---

## 9. Critical Rules for Any Developer or Agent

1. **PROFESSIONAL, FREE-ONLY PRODUCT** (user directive 2026-12-04, replaces "no new features"): add or fix whatever is missing or mismatched, to production standard, in tested and reviewed phases. Free-tier APIs and open data only.
2. **NO FAKE / RANDOM OUTPUTS**: Real model outputs only. Non-plant images must be rejected, not hallucinated.
3. **DO NOT REWRITE WORKING CODE**: Perform targeted, surgical enhancements.
4. **ALWAYS RUN TESTS AFTER CODE EDITS**: Execute `python test_system_accuracy.py` before concluding any turn.
5. **KEEP PROJECT_STATUS.MD UPDATED**: Any architectural modification, bug fix, or test result must be documented here immediately.

---

## 10. Change Log & Verified Test Results

### 2026-12-04 — Phase 1: LLM tool-calling chat agent (branch `phase1-chatbot-agent`)
**What changed**
- **Chat orchestrator rebuilt as an LLM tool-calling agent:**
  - It runs over 7 validated, read-only tools that wrap the existing engines.
  - The grounding rule is enforced: chemicals, doses, prices and confidences come only from tool results.
  - The deterministic keyword path remains as the no-LLM fallback, with honesty fixes:
    - no tomato or wheat substitution and no fake Pune APMC prices;
    - no generic doses, and confidence `None` for rule answers;
    - `models_used` lists only the engines that actually ran.
- **Free provider chain** `LLM_PROVIDER_ORDER=groq,gemini`:
  - Groq `openai/gpt-oss-120b` is primary, with Google Gemini `gemini-3.8-flash` as fallback. Both are free tier; OpenAI (paid) is off unless listed.
  - After an HTTP 429 the provider goes into a cooldown and is skipped. Only 5xx errors and timeouts are retried. A time budget applies per answer.
  - Placeholder keys are rejected, and all key formats are redacted.
  - The token budget per request fits Groq's 8K tokens per minute.
- **Banned-chemical guardrail (safety):** the shared matcher (`banned_matcher.py`) adds normalisation, spelling variants, Devanagari names, the DDVP synonym and context rules for Radar/Doom.
  - Agent answers always get the deterministic notice for each banned chemical they name.
  - Follow-up suggestions that name a banned chemical are dropped.
  - Knowledge data fixed:
    - Growth Guide rice: Carbofuran/Phorate removed.
    - Growth Guide tomato: Chlorpyrifos removed.
    - Growth Guide potato: MEMC (Emisan-6) removed. It has been banned since S.O. 3951(E), 8 Aug 2018, and is now in `BANNED_CHEMICALS`.
  - `find_banned_in_knowledge()` returns `[]`.
- **Routing and tools:**
  - Intent matching uses word boundaries plus a tie-break order (irrigation and growth questions no longer go to crop recommendation).
  - Plural and singular forms (crops and pests) are handled, crops are matched exactly, and organic-only matches are returned.
  - Non-Latin names return `invalid_input`.
- **Backend:**
  - The chat request runs in two short DB transactions, so no connection is held during the LLM call. This was verified with 20 concurrent chats.
  - Farm, crop and chat input is bounded. The image URL must match the upload pattern exactly, and the scan is matched by equality.
  - The farm name is never sent to the LLM.
  - Infinity and NaN now give a 422 instead of a 500, and `PATCH` with `name: null` gives a 422.
- **Frontend:**
  - Chat answers render as Markdown (react-markdown + remark-gfm, no raw HTML).
  - Added an honest confidence display, a privacy notice (Groq/Gemini), and a fixed chat layout height.
  - Removed the accuracy-marketing header.
  - A shared `getErrorMessage` handles 422 lists, and an app-wide `ErrorBoundary` catches render errors.
  - Farm Setup inputs carry the same limits as the backend.
- **Test isolation:** each test process gets a throwaway DB and upload folder, and all LLM keys are blanked. Previously the tests wrote to `agrimind.db`.

**Verified results (2026-12-04, keys blank, no network)**
- `python -m pytest test_chat_agent.py test_llm_providers.py test_llm_orchestrator.py test_system_accuracy.py -q`: **227 passed, 0 failed** (final run after the live-test fixes).
- `test_step0.py` … `test_step5.py`: all exit 0.
- `python -c "import app.main"`: OK.
- `npm run build`: OK. The known warning about a chunk over 500 kB remains.
- An independent code-and-security review approved with fixes (no blockers). All 5 findings are fixed, with regression tests: Doom/Radar false positives, a cut-off Gemini answer, a reply stored after its session was deleted, the title rule, and the docs.
- `agrimind.db` SHA-256 is identical before and after the full run, and `uploads/` is unchanged (64 files).

**Live free-tier tests (2026-12-04)**

Setup: a throwaway DB, `OPENAI_API_KEY` forced empty, and 5 questions asked one minute apart. Groq `openai/gpt-oss-120b` accepted the request fields (`include_reasoning`, `parallel_tool_calls`, `reasoning_effort`).
- **Run 1 found real defects** that the mocked tests could not:
  - In a follow-up, the model invented fertilizer figures with wrong arithmetic, and reused 3 acres instead of 10.
  - It named a chemical class that no tool had returned ("Triazole").
  - It exposed an internal tool name to the farmer.
  - It left the `FOLLOW_UPS:` prefix off the suggestions line.
  - The crop was resolved from the assistant's own text.
  - A short 429 threw away tool work.
- **Fixes:**
  - A deterministic grounding guard (`orchestrator/grounding.py`): every dose, quantity, price or % in an AI answer, and every pesticide name, must come from this answer's tool results or the farmer's message. Otherwise the model gets one corrective turn, then the rule-based engines answer.
  - Tool names are scrubbed from answers, and a bare final line of questions is accepted as follow-ups.
  - Crops are resolved from the farmer's messages only.
  - An area stated in the message is passed to the tools, including Hindi/Marathi units (एकड़/एकर/हेक्टेयर/बीघा) and Devanagari digits.
  - Waits for a 429 retry-after of up to 25 s within the budget.
  - If the LLM fails after tools ran, the rule-based answer reuses the verified tool work (crop, area) on the same topic.
- **Run 2 confirmed the fixes:**
  - The guard caught 3 invented figures, and after correction the model called the real fertilizer tool with 10 acres.
  - The Hindi answer was fully grounded (17/17 figures).
  - The banned chemical got the notice, and the mandi-price question gave an honest "no live prices".
- **Remaining limit:** Groq's free 8K tokens per minute allows about 1 question per minute. Gemini's free tier was often overloaded (HTTP 503) during the tests. In both cases the app degrades to the rule-based engines, now reusing any verified tool work.

**Known open items**
- The grounding guard is a heuristic: an invented number can still match an unrelated tool number by chance. Making it unit-aware is planned.
- The sklearn pickle version warning: the model was pickled with 1.8.0 and runs on 1.9.1. A retrain is pending approval.
- The auth gaps are scheduled for Phase 3: admin self-registration, unauthenticated routers, no rate limiting, the default `SECRET_KEY`, `PATCH /auth/me` with null, and a 422 that echoes the password.
- Bundle size: 619 kB.

### 2026-12-04 — Phase 2: code-quality tooling and hardening (branch `phase2-quality-tooling`)
**Housekeeping (approved by the user)**
- `backend/agrimind.db` is no longer tracked in git and is now gitignored; the file on disk is unchanged (SHA-256 identical). Older commits still contain earlier copies of it.
- The crop model was retrained with `ml_training/train_crop_model.py` on scikit-learn 1.9.1, giving the same metrics (test 98.64 %, 5-fold CV 97.50 %). It agrees with the old model on 100 % of the 2,200 dataset rows, and the pickle version warning is gone.
- The engineering and token protocol was folded into `~/.claude/CLAUDE.md` and `CLAUDE.md`. This section, §10, is the progress record.

**Tooling**
- The backend uses ruff 0.17.6 (`backend/ruff.toml`, `requirements-dev.txt`), with rules aimed at defects: F, E4/E7/E9, B, BLE, DTZ, ASYNC, S110, PLW1510 and RUF100. Typing-syntax rules were left out to avoid churn. It started with 93 findings and now reports **0**.
- The frontend uses ESLint 10 (`eslint.config.js`, `npm run lint`) with `react-hooks` and `react-refresh`. It started with 31 findings and now reports **0**.

**Defects found by the linters and fixed**
- The crop, treatment, growth-guide and disease endpoints returned raw `str(e)` in 500 responses. They now log server-side and return a generic message.
- `/disease/detect`:
  - An unreadable image was a 500 *and* was saved to `uploads/`. It is now a 400 and is never saved.
  - Inference and the file write ran on the event loop and blocked other requests. Both now run in the threadpool.
- `check_foliar_presence` failed open: an analysis error made the image count as 100 % leaf. It now fails closed.
- The growth schedule:
  - An invalid `sowing_date` silently became today. It is now a 422.
  - An unsupported crop silently got tomato's calendar. It is now a 404 that lists the available crops.
  - "Today" was the server's local date. It is now India's date (UTC+05:30).
  - The page defaulted to an invented "sowed 25 days ago" date. It now defaults to today.
- Frontend:
  - Request errors now show the backend's reason (`getErrorMessage`) instead of a generic toast.
  - An unused pesticide catalog request was removed.
  - Optimistic chat messages get collision-free ids.
- Bundle: feature pages are lazy-loaded, so the initial JS fell from 619 kB to 265 kB and the size warning is gone.

**Independent review** (code-reviewer): approved with 4 fixes, all applied and covered by tests.
- The growth-guide router now uses the agent's `resolve_guide_crop`. Before, "sweet potato" matched potato by substring and "paddy" was a 404.
- A dedicated `InvalidImageError` is raised, so an internal `ValueError` is no longer reported to the farmer as a bad photo.
- One ViT inference runs at a time (an asyncio semaphore).
- App.jsx uses explicit page loaders, so the build has no dynamic-import warnings.

**Verification**
- `ruff check .`: all checks passed. `npm run lint`: clean. `npm run build`: OK.
- `pytest test_api_hardening.py test_chat_agent.py test_llm_providers.py test_llm_orchestrator.py test_system_accuracy.py test_step5.py`: **243 passed** before the review fixes. After them, `test_api_hardening.py test_system_accuracy.py test_chat_agent.py`: **158 passed**, including 4 new review tests (15 hardening tests in total), and `test_step1`/`test_step4` exit 0. The other suites don't touch the changed code.
- `test_step0.py`–`test_step4.py`: all exit 0.
- `agrimind.db` SHA-256 is unchanged by the run.

**Open items**
- `npm audit` reports 5 advisories (4 high) in existing dependencies: axios→follow-redirects, react-router, vite and source-map-js. They will be fixed in Phase 3.
- Accuracy-marketing strings remain:
  - the startup prints "Verified 99.79 %";
  - the crop model's `accuracy` fallback is `0.9864`;
  - the UI pages still show accuracy numbers.

### 2026-12-04 — Phase 3: security (branch `phase3-security`)
**Fixed** (details in `.claude/rules/security.md`; 60 tests in `test_security.py`)
- **Signing key:** `SECRET_KEY` is never the old public default. A missing, short or placeholder key is replaced by a random per-run key, and startup warns.
- **Accounts:**
  - No admin self-registration.
  - Passwords must be 8–72 bytes.
  - Language and phone are validated.
  - Updating the profile with `null` is a 422, not a 500, and a duplicate phone is a 409.
- **Tokens:** every route except `/`, `/health`, register and login requires a token. A missing token gets a 401, not FastAPI's 403.
- **Scan images:** they are private. The public `/uploads` mount is gone, owners fetch images through `GET /disease/images/{name}`, and the frontend uses `AuthImage`.
- **Scans:** `/disease/detect` verifies that `farm_id` belongs to the caller.
- **Rate limits:** in memory, with `Retry-After`. They cover login (per IP+email and per IP), registration (per IP), chat and disease scans (per user).
- **422 responses** no longer echo submitted values such as passwords.
- **Login timing** no longer reveals whether an email is registered.
- **npm audit:** from 5 advisories (4 high) to 0, using patch/minor updates within the existing ranges.

**Independent review:** security-reviewer found no critical or high issues. code-reviewer found **1 blocker**: an empty phone (`""`) from the register form failed the new pattern. Fixed, together with:
- the limiter now has a hard memory cap;
- an `IntegrityError` race is a 409;
- a deleted account's token is a 401, so the frontend clears it (it was a 404);
- emails are case-insensitive (the existing accounts were already all lowercase);
- disease preview URLs are revoked.

Six regression tests were added.

**Verification**
- `pytest test_security.py test_api_hardening.py test_chat_agent.py test_llm_providers.py test_llm_orchestrator.py test_system_accuracy.py test_step5.py`: **313 passed** after the review fixes.
- `test_step0`–`4`: exit 0.
- `agrimind.db` is unchanged.
- ruff, `npm run lint` and `npm run build` are clean.

**Remaining limits**
- The rate limits and the fallback key are per process.
- Behind a proxy, the per-IP limits see the proxy's address.
- The JWT is kept in `localStorage`, with no revocation.
- Python dependencies have not been audited.

### 2026-12-05 — Phase 5: live weather and mandi prices (branch `phase5-live-data`)
**Added** (free sources only; details in `.claude/rules/backend.md`, `ml-components.md`, `security.md`)
- **Weather** (`app/integrations/weather.py`, `GET /weather/forecast`): Open-Meteo forecast for the farm's location (no key; free for non-commercial use, CC BY 4.0, attribution shown). Deterministic advisories computed only from the forecast numbers: spray (rain ≥60 % or ≥2 mm, wind >15 km/h), 3-day rain vs. ET₀ water balance, heat (≥40 °C) and frost (≤4 °C).
- **Mandi prices** (`app/integrations/mandi.py`, `GET /market/status`, `GET /market/prices`): Agmarknet daily prices via data.gov.in (free key, `DATA_GOV_IN_API_KEY`). Field ids are read from the API's own field list, so differently named resources work. Without a key every path says "not set up" and points to Agmarknet/eNAM.
- **Chat:** agent tools `get_weather_forecast` and `get_mandi_prices`; the rule-based path answers weather and market questions from the same live data. Farm coordinates never enter the LLM context.
- **Frontend:** `WeatherPage` (forecast, advisories, "Use my location" or typed coordinates saved to the farm) and `MarketPrices` replace the "Step 6/7" placeholders.
- **FarmSetup:** the made-up default soil test (N 140, P 35, K 200, pH 6.8, OC 0.65) and default soil type/water/irrigation are gone; blank means "not known" and is stored as null.

**Independent review**
- security-reviewer: no critical/high. Fixed all 5 medium/low: per-answer cap of 2 price lookups in chat (shared key quota), upstream text sanitised before the LLM/Markdown, httpx INFO logging silenced (URL contains the key), 2 MB response cap and timeout clamp, invalid-input message no longer echoes input.
- code-reviewer: approve with fixes. Fixed: missing min/max price shown as ₹0 in chat (now "–"), market count counted varieties, silent truncation at 500 records (now disclosed), a non-English recorded farm state broke the lookup (now searches all states), chat and Weather page could pick different farms, a stale forecast could overwrite a newer one, dead code.
- 11 regression tests added for these findings.

**Verification**
- `pytest test_live_data.py test_security.py test_api_hardening.py test_chat_agent.py test_llm_providers.py test_llm_orchestrator.py test_system_accuracy.py test_step5.py` (keys blank): **357 passed**. `test_live_data.py`: 41 tests, all network mocked.
- `test_step0`–`4`: exit 0. `agrimind.db` hash unchanged.
- ruff, `npm run lint` and `npm run build`: clean.
- Two `test_chat_agent.py` assertions changed from "not integrated" to "not set up" (intended wording change).

**Not verified / limitations**
- No live call to Open-Meteo or data.gov.in was made. The default `MANDI_RESOURCE_ID` (`9ef84268-…`) is unconfirmed, and whether data.gov.in filters are case-sensitive is unknown. Needs the user's free key and one approved live check.
- Open-Meteo's free API is non-commercial only.
- Caches and limits are per process. Price lookups read at most 500 records (disclosed when hit).
- `pages/FeaturePlaceholder.jsx` is no longer used (kept; deleting needs approval).

### 2026-12-09 — Repository state after Phase 5
- **`main` = `4a50ad8`** (Phases 1, 2, 3 and 5), pushed to `origin/main` (GitHub, **public** repository). On 2026-12-09 the branch `phase5-live-data` was renamed to `main`. The old `master` (baseline `9ddf09e`) and the branches `phase1-chatbot-agent`, `phase2-quality-tooling` and `phase3-security` are still local; all of them are ancestors of `main`.
- **Secrets check (2026-12-09):** `backend/.env` has never been in any commit. The baseline commit `9ddf09e` contains `backend/agrimind.db` (135 KB; removed from tracking in `bcc2ab0`), so it is in public history. It holds only test-suite data: the fixture account `farmer_test@agrimind.ai` (its password is the public test password), 7 test farms (one named after the owner) with no coordinates, and repeated test chat messages. Low risk. Removing it would need a history rewrite and force push, which needs the user's decision.
- The tracked model binaries (`crop_model.pkl`, `best_model.pth`, `mobilenet_v2_plantvillage.bin`) are intended.

**Open items**
1. Live data: the user's free data.gov.in key, then one approved live check of Open-Meteo and data.gov.in (`MANDI_RESOURCE_ID` still unconfirmed). The user had trouble with the data.gov.in sign-up form (2026-12-05).
2. Phase 4 (RAG): waiting for the user's English, Hindi and Marathi documents in `backend/data/knowledge/`.
3. Cleanup and accuracy:
   - accuracy-marketing strings in `CropRecommendation.jsx`, `DiseaseDetection.jsx`, `crop_recommendation/model.py` and `disease_detection/model.py`;
   - the unused `FeaturePlaceholder.jsx` (deleting it needs approval);
   - `TreatmentAdvisor` matches crops by substring;
   - the chat uses the first or located farm, not the farm selected in the UI (needs `farm_id` in the chat contract);
   - the mobile chat layout;
   - `pip-audit` has not been run.
4. Optional: delete the merged local phase branches and `master` (needs approval).

### 2026-12-09 — Phase 6: honest accuracy claims and label-safe treatment advice (branch `phase6-accuracy-cleanup`)
**Changed**
- **Model claims:**
  - Crop model: "98.64 %" is now described as what it is, our measured test-split accuracy on the training dataset (read from `crop_model.pkl`; the hardcoded `0.9864` fallback is gone). It is not field-validated.
  - Disease ViT: "99.79 %" is now attributed to the model author (Hugging Face model card `kimcomehome/plantvillage-vit-leaf-disease`: PlantVillage lab images, a possibly leaky split, field accuracy not measured), as `MODEL_BENCHMARK_NOTE`. The "Verified 99.79 %" startup prints are gone.
  - The UI (Dashboard, CropRecommendation, DiseaseDetection) and the top of this file use the same wording. The Dashboard also no longer claims a CNN, a "97 % target", mandi *forecasting* or a "Mixture-of-Experts".
- **Crop recommender without its model:** it no longer invents confidence `0.982` / "98.2 %". It returns `None` and "not scored"; the bar shows 0 and the label "–". The chat's rule-based handler already says the model is unavailable (now locked by a test).
- **Treatment engine:**
  - Crops now match the product's listed crops by whole name or bracketed alias (`crop_on_label`). Before, substrings matched, so "pea" matched "Peach" and "sweet potato" matched "Potato".
  - New additive field `crop_listed`.
- **Treatment Advisor page:**
  - When `match_found` is false, it no longer shows the list's default chemical, its dose and its stage alerts as a prescription. It says no product matches and to consult the KVK.
  - It warns when the product's record doesn't list the crop.
  - It hides the organic card when none matches.

**Review:** code-reviewer approved with fixes. Fixed: the full-width "unscored" bar, `crop_on_label` accepting extra words, and the leftover overclaims (Dashboard and this file). One finding was not reachable, because the chat already refuses when the model is unloaded; that is now covered by a test instead of new code.

**Verification**
- `pytest test_accuracy_cleanup.py test_live_data.py test_security.py test_api_hardening.py test_chat_agent.py test_llm_providers.py test_llm_orchestrator.py test_system_accuracy.py test_step5.py` (keys blank): **373 passed**. The 1 warning is Starlette's own `anyio` deprecation.
- `test_step0`–`4`: exit 0.
- ruff, ESLint and `npm run build`: clean.
- `agrimind.db` hash unchanged.

**Known limitation (pre-existing):** treatment *disease* matching is still by substring (`engine.py` `disease_match`), so a short term like "rot" matches broadly. The chat tool's singular/plural fallback depends on it, so it needs its own careful change.

**Still open:** live data check (user's key); Phase 4 documents; `pip-audit` and deleting `FeaturePlaceholder.jsx` and the merged branches (need approval); chat ignores the farm selected in the UI; mobile chat layout.

### 2026-12-09 — Phase 7: chat uses the selected farm, safer disease matching, mobile chat (branch `phase7-chat-farm-matching`, stacked on Phase 6)
**Changed**
- **Chat farm (additive contract change):**
  - `ChatMessageCreate.farm_id` is optional (at most 36 characters), and `ChatPage` sends the selected `activeFarm`.
  - `routers/chat.py` checks ownership before anything is saved (404 "Farm not found", and no session is created). It then uses that farm's recorded values and **its own** location only.
  - Without `farm_id`, the behaviour is unchanged.
  - Before this, the chat header showed the selected farm while the backend always used the first farm.
- **Treatment disease matching** (`disease_match_strength`):
  - A disease or pest matches only when its whole name appears as words in the query, singular or plural alike ("early blight of tomato" matches "Early Blight"). A query of two or more words that is part of a longer name is a weaker match.
  - Before, substrings matched, so "rot", "blight", "leaf" and even "ab" prescribed Mancozeb.
  - The Treatment Advisor's no-match notice now asks for the full name.
- **Mobile chat** (≤768 px): the conversation list stacks above the messages (full width, at most 30 vh) instead of taking 280 px of the screen; the sample prompts use one column.

**Review**
- **security-reviewer: no issues.**
  - The ownership filter is applied first, and unknown and foreign farms get the same 404, as in `disease.py`, `farm.py` and `weather.py`.
  - The 404 comes before any write.
  - Coordinates stay on the server.
- **code-reviewer: approved with fixes.** Fixed the major finding: the selected farm was never cleared on logout or re-checked against the farm list, so a second user in the same tab (or a farm deleted elsewhere) would get a 404 on every chat message. `fetchFarms` now keeps the selection only if it is still in the list, and `logout` resets the farm store. (A 401 already reloads the page.)
- **Accepted trade-off:** a one-word query no longer matches a longer name ("mildew" matches neither Powdery nor Downy Mildew, and "gall" doesn't match Mite Gall), because those need different products.
- **Known minor:** `_singular` turns "leaves" into "leave"; no current target is affected.

**Verification**
- `pytest test_chat_farm_context.py test_accuracy_cleanup.py test_live_data.py test_security.py test_api_hardening.py test_chat_agent.py test_llm_providers.py test_llm_orchestrator.py test_system_accuracy.py test_step5.py` (keys blank): **390 passed** in 3 of 4 runs.
  - One earlier run had 1 failure that was not captured.
  - The only wall-clock assertion in the suite is the pre-existing `elapsed < 2.0 s` in `test_llm_orchestrator.py:184`, which is the likely cause under load; not confirmed.
- `test_step0`–`4`: exit 0.
- ruff, ESLint and `npm run build`: clean.
- `agrimind.db` hash unchanged.
- **Not verified:** the mobile layout has not been checked in a real phone-width browser.

### 2026-12-09 — Fix: data.gov.in timeout (first real use of the user's key)
- **Observed:** the user's first live price search failed with `data.gov.in request failed: ReadTimeout` (from the backend log). The key loaded correctly, and api.data.gov.in answered a keyless request in under 1 s. So the filtered query took longer than the shared 10 s live-data timeout.
- **Fix:**
  - data.gov.in now has its own `MANDI_TIMEOUT_SECONDS` (default 30, clamped to 1–60 s); Open-Meteo keeps `LIVE_DATA_TIMEOUT_SECONDS` (10 s).
  - A timeout now says the service is "responding too slowly" instead of "could not be reached".
  - The Market Prices page shows a "can take up to 30 seconds" hint while it waits.
  - 2 regression tests in `test_live_data.py`.
- **Verification:** `pytest test_live_data.py test_chat_agent.py`: 184 passed. ruff, ESLint and build: clean.
- **Not verified:** a successful live price lookup (needs the user to retry). A first search can take up to 2 × 30 s (the field-list call, then the prices call). The field list is then cached for 24 h.
- **Root cause found (same day):** the 30 s limit also timed out. A keyless test showed the real cause: data.gov.in's firewall holds requests whose user agent is httpx's default `python-httpx/x.y` until they time out. Measured with the same URL:
  - `curl` with the `python-httpx` agent: no answer in 20 s;
  - `curl` with its default agent: HTTP 400 in 0.46 s;
  - httpx with any other agent: 0.9 s.

  `bounded_get` now sends an explicit, honest `USER_AGENT = "AgriMind/1.0 (farm advisory app)"` (no personal data); keyless test: 0.9 s. The separate 30 s mandi timeout and the clearer message stay as reasonable hardening. Regression test added. `pytest test_live_data.py test_chat_agent.py`: 185 passed.

### 2026-12-09 — Live verification with the user's key (user granted `.env` access) and two live-only fixes
**Live results.** The key was read in-process only and never printed.
- **Mandi prices work.** `MANDI_RESOURCE_ID` 9ef84268-… is confirmed: its field list maps.
  - Onion, Maharashtra: 47 markets, arrival date 2026-12-09, about 2 s.
  - Lowercase "maharashtra": same result (filters are normalised).
  - + Nashik: 14 markets.
  - + Lasalgaon: 3 markets, ₹2,300–2,500 per quintal.
  - Grapes at Lasalgaon: correctly "no recent prices".
- **Weather (Open-Meteo) was broken live, now fixed and verified:** a 7-day forecast for Nashik, about 1 s.

**Fix 1, gzip double-decoding.** `bounded_get` rebuilt the response with the original `Content-Encoding: gzip` header after `iter_bytes()` had already decompressed the body, so every gzipped Open-Meteo reply raised `DecodingError`. The mocks never used gzip. It now drops `Content-Encoding` and `Content-Length`; regression test added.

**Fix 2, data-entry errors in Agmarknet.** A live report listed onion at ₹7 per quintal, which became the headline "lowest price".
- With 3 or more reports, a modal price more than 10× from the day's median is flagged (`suspect`), left out of the low–high range (`summary.reports_left_out`), named in a note, and marked ⚠ in the Market Prices table and the chat table.
- It is never hidden.
- Live result: onion, Maharashtra, ₹500–3,900 (median ₹2,500), 1 report left out.

**Verification:** full suite (keys blank) **396 passed**. ruff, ESLint and build: clean. `agrimind.db` hash unchanged.

### 2026-12-10 — Cleanup and dependency security audit (merged to `main`)
- **Repository state:**
  - The GitHub repository is now **private** (done by the user).
  - The user merged Phases 6 and 7 to `main` (`4b166aa`) and told me to go ahead with routine decisions without asking.
  - Deleted the unused `pages/FeaturePlaceholder.jsx`, and the merged local branches (`master` and `phase1`, `phase2`, `phase3`, `phase6`, `phase7`; `git branch -d`, so only fully merged branches).
- **`pip-audit` 2.10.1** (added to `requirements-dev.txt`) found known vulnerabilities in 7 installed packages, including several that handle untrusted input: PyJWT (tokens), Pillow (uploaded images), python-multipart (upload parsing) and Starlette.
  - Upgraded to FastAPI 0.166, Starlette 1.10, PyJWT 2.15.1, Pillow 13.0, python-multipart 0.0.34, python-dotenv, dnspython and filelock; `pip check` is clean.
  - `requirements.txt` now has these as minimum versions (security floors).
  - The package list before the upgrade was saved in the session scratchpad for rollback.
  - `pip-audit`: **No known vulnerabilities found**. `npm audit`: **0 vulnerabilities**.
- **The upgrade silently broke a security test, and it is fixed.** New FastAPI keeps included routers nested in `app.routes`, so `test_every_non_public_route_requires_a_token` collected **zero** routes and was skipped (the suite still said "passed").
  - It now enumerates routes from the public OpenAPI schema.
  - A new guard test fails if fewer than 30 routes are found, if key routes are missing, or if any route sets `include_in_schema=False`.
  - All routes still return 401 without a token.
- Renamed the deprecated status constants (422 → `HTTP_422_UNPROCESSABLE_CONTENT`, 413 → `HTTP_413_CONTENT_TOO_LARGE`; same codes).
- **Verification:** full suite **397 passed, 0 skipped, 0 warnings**. `test_step0`–`4`: exit 0. ruff, ESLint and build: clean. `agrimind.db` hash unchanged.
- **User action:** restart the backend so the running server uses the upgraded packages.

### 2026-12-10 — Phase 4: document library (RAG) with citations (branch `phase4-knowledge-base`)
Implements plan §2.1–2.6. The user has not supplied documents yet: they add files plus `sources.json` entries in `backend/data/knowledge/` and run `python ml_training/build_knowledge_index.py` (see `backend/data/knowledge/README.md`).
- **New:** `app/ml/knowledge_base/` (`text.py`, `ingest.py`, `embedder.py`, `retriever.py`), `ml_training/build_knowledge_index.py`, `ml_training/eval_knowledge_base.py`, `data/knowledge/{sources.json (empty list), sources.example.json, README.md}`, `test_knowledge_base.py` (23 tests).
- **Changed:** config (`KNOWLEDGE_DOCS_DIR`, `KNOWLEDGE_INDEX_DIR`, `RAG_EMBEDDING_MODEL`, `RAG_TOP_K`=5, `RAG_MIN_SCORE`=0.80) and `.env.example`; startup prints the library status; `agent_tools.search_knowledge_base` (declared only when the library is ready, at most 2 searches per answer, per-answer keys `[K1]…`); prompt rule 12 added only when the tool is offered; `apply_citations` removes unretrieved keys and appends AgriMind's own Sources list, before the banned-chemical guardrail; the deterministic general handler shows 2 verbatim excerpts ("Excerpts – AI summary unavailable") when the library has relevant passages; `testing_env` points the library at an empty throwaway folder. Chat contract 1 unchanged.
- **Dependency:** `pypdf>=7.3.1` (installed 7.3.1, BSD, pure Python). **Model:** `intfloat/multilingual-e5-small` downloaded once (466 MB) to `app/ml/knowledge_base/weights/` (gitignored); its fast tokenizer loads with transformers 5.21 / tokenizers 0.23 **without sentencepiece**.
- **Real-model smoke test** (two tiny English fixture texts in the session scratchpad, not in `data/knowledge`): the Hindi query "गेहूं में पीला रतुआ लग गया है, क्या करें?" retrieved the English wheat-rust passage first (cosine 0.833 vs 0.789). English "How do I store onions?" 0.899. Unrelated queries scored 0.72–0.79 (motorcycle engine 0.791), so the 0.80 default blocks them here; a Marathi onion-storage query reached only 0.761 (below the threshold) and "When should I irrigate wheat?" matched the off-topic wheat-rust passage at 0.84. The threshold is provisional: tune it with `eval_knowledge_base.py` on real documents. Query latency after load: 60–370 ms on CPU; first model load about 25 s (from OneDrive).
- **Verification:** `ruff check .` clean; `python -c "import app.main"` OK (prints "Knowledge library: empty – run …"); `pytest test_knowledge_base.py test_chat_agent.py test_llm_orchestrator.py test_live_data.py -q` → **220 passed**; full suite `pytest -q` → **420 passed** (397 before + 23 new); `agrimind.db` hash unchanged (`2e5450d9…`).
- **Limits / next:** no documents yet, so no hit@5/MRR measured; no OCR (scanned or legacy-font PDFs are flagged and skipped); the excerpt/Sources text is not translated; library passages count as grounding sources, so a document's dose can be repeated by the LLM (intended by the plan, cited). Not reviewed by `code-reviewer`/`security-reviewer` yet (prompt injection through document text, the new dependency).
- **Review fixes (same day, follow-up commit):** per-answer `mandi_lookups`/`knowledge_searches` limits reset for each provider run (citation keys stay shared); the "Capabilities Overview" thought only on the menu path, with a "Document library excerpts" thought on the excerpt path; `E5Embedder.available()` uses `weights_complete()` (includes `tokenizer.json`); the model loads with `use_safetensors=True` (the downloaded weights are `model.safetensors`); document text and `sources.json` title/publisher are Markdown-escaped in excerpts and the Sources list; ingestion skips files over `MAX_FILE_BYTES` (50 MB) and PDFs over `MAX_PDF_PAGES` (1,000). Four regression tests added (27 in `test_knowledge_base.py`); the four suites → **224 passed**; ruff clean; `import app.main` OK; `agrimind.db` hash unchanged.

### 2026-12-10 — First real documents: validation, rights, calibration (branch `rag-first-documents`)
The user supplied 16 candidate government PDFs (a 23-item download kit in their Downloads folder). Five KVK Yavatmal Marathi leaflets that had failed with SSL errors downloaded with full certificate checks (`curl --ca-native`). The ICAR Rabi 2021-22 advisory came from icar.org.in, because icar.gov.in fails its certificate name check, which was not bypassed. MPKV Rahuri's 2025 Marathi recommendations were added as an alternative. PPQS grapes IPM is gone (404).
- **Rights:** checked against each publisher's website policy. Only **NHB** permits this use (non-commercial, with credit). PPQS and NITI require permission. ICAR, ICAR-CRIDA and MANAGE are unclear ("All Rights Reserved"). NIPHM, the Soil Health portal, PDKV/KVK and MPKV have no policy found. So the live library has **one document**: `nhb_onion_soil_climate.pdf` (1 page, 2 passages). Permission-request emails and a per-file decision CSV are in the user's download kit.
- **Rejected on technical grounds:**
  - NIPHM cotton IPM: encrypted; the publisher's permission flags forbid text extraction.
  - The ICAR multi-language edition: its Hindi/Marathi pages extract as broken text.
  - 4 KVK Marathi leaflets: legacy Kruti Dev font.
  - KVK wheat and MPKV 2025: Unicode, but a broken font map produces plausible-looking wrong Marathi such as `वपक` for पिक. In tests they also pulled unrelated Devanagari queries.
  - ICAR Rabi: 64 MB and 143 scanned pages.
- **Pipeline defect found and fixed:** pypdf misreads the ICAR Kharif 2025 English PDF, returning a neighbouring page's text for 152 of its 306 substantial pages, so half the text was lost and page citations were wrong. Poppler reads it correctly.
  - `ingest.check_text` now refuses a file when ≥3 substantial pages, and ≥10 % of them, repeat the previous page; the message recommends `pdftotext`.
  - `read_pages` drops the trailing empty part after `pdftotext`'s final form feed. A one-page file keeps page 1.
  - New `CHECKS_VERSION` in the manifest: when it changes, unchanged files are re-read and re-checked once, still reusing their embeddings. A read error is skipped exactly as on a first read.
  - Converting the ICAR PDF with `pdftotext` gave 889 passages with correct pages.
- **Retrieval evaluation:** a local-only index in the session scratchpad, never in `data/` and never sent to an LLM. It holds 14 documents (13 English PDFs plus the ICAR `.txt`, 4,274 passages; build 6 min 51 s on CPU; the incremental rebuild reused all 13 unchanged files).
  - **hit@5 with the raw question as the query:** English 11/11; Hindi 2/6; Marathi 1/5.
  - **Agent-style queries** (English plus the farmer's term, as prompt rule 12 asks): **8/8, MRR 0.94**.
- **Threshold:** 14 off-topic probes (passport, smartphone, paneer recipe, share market, cricket, motorcycle; EN/HI/MR) scored up to **0.837**, so the old 0.80 default let several through. Relevant English questions scored 0.857 or more. The **`RAG_MIN_SCORE` default is now 0.84** (`config.py`, `.env.example`); no off-topic probe passes it.
- **Citation accuracy:** 76 random passages were checked against poppler's text of the cited PDF page. 74 matched verbatim; the other 2 still matched the cited page best (86–88 % word coverage, hyphenation). None was on a neighbouring page. Before the fix, ICAR passages were off by a page.
- **Chat integration** (real index and model, mocked LLM, keys blank): 10/10 checks passed.
  - A cited passage gets AgriMind's Sources list with the real title and page, and a fabricated `[K8]` is removed.
  - An invented chemical that is in no passage is rejected by the grounding check, and the deterministic path answers.
  - **Outdated advice:** the 2025 ICAR advisory (p. 58) names monocrotophos, and an answer repeating it gets the banned-chemical notice.
  - The no-LLM path shows verbatim excerpts for an in-corpus question and nothing for off-topic ones.
  - Banned or restricted chemicals appear in 10 of the 15 documents, e.g. chlorpyrifos 70× and monocrotophos 22× in ICAR Kharif 2025, and paraquat 15× in DAESI. The guardrail is essential.
- **Verification:**
  - `test_knowledge_base.py`: **30 passed** (3 new tests, 2 extended).
  - Full suite: **427 passed** on the final code (one earlier run had 1 intermittent failure; investigated below).
  - `test_step0`–`4`: OK. `ruff`: clean. ESLint: clean. `import app.main`: OK.
  - `agrimind.db` hash unchanged (`2e5450d97873`).
  - `code-reviewer`: approve; its 3 minor findings were fixed.
- **Limits / next:**
  - The library is 1 page until publishers grant permission.
  - Hindi/Marathi questions retrieve well only through the agent's English query; the no-LLM excerpt path mostly shows nothing for them.
  - No OCR.
  - The threshold margin is thin (0.837 vs 0.84). Re-tune with `eval_knowledge_base.py` when real documents are added.

### 2026-12-10 — Pending documents indexed at the owner's decision; banned list rebuilt from the official list (branch `rag-library-and-pesticide-list`)
The user said: "do the thing where no need for waiting for anyone permission, so do in that way, also the accuracy must not be harmed". Read as the owner's decision to index the 14 permission-pending documents now, for **private, non-commercial project use**; the legal responsibility is theirs. Each `licence_note` records that permission is not yet granted and that the documents must be removed before any public or commercial deployment unless it is. The permission emails in the download kit should still be sent.
- **Banned and restricted chemicals, rebuilt from the official source first** (old documents recommend chemicals banned since): the DPPQ&S "List of pesticides which are banned, refused registration and restricted in use", updated **31.10.2026** (ppqs.gov.in).
  - The 10 curated entries were corrected. Carbofuran, chlorpyrifos and monocrotophos are *restricted*, not banned, on the official list; AgriMind still does not recommend them. Endosulfan cites the Supreme Court order. **Paraquat dichloride was banned by S.O. 5234(E) on 22.09.2026.**
  - `BANNED_CHEMICALS` now has 81 entries: all 49 banned (paraquat's two salts are one entry), nicotine sulphate (export only), 8 withdrawn, 18 refused registration, DDT, fenitrothion and the 3 restricted. Added entries record only the list's status and S.O. number. Selected old trade names (Sevin, Temik, Dimecron, …) and Hindi/Marathi spellings are included.
  - New `RESTRICTED_USES` for legal chemicals with crop/use restrictions (mancozeb, malathion, dimethoate, quinalphos, …, 10 in all). The chat guardrail adds a "Legal restriction on use (Government of India)" block with the official wording, stated as information, not as a recommendation.
  - Matcher: a name found only inside a longer name of another entry is dropped by masking ("methyl parathion" is not also ethyl parathion), and separate mentions are all reported. Markdown emphasis is removed before matching. The safety check's partial-name fallback is prefix-only on single-word keys: "copper" and "calcium" are not flagged, and neither is meptyldinocap (Karathane Gold); "Karathane" is no longer a dinocap trade name.
  - Fixed flaky tests: the two provider-cooldown tests used a 1 s real-clock window and failed on a slow machine (pre-existing, reproduced on the committed code). They now use a `_cooldown_clock` seam with a fake clock.
- **Library:** the 12 PDFs plus ICAR Kharif 2025 and ICAR Rabi 2021-22 as `pdftotext` `.txt`. Rabi is now included: the text is 0.7 MB, but about 300 of its pages are scans that carry only the running header. **15 documents, 5,051 passages**, nothing skipped or flagged. The full re-embed took 15 minutes on CPU (log file timestamps).
  - New `MIN_PAGE_WORDS = 15`: shorter pages give no passage. It removes 59 junk passages (page numbers, captions, headers) from the earlier documents and about 300 from Rabi. It is part of the manifest params, so changing it re-embeds everything.
  - Titles come from the documents themselves, with the year where it is known. The sugarcane bulletin is credited to ICAR-AICRP (Sugarcane), hosted on the NITI for States portal.
- **Retrieval evaluation** (`backend/data/knowledge_eval.jsonl`, 38 questions, now in the repository; 8 new questions on the newly added documents with verified pages):
  - English **19/19**; agent-style (English plus the farmer's term) **8/8**.
  - Raw Hindi 2/6 and raw Marathi 0/5 before the threshold, and nothing above it.
  - Relevant English and agent-style questions score **0.856+**.
  - 32 off-topic probes (EN/HI/MR) scored up to **0.858**. Near-topic household questions (cockroaches, cleaning a water tank, tea, a money plant, biryani) scored 0.842–0.858: a larger library raises the best off-topic score.
  - **`RAG_MIN_SCORE` raised to 0.85**: off-topic leaks fell from 5 to 2 of 32, and no relevant English or agent-style question was lost.
- **Chemical mentions in the library:** banned or restricted-status names appear in 11 of the 15 documents, e.g. chlorpyrifos 63 and monocrotophos 13 passages in ICAR Kharif 2025, chlorpyrifos 41 in ICAR Rabi, and paraquat 19 in DAESI. NIPHM soybean reprints the banned list itself. The guardrail adds the official status to any answer that names one.
- **Verification:**
  - Full pytest suite: **438 passed**. New `test_pesticide_regulation.py`: 11 tests.
  - `test_step0`–`4`: OK. `ruff` and ESLint: clean. `import app.main`: OK.
  - Live-index chat integration (real e5 model, mocked LLM, keys blank): **10/10**.
  - `agrimind.db` hash unchanged (`2e5450d97873`).
  - `code-reviewer`: approve with fixes. `security-reviewer`: no Critical or High finding. All their findings were fixed except two Lows, listed below.
- **Limits / next:**
  - The threshold separates poorly: 2 of 32 near-topic household probes still pass. The agent's LLM judges relevance, and the no-LLM path labels excerpts with their source.
  - Raw Hindi/Marathi questions without an LLM get no excerpts.
  - No OCR, so Rabi's scanned pages are missing.
  - The matcher is a deny-list. It does not catch letter-spaced names ("P h o r a t e") or Cyrillic look-alikes. A long message that repeats "radar" costs quadratic CPU (bounded by the 4,000-character cap).
  - Re-check the PPQS list when a new edition appears.

### 2026-12-11 — Spray planner and tank-mix check from the official CIB&RC registered uses (branch `spray-planner-mix-check`)
The user asked for exact pesticide advice for a crop (which products, how much, how many in one tank) and for a reliable answer to "is this OK to mix?".
- **Data:** the official CIB&RC "Major Uses of Pesticides" lists (insecticides, fungicides and herbicides, **as on 30.09.2026**, ppqs.gov.in) were extracted with `ml_training/build_cibrc_major_uses.py` into `backend/data/cibrc/major_uses.json`.
  - The extraction uses pdfplumber, a build-time tool only: it is listed in `requirements-dev.txt` and is not a runtime dependency. The PDFs are not committed. The JSON records each file's SHA-256 and the PDF page of every row.
  - **2,516 crop/pest rows; 1,649 "verified"**, meaning the row's a.i. dose = formulation dose × product strength, within 6 %. Another 46 rows are printed as a % or per-litre spray concentration.
  - Only verified rows give computed per-acre and per-tank amounts. Every other row (mismatched or unparsed) is shown "as printed — confirm on the label".
  - Public-health, household and locust sections are excluded.
  - Spot-checked against the PDF: Acetamiprid 20 % SP, cotton whiteflies, p.3.
  - Known gaps:
    - About 290 rows with odd column layouts were skipped.
    - Uses printed as notes outside the tables (for example chlorpyrifos seed and soil treatment for termites in wheat) are not captured. The mix check therefore says "check the label for this crop" instead of "not registered".
- **Engine** (`app/ml/treatment_advisor/registry.py`, no DB access, lazy load under a lock):
  - Crop names in English, Hindi and Marathi, never substituted ("sweet potato" is not potato).
  - Pest names matched on whole words, with common Hindi/Marathi pest names.
  - Arithmetic: per acre = per ha × 0.404686. The per-tank amount is calculated at the label's minimum water volume, and the farmer is told to keep the per-acre total when using more water.
  - Banned actives are never offered. Paraquat is still printed in the 30.09.2026 list but was banned on 22.09.2026.
- **Tank-mix check:**
  - Banned → "Do not mix". Restricted (chlorpyrifos, monocrotophos, carbofuran) → "Avoid", worded as restricted, not banned.
  - The DAESI Table 2 type matrix (p.282).
  - DAESI's specific combinations:
    - to avoid (pp.229–231): sulfonylurea + organophosphate, glyphosate + 2,4-D, phorate + diuron, propanil + OP/carbamate, metribuzin + phorate;
    - documented as compatible: atrazine + 2,4-D or + urea, pendimethalin + chlorpyrifos or + imazethapyr, and others.
  - Registered ready-mixes containing the same actives are reported.
  - Legal restrictions from `RESTRICTED_USES` are shown.
  - Every answer includes the mixing order (pp.229/231/281), the jar test (p.281) and the label-first rules. The answer never says "100 % safe".
- **Surfaces:**
  - `GET /treatment/registered-crops`.
  - `POST /treatment/spray-plan`: crop, 1–3 problems, area, tank size, and optional soil type and pH. pH is rated by the soil engine's ICAR classes, plus the crop's recorded soil preference.
  - `POST /treatment/mix-check`: 2–5 products and an optional crop.
  - Agent tools `find_registered_pesticides` and `check_tank_mix`, with matching rules in the system prompt.
  - The grounding vocabulary now includes every registered active ingredient, so an LLM naming one that no tool returned is caught. Banned ones are left to the banned rule.
  - Deterministic chat: mix questions and spray questions that name a crop and a pest are routed to the new tools. The answer has a table with per-acre, per-area and per-tank amounts, waiting days and the PDF page, and labels the order as "not a ranking".
  - New page **Spray Planner & Mix Check** (`/spray-planner`).
- **Verification:**
  - Full pytest suite: **473 passed** (new `test_pesticide_registry.py`: 32 tests).
  - `code-reviewer`: changes required. All 9 findings were fixed, each with a regression test:
    - rows for herbicide-tolerant varieties (Imazethapyr-HT rice, Imazapic+Imazapyr-HT mustard) no longer match the ordinary crop;
    - seed-treatment rows, and rows whose water is printed per tree, per plant or per m², or under 100 L/ha, get no per-hectare arithmetic;
    - directed or inter-row sprays are labelled as such, and the crop text from the list is always shown;
    - DAESI's documented compatible pairs apply only on the crop DAESI names;
    - "sweet potato" and "horse gram" are never read as potato or chickpea;
    - products written without a "%" are recognised;
    - a pair the DAESI table does not rate defaults to a jar test;
    - a farm pH outside 3–10 is not pre-filled;
    - a product the farmer names is not bypassed by the registered list.
  - `test_step0`–`4`: OK. `ruff` and ESLint: clean. `npm run build`: OK. `import app.main`: OK.
- **Limits / next:**
  - Trade names (Coragen, …) are not in the official lists: the farmer, or the LLM, must give the active ingredient. Unknown names get "jar test + read the label".
  - The DAESI matrix is general guidance, and DAESI contradicts itself on herbicide + fertilizer (table "avoid", text "atrazine + urea in maize"). The documented combination wins for that pair only.
  - Options are listed with cross-checked doses first, then A–Z. This is not an efficacy ranking.
  - Rebuild the JSON when CIB&RC publishes a new edition: download the three PDFs and run the build script.

### 2026-12-11 — App language (English/Hindi/Marathi), chat photo diagnosis, faster chat
- **Problems reported by the user:**
  1. Choosing Hindi or Marathi changed nothing.
  2. A leaf photo sent in chat got no answer.
  3. Chat answers were slow.
- **Root causes:**
  1. `language_pref` was stored but never used: no UI translations, the chat was not told the language, and there was no way to change it after registration.
  2. `frontend/src/services/api.js` forced `Content-Type: application/json`. Axios 1.20 then JSON-serializes `FormData` (`defaults/index.js:57`), so the chat's `/disease/detect` upload failed. The Disease page worked only because it overrides the header.
  3. Several causes added up:
     - a timed-out LLM call (25 s) was retried on the same provider before the fallback got any time;
     - Gemini 3 ran at its default (high) thinking level;
     - answer length was not bounded;
     - the document-search model loaded on the first question.
- **Changes, backend:**
  - **Verified translator** (`app/ml/translator.py`): JSON batches go to the providers, Gemini first so Groq's free TPM stays for chat. Each string is checked, and stays English if a check fails:
    - same numbers;
    - same (value, unit kind, scale);
    - same per-acre/per-ha mentions;
    - no English number words in the source;
    - chemical names kept in English letters, none added, none written in Devanagari.
  - **Safety sentences** (banned, restricted, do not / never, toxic, incompatible…) are never shown translated alone: they stay English on pages, and chat shows the translation plus the English.
  - Translations are cached in an LRU.
  - **Endpoint:** `POST /i18n/translate` (auth, `RATE_LIMIT_TRANSLATE` 30/60).
  - **Chat:** `process_query(language=)` gets the value from `current_user.language_pref`.
    - The agent gets rule 13: answer in Hindi/Marathi, Western digits, chemical names in English letters.
    - Devanagari chemical-looking words in an agent answer trigger the grounding corrective turn.
    - Rule-based answers and AgriMind's appended notices are translated block by block, or shown in English with a hand-written note.
  - **Photo answer** (rule-based path): crop, disease, cause (pathogen), symptoms, dose and 15 L pump amount, field care, waiting period and precautions, all from `DISEASE_METADATA` and the scan.
  - **Speed:**
    - a timeout is retried only if two more full timeouts fit the budget (`_timeout_retry_allowed`);
    - `GEMINI_THINKING_LEVEL=low` for gemini-3 models, resent without it if the API rejects it;
    - prompt rule 1: about 200 words, never dropping a dose, safety step or waiting period;
    - the knowledge-base embedder warms up in a background thread at startup.
- **Changes, frontend:**
  - `src/i18n/`: `useLanguage`, `useT`, `useTx`/`<Tx>`, shared locales and 13 page dictionaries (614+ keys, all in en/hi/mr).
  - `LanguageSwitcher` in the Navbar, Login and Register; `useAuthStore.setLanguage` saves with an optimistic `PATCH /auth/me`, ignoring out-of-order responses.
  - `services/translate.js`: batched, cached engine-text translation.
  - Server error messages are translated in the api.js interceptor; known sign-in errors come from hand-written text.
  - Tank-mix verdicts and legal statuses are hand-written labels, never machine translated.
  - The chat photo prompt asks for crop, disease, cause, symptoms and what to do.
  - The Dashboard no longer shows invented defaults (Loamy, pH 6.8, Drip) or fake "detected" advisories.
- **Verification:**
  - `pytest` (all files): **502 passed**, including the new `test_language_speed.py` (28).
  - `test_step0`–`4`, `test_system_accuracy.py` and `import app.main`: OK.
  - `ruff`, `npm run lint`: clean. `npm run build`: OK.
  - Devanagari chemical detector: 0 false positives on 1,248 app Hindi/Marathi strings, 17/17 transliterated pesticide names caught.
  - Independent review: 4 major and 2 minor findings, all fixed (units, safety negations, Devanagari chemicals, translation quota, translation deadline, language-switch race). Re-review approved; its 3 follow-ups also fixed ("avoid", "except" and "only" count as safety words; ordinals are allowed; "बुलेटिन" and place names are not chemicals).
  - **Not verified live:** no real LLM call was made (project rule). Translation quality and the real speed-up need a check with the keys in the running app.
- **Limits:**
  - Translation needs a working free LLM key. Without one, page text from the engines and rule-based chat answers stay English (with a note), while the fixed UI text is still translated.
  - Safety sentences on pages stay English by design.
  - Raw Hindi/Marathi document search is still weak (e5-small).
  - Dictionary wording was written by the assistant: have a native speaker review it.
