"""AgriMind AI — CIB&RC "Major Uses of Pesticides" extractor.

Builds ``backend/data/cibrc/major_uses.json`` from the official CIB&RC
(Directorate of Plant Protection, Quarantine & Storage) "Major Uses of
Pesticides" PDFs, which list every registered crop/pest use with the dose per
hectare, the spray-water volume and the waiting period (PHI).

Source: https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides
The PDFs are not committed (download them again for a new edition). The PDFs
say they are "compiled ... for guidance and not for legal purposes": the
product label remains the legal authority, and AgriMind says so.

Accuracy rules
- Rows are read from the PDF's ruled tables (pdfplumber), not from free text.
- Each row's a.i. dose is cross-checked against formulation dose × the
  product's concentration. Only rows that agree (``check == "verified"``)
  may be used to compute per-acre / per-tank quantities at runtime; the rest
  are kept "as printed" and shown only with a "confirm on label" warning.
- Public-health, household and locust sections are excluded.

Usage (build-time only; pdfplumber is a dev dependency):
    python ml_training/build_cibrc_major_uses.py \
        --insecticide <pdf> --fungicide <pdf> --herbicide <pdf> --edition 2026-09-30
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "cibrc" / "major_uses.json"
SOURCE_PAGE = "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides"

# ─── Section headings (matched on the page, with their vertical position) ───
SECTION_HEADINGS = {
    "insecticide": [
        (r"Combination Product|Insecticides combination registered", "combination"),
        (r"PUBLIC HEALTH USE|HOUSEHOLD INSECTICIDES|Locust Control", "excluded"),
    ],
    "fungicide": [(r"Fungicides Combination Uses", "combination")],
    "herbicide": [(r"HERBICIDE COMBINATIONS", "combination")],
}

FORM_CODES = (
    r"(?:EC|SC|WP|WG|WDG|SP|SG|GR|G|CG|CS|OD|EW|DF|FS|DS|ZC|SE|SL|ME|ULV|DP|D|AS|ZW|WS|TB|"
    r"FU|GB|RB|CB|DT|MG|GEL|WT|OS|OL|ES|ZE|DC|EO|SPE|SC-FS)"
)
LIQUID_CODES = {"EC", "SC", "SL", "EW", "ME", "OD", "SE", "CS", "ZC", "FS", "AS", "ZW", "ULV", "OS",
                "OL", "ES", "ZE", "DC", "EO"}
EXCLUDED_CROP_WORDS = ("public health", "household", "building", "construction", "wood", "plywood",
                       "godown", "warehouse", "ware house", "storage structure", "fabric", "locust")
NUM = r"\d+(?:\.\d+)?"


def clean(cell: str | None) -> str:
    return " ".join((cell or "").replace("\n", " ").split())


def is_product_row(cells: list[str]) -> bool:
    filled = [c for c in cells if c]
    if len(filled) != 1 or not cells[0]:
        return False
    t = cells[0]
    return "%" in t or "g/l" in t.lower() or re.search(r"\b" + FORM_CODES + r"\b", t) is not None


def is_header_row(cells: list[str]) -> bool:
    joined = " ".join(cells).lower()
    return any(k in joined for k in ("dosage per ha", "dosage/ha", "waiting period", "common name of",
                                      "a. i. (g)", "a.i. (g)", "dilution in", "formulation (g"))


def formulation_code(product: str) -> str | None:
    m = re.findall(r"\b" + FORM_CODES + r"\b", re.sub(r"\([^)]*\)", " ", product))
    return m[-1] if m else None


def product_concentration(product: str) -> float | None:
    """Total % concentration of the product name; g/L counts as % w/v (÷10).

    A parenthesised restatement ("13% w/w EC (12% w/v EC)") is ignored.
    """
    name = re.sub(r"\([^)]*\)", " ", product)
    pct = re.findall(r"(\d+(?:\.\s?\d+)?)\s*%", name)
    gl = re.findall(r"(\d+(?:\.\d+)?)\s*g\s*/\s*l\b", name, re.I)
    if not pct and not gl:
        return None
    return sum(float(p.replace(" ", "")) for p in pct) + sum(float(g) / 10 for g in gl)


def _norm_dose_text(text: str) -> str:
    t = text.lower().replace("–", "-").replace("—", "-").replace(",", "")
    t = re.sub(r"\bto\b", "-", t)
    t = re.sub(r"(?<=\d)\s*(?:gm|g|ml|kg|ltr|lit|l)\b\.?(?:/ha)?", "", t)
    return t.strip()


def _parse_simple(t: str) -> tuple[float, float] | None:
    nums = re.findall(NUM, t)
    if not nums:
        return None
    if len(nums) == 1:
        v = float(nums[0])
        return (v, v)
    if len(nums) == 2 and re.fullmatch(r"\s*" + NUM + r"\s*-\s*" + NUM + r"\s*", t):
        return (float(nums[0]), float(nums[1]))
    return None  # several values in one cell: ambiguous


def parse_dose(text: str) -> tuple[float, float] | None:
    """'500 - 1000' → (500, 1000); '400 + 80' → (480, 480); '90 (15+75)' → (90, 90);
    '62.5 + 625 to 78.1 + 781.3' → (687.5, 859.4). None when absent or ambiguous."""
    if not text or "%" in text:
        return None
    t = _norm_dose_text(text)
    t = re.sub(r"\(\s*" + NUM + r"(?:\s*\+\s*" + NUM + r")+\s*\)", "", t).strip()  # breakdown after a total
    if not re.search(NUM, t) or re.search(r"[a-z]", t):
        return None
    if "+" not in t:
        return _parse_simple(t)
    sides = re.split(r"\s+-\s+|(?<=\d)-(?=\s*\d+(?:\.\d+)?\s*\+)", t)
    if len(sides) == 2 and all("+" in s for s in sides) and sides[0].count("+") == sides[1].count("+"):
        lo = [_parse_simple(p) for p in sides[0].split("+")]
        hi = [_parse_simple(p) for p in sides[1].split("+")]
        if all(lo) and all(hi):
            return (sum(x[0] for x in lo), sum(x[0] for x in hi))
        return None
    parts = [_parse_simple(p) for p in t.split("+")]
    if not all(parts):
        return None
    return (sum(p[0] for p in parts), sum(p[1] for p in parts))


def parse_percent(text: str) -> tuple[float, float] | None:
    """'0.1%' → (0.1, 0.1); '0.07-0.1%' → (0.07, 0.1)."""
    if not text or "%" not in text:
        return None
    t = text.replace("–", "-").replace("(", " ").replace(")", " ")
    m = re.fullmatch(r"\s*(" + NUM + r")\s*%?\s*(?:-\s*(" + NUM + r")\s*%)?\s*", t)
    if not m:
        return None
    lo = float(m.group(1))
    return (lo, float(m.group(2)) if m.group(2) else lo)


def parse_water(text: str) -> tuple[float, float] | None:
    """Leading litres/ha value or range ('500-750 (in water) depending ...' → (500, 750)).
    None for 'As required', '-', or a drone-only volume."""
    t = _norm_dose_text(text)
    m = re.match(r"\s*(" + NUM + r")(?:\s*-\s*(" + NUM + r"))?(.*)", t)
    if not m or re.match(r"\s*\(?\s*via\s+drone", m.group(3)):
        return None
    lo = float(m.group(1))
    hi = float(m.group(2)) if m.group(2) else lo
    return (lo, hi) if 0 < lo <= hi else None


PER_LITRE_RE = re.compile(
    r"\s*(" + NUM + r")(?:\s*-\s*(" + NUM + r"))?\s*(ml|g|gm)\s*(?:/|per)\s*(?:l|lit|litre|liter|ltr)\b\.?(?:\s*of\s*water)?\s*",
    re.I)


def parse_per_litre(text: str) -> tuple[float, float, str] | None:
    """'0.5-1.0 ml/l of water' → (0.5, 1.0, 'ml'); '2.5 ml per lit of water' → (2.5, 2.5, 'ml')."""
    t = (text or "").replace("–", "-").replace("to", "-")
    m = PER_LITRE_RE.fullmatch(t)
    if not m:
        return None
    lo = float(m.group(1))
    hi = float(m.group(2)) if m.group(2) else lo
    return (lo, hi, "ml" if m.group(3).lower() == "ml" else "g")


def parse_phi(text: str) -> int | None:
    t = text.strip()
    return int(t) if re.fullmatch(r"\d{1,3}", t) else None


def classify_kind(product: str, target: str, crop: str) -> str:
    blob = f"{product} {target} {crop}".lower()
    code = formulation_code(product)
    if code in {"GR", "G", "CG", "DP", "D", "GB", "RB"} or re.search(r"\b(granules?|bait|dust)\b", product, re.I):
        return "granule_or_dust"
    if "seed treat" in blob or "per kg seed" in blob or code in {"FS", "DS", "WS"}:
        return "seed_treatment"
    if any(w in blob for w in ("per plant", "/plant", "per tree", "/tree", "soil drench", "nursery")):
        return "special"
    return "spray"


# ─── Extraction ───
def headings(page, category: str) -> list[tuple[float, str]]:
    found = []
    for pattern, section in SECTION_HEADINGS[category]:
        for hit in page.search(pattern, regex=True, case=False):
            found.append((hit["top"], section))
    return sorted(found)


def extract(pdf_path: Path, category: str) -> tuple[list[dict], Counter]:
    import pdfplumber  # build-time dependency only

    records: list[dict] = []
    stats: Counter = Counter()
    section = "single"
    with pdfplumber.open(str(pdf_path)) as pdf:
        product: str | None = None
        crop: str | None = None
        for pn, page in enumerate(pdf.pages, 1):
            marks = headings(page, category) if pn > 1 else []  # page 1 holds the contents list
            for table in page.find_tables():
                raw = table.extract()
                if not raw:
                    continue
                ncol = max(len(r) for r in raw)
                rows = [[clean(c) for c in r] + [""] * (ncol - len(r)) for r in raw]
                keep = [j for j in range(ncol) if any(r[j] for r in rows)]
                for r_cells, r_obj in zip(rows, table.rows, strict=False):
                    cells = [r_cells[j] for j in keep]
                    top = r_obj.bbox[1]
                    for mark_top, sec in marks:
                        if mark_top <= top and section != "excluded":
                            section = sec if not (section == "combination" and sec == "single") else section
                    if section == "excluded":
                        stats["excluded_section"] += 1
                        continue
                    if not any(cells) or is_header_row(cells):
                        continue
                    if is_product_row(cells):
                        product, crop = cells[0], None
                        continue
                    if product is None or len(cells) < 6:
                        stats["skipped_shape"] += 1
                        continue
                    tail = [c for c in cells[2:] if c]
                    if cells[0] == "" and cells[1] and not tail and records and records[-1]["product"] == product:
                        records[-1]["target"] = f'{records[-1]["target"]} {cells[1]}'.strip()
                        stats["merged_continuation"] += 1
                        continue
                    if cells[0]:
                        crop = cells[0]
                    if not crop or any(w in crop.lower() for w in EXCLUDED_CROP_WORDS):
                        stats["excluded_crop"] += 1
                        continue
                    if len(cells) == 6:
                        ai, form, water, phi = cells[2:6]
                    elif len(tail) == 4:
                        ai, form, water, phi = tail
                    else:
                        stats["skipped_columns"] += 1
                        continue
                    records.append(build_record(category, section, pn, product, crop, cells[1], ai, form, water, phi))
    return records, stats


def build_record(category, section, page, product, crop, target, ai, form, water, phi) -> dict:
    rec = {
        "category": category, "section": section, "page": page, "product": product,
        "formulation": formulation_code(product), "crop": crop, "target": target,
        "ai_dose": ai, "formulation_dose": form, "water_l": water, "phi": phi,
        "kind": classify_kind(product, target, crop),
        "phi_days": parse_phi(phi), "water_l_range": parse_water(water),
        "formulation_range": None, "formulation_unit": None, "percent_range": None, "per_litre": None,
        "check": "unchecked",
    }
    liquid = rec["formulation"] in LIQUID_CODES
    pct = parse_percent(form)
    if pct:
        rec["percent_range"] = pct
        rec["check"] = "percent"
        return rec
    per_l = parse_per_litre(form)
    if per_l:
        rec["per_litre"] = per_l
        rec["check"] = "per_litre"
        return rec
    conc = product_concentration(product)
    a, f = parse_dose(ai), parse_dose(form)
    if conc and a and f:
        rec["check"] = "mismatch"
        for scale, unit in ((1, "ml" if liquid else "g"), (1000, "L" if liquid else "kg"), (0.001, "ml" if liquid else "g")):
            expected = (f[0] * conc / 100 * scale, f[1] * conc / 100 * scale)
            if all(abs(e - x) <= max(0.06 * x, 0.6) for e, x in zip(expected, a, strict=True)):
                rec.update(check="verified", formulation_range=f, formulation_unit=unit)
                break
    return rec


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for cat in ("insecticide", "fungicide", "herbicide"):
        ap.add_argument(f"--{cat}", type=Path, required=True)
    ap.add_argument("--edition", required=True, help="date the PDFs are 'as on', YYYY-MM-DD")
    ap.add_argument("--out", type=Path, default=OUT_PATH)
    args = ap.parse_args()
    date.fromisoformat(args.edition)  # validates YYYY-MM-DD

    all_records, files = [], []
    for cat in ("insecticide", "fungicide", "herbicide"):
        path: Path = getattr(args, cat)
        recs, stats = extract(path, cat)
        all_records.extend(recs)
        files.append({"category": cat, "file": path.name, "sha256": sha256(path)})
        print(f"{cat}: {len(recs)} rows {dict(Counter(r['check'] for r in recs))} "
              f"sections {dict(Counter(r['section'] for r in recs))} {dict(stats)}")

    for i, r in enumerate(all_records):
        r["id"] = i
    out = {
        "source": "CIB&RC Major Uses of Pesticides (Directorate of Plant Protection, Quarantine & Storage)",
        "source_url": SOURCE_PAGE,
        "edition": args.edition,
        "disclaimer": "Compiled by CIB&RC for guidance and not for legal purposes; the product label is the legal authority.",
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": files,
        "records": all_records,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(args.out)
    print(f"wrote {len(all_records)} records to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
