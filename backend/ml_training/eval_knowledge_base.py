"""
AgriMind AI — Evaluate Knowledge Library Retrieval
Reports hit@5 and MRR over data/knowledge_eval.jsonl, plus the cosine scores of the expected
passages, to tune RAG_MIN_SCORE and RAG_TOP_K. Each line of the eval file is one JSON object:
    {"question": "...", "expected_file": "file name in sources.json", "expected_page": 12, "language": "hi"}
expected_page and language are optional (without a page, any passage of the file counts).

Run from backend/ with the venv active, after building the index:
    python ml_training/eval_knowledge_base.py [--eval-file path] [--k 5]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # import `app` from backend/

from app.config import DATA_DIR
from app.ml.knowledge_base import knowledge_base

EVAL_FILE = DATA_DIR / "knowledge_eval.jsonl"
HOW_TO = f"""No evaluation questions found in {EVAL_FILE}.
Add about 20 questions in English, Hindi and Marathi that your documents answer, one JSON object per line:
  {{"question": "When should the first irrigation be given to wheat?", "expected_file": "<file>.pdf", "expected_page": 12, "language": "en"}}
  {{"question": "गेहूं में पहली सिंचाई कब करें?", "expected_file": "<file>.pdf", "expected_page": 12, "language": "hi"}}
expected_file is the document's file name as listed in data/knowledge/sources.json; expected_page is optional."""


def load_questions(path: Path):
    questions = []
    if not path.is_file():
        return questions
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError:
            print(f"Line {n}: not valid JSON; skipped.")
            continue
        if not isinstance(item, dict) or not item.get("question") or not item.get("expected_file"):
            print(f"Line {n}: needs 'question' and 'expected_file'; skipped.")
            continue
        questions.append(item)
    return questions


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate document library retrieval (hit@k, MRR).")
    parser.add_argument("--eval-file", type=Path, default=EVAL_FILE)
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    questions = load_questions(args.eval_file)
    if not questions:
        print(HOW_TO)
        return 0
    status = knowledge_base.status()
    if status["state"] != "ready":
        print(f"The knowledge library is not ready ({status['state']}: {status['message'] or 'no index'}). "
              "Run python ml_training/build_knowledge_index.py first.")
        return 1

    hits = 0
    reciprocal = 0.0
    below_threshold = 0
    expected_scores = []
    for item in questions:
        ranked = knowledge_base.search(item["question"], k=args.k, apply_threshold=False)
        shown = knowledge_base.search(item["question"], k=args.k)
        rank = None
        for pos, hit in enumerate(shown, start=1):
            page_ok = item.get("expected_page") in (None, hit.get("page"))
            if hit.get("source") == item["expected_file"] and page_ok:
                rank = pos
                break
        expected = [h["score"] for h in ranked if h.get("source") == item["expected_file"]
                    and item.get("expected_page") in (None, h.get("page"))]
        if expected:
            expected_scores.append(max(expected))
        if not shown:
            below_threshold += 1
        if rank:
            hits += 1
            reciprocal += 1.0 / rank
        best = ranked[0]["score"] if ranked else None
        print(f"[{'HIT @' + str(rank) if rank else 'MISS  '}] ({item.get('language', '?')}) best cosine "
              f"{best if best is not None else '-'}: {item['question'][:80]}")

    n = len(questions)
    print(f"\n{n} questions, k={args.k}, RAG_MIN_SCORE={knowledge_base.min_score}")
    print(f"hit@{args.k}: {hits / n:.3f} ({hits}/{n})")
    print(f"MRR:    {reciprocal / n:.3f}")
    print(f"Questions with no passage above RAG_MIN_SCORE: {below_threshold}")
    if expected_scores:
        print(f"Cosine of the expected passage (when in the top {args.k} without the threshold): "
              f"min {min(expected_scores):.3f}, max {max(expected_scores):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
