---
paths:
  - "backend/app/ml/**"
  - "backend/ml_training/**"
  - "backend/trained_models/**"
  - "backend/data/**"
---

# AI / ML components

Each package's `__init__.py` defines its public API, and the singletons are created when the module is imported.

## Real ML models
- **Disease detection** (`disease_detection/model.py`, singleton `detector`):
  - A Hugging Face ViT `kimcomehome/plantvillage-vit-leaf-disease` (38 PlantVillage classes), run on CUDA if available, otherwise CPU.
  - Weights load first from `weights/plantvillage_vit/`. If that fails, it downloads from the Hugging Face Hub. If both fail, `model=None` and `has_trained_weights=False`.
  - Predicted labels come from `model.config.id2label`; `classes.py` (`DISEASE_CLASSES`, `DISEASE_METADATA`) supplies the treatment metadata. Keep the two in sync.
  - `check_foliar_presence` **fails closed**: if the analysis errors, it returns `(False, 0.0)`.
  - **Out-of-distribution (OOD) guardrail:** `is_valid_leaf = confidence >= 0.35 and normalized_entropy <= 0.65 and foliar_ratio >= 0.10`. `check_foliar_presence` computes the foliar ratio by counting leaf-coloured pixels in HSV. When an image is rejected, it must not return a diagnosis or a treatment.
- **Crop recommendation** (`crop_recommendation/model.py`, singleton `crop_recommender`):
  - A soft-voting ensemble of RandomForest and XGBoost, unpickled from `trained_models/crop_recommendation/crop_model.pkl` (keys `model`, `label_encoder`, `class_names`, `accuracy`).
  - It is trained by `ml_training/train_crop_model.py` on `data/crop_recommendation.csv`, which `data/build_crop_dataset.py` generates (2,200 rows, 22 crops).
  - `metadata.py` (`CROP_CATALOG`, `calculate_profitability`) holds **static** prices, costs and yields.

## Rule-based engines (not ML)
- `treatment_advisor`: `TreatmentAdvisor.check_chemical_safety` and `recommend_treatment`, over the `APPROVED_PESTICIDES`, `ORGANIC_REMEDIES`, `BANNED_CHEMICALS` and `RESTRICTED_USES` dicts. Look up dict entries with `.get()`, because past KeyErrors came from inconsistent keys.
  - `BANNED_CHEMICALS` (81 entries) follows the official DPPQ&S "List of pesticides which are banned, refused registration and restricted in use" **updated 31.10.2026** (ppqs.gov.in): every banned, export-only, withdrawn and refused-registration chemical, DDT and fenitrothion, plus carbofuran, chlorpyrifos and monocrotophos (on the official *restricted* list; their status says "Restricted in India: …", and AgriMind still does not recommend them). Entries added from the list (`_listed`) record only its status and S.O. number: no hazard class or alternatives are invented. Paraquat dichloride was banned by S.O. 5234(E) of 22.09.2026. Re-check the list when PPQS publishes a new edition.
  - `RESTRICTED_USES`: legal chemicals with an official crop/use restriction (aluminium phosphide, captafol, dazomet, dimethoate, malathion, mancozeb, methyl bromide, oxyfluorfen, quinalphos, trifluralin), with the list's wording. They are never treated as banned.
  - `check_chemical_safety` uses the shared matcher, then a typed-prefix fallback (≥5 letters, single-word keys only): a key inside a longer word is not a match (meptyldinocap is not dinocap).
- `treatment_advisor/registry.py` (registered uses and tank mixing): reads `data/cibrc/major_uses.json`, built offline by `ml_training/build_cibrc_major_uses.py` (pdfplumber, dev-only) from the official CIB&RC "Major Uses of Pesticides" PDFs (as on 30.09.2026; PDFs not committed; each row keeps its PDF page).
  - **Only rows with `check == "verified"`** (a.i. dose = formulation dose × strength, within 6 %), or a printed %/per-litre spray concentration, yield computed per-acre, per-area and per-tank amounts. Per acre = per ha × 0.404686, and per tank is calculated at the label's minimum water. All other rows are shown "as printed — confirm on the label".
  - `spray_plan` never offers a banned active.
  - `check_tank_mix` checks, in turn:
    1. banned status (do not mix) or restricted status (avoid);
    2. `RESTRICTED_USES`;
    3. crop registration (only "check the label": notes outside the tables are not extracted);
    4. registered ready-mixes;
    5. the DAESI Table 2 matrix (p.282);
    6. DAESI's specific bad and documented-good pairs (pp.229–231).

    It always returns the jar test (p.281) and the mixing order, and never "100 % safe".
  - Crop and pest names cover English, Hindi and Marathi and are never substituted. Rebuild the JSON for each new CIB&RC edition.
- `soil_advisory`: `evaluate_soil_health` and `calculate_fertilizer_advisory`, using ICAR benchmarks. Deficits are converted into bags of Urea (45 kg), DAP (50 kg) and MOP (50 kg).
- `growth_guide`: the `CROP_GROWTH_GUIDES` dict covers only **tomato, potato and rice**. `get_growth_schedule` still falls back to tomato internally, so callers must resolve the crop first. `POST /growth-guide/schedule` resolves the crop with `agent_tools.resolve_guide_crop`, the same rule the chat agent uses: key, display name or alias, never a substring. It returns 404 for an unsupported crop and 422 for a non-ISO `sowing_date`, and "today" is `today_in_india()` (UTC+05:30).

## Orchestrator (`orchestrator/`)
- `intent_analyzer.analyze_user_query` is keyword and regex based (a crop is resolved from history only from the farmer's user-role messages, never from assistant answers), using word-boundary matching with an explicit tie-break order. It returns `intent`, `entities` and `intent_confidence`; the confidence is a heuristic, not a probability.
  - Intents: crop_recommendation, disease_diagnosis, soil_fertilizer, pesticide_treatment, growth_guide, market_economics, weather_irrigation (handled by the general handler: the live forecast and advisories when the farm has a location, otherwise an honest note), general_agronomy (the catch-all).
- `thinking_engine.AgriculturalOrchestrator.process_query` works in two paths, keeping response contract 1 (`architecture.md`):
  - **Agent path** (a provider is available): an LLM tool-calling loop over `agent_tools.py`, with eleven validated, read-only tools (twelve when the document library is ready): nine wrap the engines (including `find_registered_pesticides` and `check_tank_mix` over the CIB&RC registry), `get_weather_forecast` (farm location from the tool context, 1–7 days) and `get_mandi_prices` (commodity required, state defaults to the farm's) wrap `app/integrations/`, and `search_knowledge_base` (see Document library below). The prompt says weather and prices come only from these two tools, the price date must be named, and when they are unavailable the model points to IMD or Agmarknet/eNAM instead of guessing.
    - At most `LLM_AGENT_MAX_TOOL_ROUNDS` rounds, and the last round runs with tools off.
    - A time budget of `LLM_AGENT_TIME_BUDGET_SECONDS`, and at most 12 tool calls per answer.
    - History is the last 6 messages, each capped at 800 characters.
    - The app context goes in a block marked with a per-request nonce, and the farm name is never sent.
    - The `FOLLOW_UPS:` line is parsed into `suggested_actions`; without it, a bare last line of at least two `|`-separated questions (each ending in `?`, ASCII or full-width, optionally followed by a danda) is used the same way. A Markdown table row never counts.
    - When the farmer's message states an area (`extract_acreage`), the context block adds "Area stated in this message: N acres (overrides the farm profile)", and the prompt tells the model to call the tools again when a quantity or the crop changes.
    - **Grounding check** (`orchestrator/grounding.py`, run on every agent answer before it is accepted):
      - Quantities: each number attached to kg, g, quintal, tonne, ml, litre, bags, ₹/Rs/rupees (lakh, crore, thousand applied) or %, including Devanagari digits and common Hindi/Marathi unit words, must match a number in this run's tool results, the farmer's message or the app context block. Allowed: ha↔acre, fraction→%, a unit change implied by the answer's unit (kg↔g/quintal/tonne, L↔ml), tool bag count × 45/50 kg, and rounding (floor/ceil, 1–2 decimals, 2–3 significant figures, 0.5 %). Never two conversions chained, and no model arithmetic (sums, per-acre splits). Always allowed: 45/50 kg (bag sizes), 15 L (knapsack), 1 kg/1 L.
      - Not checked, to avoid false positives: numbers without those units (dates, days after sowing, step counts, °C, cm, acres/ha areas) and % next to humidity, moisture, germination, flowering or cover words.
      - Chemicals: active ingredients and remedy names from `APPROVED_PESTICIDES`/`ORGANIC_REMEDIES`, plus the curated `COMMON_PESTICIDE_TERMS` (classes such as triazole and strobilurin, common actives), must appear in this run's tool results. A banned chemical also counts as grounded if the farmer's message names it. Nutrient words (sulphur, copper, zinc) are excluded.
      - On failure: one corrective user turn to the same provider ("AgriMind check: these … are not from any tool result … call the right tool or remove them"), if a round and budget remain. A second failure, or no round left, discards the answer and the **deterministic path** answers; the next provider is not tried. Each outcome is a "Grounding check" thought.
      - It is a heuristic: a coincidental match with any tool number lets an invented figure through (measured: 9–32 % of random integers match a real tool result), and chemicals outside the vocabulary are not detected.
    - **Citations** (`apply_citations`, run after the answer is accepted and before the banned-chemical guardrail): `[K#]` keys not returned by this run's `search_knowledge_base` calls are removed (with a "Citation check" thought), a trailing Sources/References section the model wrote is dropped, and AgriMind appends its own **Sources** list (title, publisher, page from `sources.json`) for the keys actually cited.
    - Internal tool names (`check_pesticide_safety`, …) in the answer and follow-ups are replaced with plain words ("AgriMind pesticide safety check"), with a thought when any were replaced.
  - **Deterministic path** (no provider, all providers failed or in cooldown, the budget ran out, or the answer was empty): the `_reason_<intent>` handlers. Each returns `(result_dict, models_used)`, with `advisory_markdown` required.
    - The handlers never substitute another crop and never show generic doses.
    - `_reason_general_agronomy` (general and unhandled intents, and weather without a forecast): when the document library returns passages, it shows the top 2 **verbatim** excerpts with their sources under "Excerpts – AI summary unavailable" instead of the welcome menu (`models_used` = the library label).
    - `_reason_market_economics` shows live mandi prices when configured (otherwise says so) and then the static reference estimate, labelled as such.
    - Rule answers have `confidence=None`, and `models_used` lists only the engines that actually ran.
  - **On both paths:**
    - `_validate_guardrails` uses `treatment_advisor/banned_matcher.py`. That matcher applies NFKC normalisation, casefolding and ph→f, covers aliases, Devanagari names and spaced or hyphenated spellings, and counts the trade names "Radar"/"Doom" only in a pesticide context.
    - Agent answers always get the deterministic notice for each banned chemical they name.
    - Chemicals in `RESTRICTED_USES` named in the question or answer get a "Legal restriction on use (Government of India)" block (`find_restricted_uses`, `_restriction_notice`) after the banned notice: the official restriction, stated as information and not as a recommendation to use the product.
    - A name found only inside a longer name of another entry is dropped ("methyl parathion" is not also ethyl parathion; "Methoxy Ethyl Mercury Chloride" is MEMC only), by masking the longer name in any spacing and searching again; names mentioned separately are all reported. Markdown emphasis (`* _ ~` and backticks) is removed before matching.
    - Follow-up suggestions that name a banned chemical are dropped.
  - Every step appends `{stage, icon, detail, duration_ms}` to `thoughts`.
- **Grounding rule:** chemical names, doses, quantities, bag counts, prices and confidences may come only from tool or engine results, never from the LLM's own knowledge. Don't loosen the system prompt.
- `agent_tools.find_banned_in_knowledge()` must return `[]`: no knowledge text in the app may recommend a banned chemical.
- To add an intent, update the intent analyzer's keywords, the dispatch in `process_query` and the handler. To add a tool, add it to `agent_tools.py` (declaration, validation, `TOOL_LABELS`, `TOOL_INTENTS`). `search_knowledge_base` deliberately has no `TOOL_INTENTS` entry (a library search can serve any topic).

## Document library / RAG (`knowledge_base/`, Phase 4)
- **Files:** `text.py` (NFC normalisation, BM25 tokenizer, chunking, Devanagari ratio), `ingest.py` (`build_index`), `embedder.py` (`E5Embedder`), `retriever.py` (`KnowledgeBase`), `__init__.py` (singleton `knowledge_base`, `LIBRARY_LABEL`, `startup_status_line`). No DB access; nothing loads at import.
- **Build:** `python ml_training/build_knowledge_index.py` reads `data/knowledge/` (PDF via `pypdf`, `.txt` with optional form-feed pages, `.md`); files over 50 MB and PDFs over 1,000 pages are skipped (`MAX_FILE_BYTES`, `MAX_PDF_PAGES`). Only files with a valid `sources.json` entry `{file, title, publisher, language en|hi|mr, url, licence_note}` are indexed; others are skipped with a warning. Files with no extractable text, `hi`/`mr` files whose letters are under 50 % Devanagari (legacy fonts), and files where at least 3 substantial pages (≥30 words), and ≥10 % of them, repeat the previous page word for word (pypdf misreading a malformed PDF: the ICAR Kharif 2025 PDF repeated 152 of 306 pages) are flagged and skipped; the remedy is `pdftotext -enc UTF-8 file.pdf file.txt` (form-feed pages keep the PDF page numbers; a trailing form feed adds no page). `CHECKS_VERSION` in the manifest: when it changes, unchanged files are re-read and re-checked once, still reusing their embeddings if they pass. Chunks: 200 words, 40 overlap, never across pages; a page with fewer than `MIN_PAGE_WORDS` (15) words gives no chunk (running headers, page numbers, captions, header-only scanned pages); these three values are the manifest `params`, so changing one re-embeds everything; with `{source, title, publisher, page, language, url}`. Output in `data/knowledge_index/`: `chunks.jsonl`, `embeddings.npy` (L2-normalised float32), `manifest.json` (model, params, per-file SHA-256, build time); written atomically, manifest last. Incremental: unchanged files (same hash, model and params) reuse their embeddings; metadata edits need no re-embedding.
- **Embeddings:** `intfloat/multilingual-e5-small` (384-d, MIT) via transformers/torch, `query: `/`passage: ` prefixes, mean pooling. Weights in `knowledge_base/weights/multilingual-e5-small/` (gitignored, ~466 MB); only the build script downloads them (fast tokenizer, no sentencepiece needed). The server never downloads: without weights the library reports `weights_missing`.
- **Search:** cosine (cross-lingual) + pure-Python BM25 (tokens split on whitespace/punctuation/symbols incl. the danda; never `\w+`), fused by RRF (k=60). Nothing is returned if the best cosine is below `RAG_MIN_SCORE`, and every returned passage must reach it too. The index loads lazily under a lock, reloads when `manifest.json` changes (no restart after a rebuild), and is refused if the manifest model differs from `RAG_EMBEDDING_MODEL`.
- **Agent tool:** `search_knowledge_base(query, crop?)` is declared (and prompt rule 12 added) only when `knowledge_base.is_available()`. Passages get per-answer keys `[K1]…`; at most 2 searches per answer (token budget). Passage text is a tool result, so doses and chemical names in it pass the grounding check; the prompt still requires `check_pesticide_safety` before naming a chemical for use.
- **Calibration (measured 2026-12-10 on the live library: 15 government documents, 5,051 passages; `data/knowledge_eval.jsonl`, 38 questions; details in `project_status.md` §10):** relevant English and agent-style questions score 0.856+; 32 off-topic probes (EN/HI/MR) scored up to 0.858, with near-topic household questions (cockroaches, cleaning a water tank, tea, a money plant, biryani) at 0.842–0.858. Default `RAG_MIN_SCORE=0.85` (2 of 32 probes still pass; the threshold is a filter, not a relevance guarantee: the agent's LLM judges relevance and declines non-farming questions, and the no-LLM path labels excerpts with their source). hit@5: English 19/19; agent-style queries (English plus the farmer's term, as the prompt asks) 8/8; raw Hindi 2/6 and raw Marathi 0/5 before the threshold, and nothing above it, so the no-LLM excerpt path shows nothing for raw Devanagari questions rather than wrong text (e5-small's cross-lingual weakness). A larger library raises the best off-topic score: re-tune with `ml_training/eval_knowledge_base.py` whenever the library changes. PDFs whose Devanagari font map is broken (Word exports from KVK/MPKV) extract as plausible-looking but wrong Marathi and pull unrelated Devanagari queries towards them: keep them out.

## LLM provider (`llm_provider.py`, singleton `llm_service`)
- Raw httpx REST calls, no SDKs. Tool calling is supported for both API formats.
- **Provider chain:** `LLM_PROVIDER_ORDER` (default `groq,gemini`, both free tier).
  - `GroqProvider`: OpenAI-compatible, `openai/gpt-oss-120b`, `reasoning_effort` low, `include_reasoning=false`, `parallel_tool_calls=false`.
  - `GeminiProvider` (`gemini-3.8-flash`).
  - `OpenAIProvider` is **paid** and is used only if it is listed in the order.
  - The old `LLM_PROVIDER` and `LLM_FALLBACK_ENABLED` settings are ignored; startup prints a notice if they are set.
- **Keys:** `providers_in_order()` drops any provider without a usable key. Placeholder values such as `your_…`, `<…>` or masked x's don't count as keys.
- **Short 429 wait:** if a 429's delay (retry-after, or Gemini RetryInfo) is at most `SHORT_RATE_LIMIT_WAIT_SECONDS` (5 s), it is not a per-day quota, and the budget covers the wait plus 5 s for the request, the call sleeps that long and retries once (not counted as a retry attempt), with no cooldown. Otherwise, or if the retry is also rate limited, the cooldown below applies.
- **Rate-limit cooldown:** after an HTTP 429, the provider is put in a thread-safe cooldown and skipped until it ends. The cooldown length is, in priority order:
  1. the `retry-after` header;
  2. 1 h for a per-day quota;
  3. Gemini's `RetryInfo.retryDelay` or a delay stated in the message;
  4. otherwise 60 s.

  It is capped at 1 h. A cooldown never adds a paid provider.
- **Gemini thinking:** gemini-3 requests send `generationConfig.thinkingConfig.thinkingLevel` = `GEMINI_THINKING_LEVEL` (default `low`; `none` sends nothing), because the API default (high) makes each agent round slow. If the API answers 400 mentioning thinking, the request is resent once without it and the provider stops sending it.
- **Retries:** only 5xx errors and timeouts are retried, with backoff. A timeout is retried only when the time left in the budget covers two more full timeouts (`_timeout_retry_allowed`); otherwise the next provider gets the remaining time (plus the single short-429 wait above). Each attempt's timeout is the smaller of `LLM_TIMEOUT_SECONDS` and the time left in the budget, and there is no sleep after the last attempt.
- A cut-off answer (`finish_reason=length` on the OpenAI format, or Gemini `MAX_TOKENS`, even with partial text, when there are no tool calls) and Gemini safety blocks (SAFETY, RECITATION, PROHIBITED_CONTENT, BLOCKLIST, SPII) count as failures.
- **Returns:** it returns an `LLMResponse` with an `error_code` and never raises. Users see only a generic reason derived from that error code; the sanitised provider detail goes to the server log.
- **Redaction:** keys are always redacted (`sanitize_error`, `_redact_key`), covering `sk-`, `gsk_`, `AIza`, `AQ.` and `Bearer`.
- **Token budget:** a typical 2-round question uses about 2.5K and 3.3K tokens per request. That fits Groq's free 8K tokens per minute, and `GROQ_MAX_COMPLETION_TOKENS` defaults to 1024.

## App language and translation (`translator.py`)
- `translate_texts(texts, language, deadline)` sends English text to the provider chain (`llm_service.generate`, JSON array in and out, ≤6,000 characters per request) and **verifies each result**: the same numbers (Devanagari digits read as ASCII), every vocabulary chemical name and banned-chemical key of the source still present (`grounding.chemical_terms_in`), none added. A failing string returns `None` and the caller shows the English. Results are cached per process (LRU, 5,000). No DB access.
- Used by `POST /i18n/translate` (page text from the engines) and by `process_query` for a rule-based answer (block by block, split on blank lines so tables stay whole) and for notices appended after an agent answer. Untranslated parts get `UNTRANSLATED_NOTE` (hand-written Hindi/Marathi).

## Training scripts: caveats
- `ml_training/train_disease_model.py` trains a **MobileNetV3** and writes `trained_models/disease_detection/best_model.pth`. That file is **not** used at inference, which uses the ViT.
- `load_hf_model.py` only downloads a label map.
- Training is long-running and overwrites model files. Ask before running it.
