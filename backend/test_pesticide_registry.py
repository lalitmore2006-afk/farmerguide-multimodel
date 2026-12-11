"""
AgriMind AI — Registered Pesticide Uses & Tank-Mix Test Suite
Covers the CIB&RC "Major Uses of Pesticides" dataset (data/cibrc/major_uses.json) and the engine built on it
(app/ml/treatment_advisor/registry.py):
1. Dataset provenance and integrity: every 'verified' row satisfies a.i. = formulation x strength; rows
   spot-checked against the PDF (Acetamiprid 20% SP on cotton, p.3).
2. Farmer-unit arithmetic: per acre (x 0.404686), area totals, per-tank amounts at the label's minimum water.
3. Crop and pest matching: Hindi/Marathi names, plurals, no substitution ('sweet potato' is not potato,
   'mite' is not 'termite').
4. Spray plans skip banned actives (paraquat) and show unverified rows only "as printed".
5. Tank-mix verdicts: banned, restricted, DAESI table and specific rules, documented combinations,
   registered ready-mixes, unknown products, never a bare "safe".
6. API endpoints, agent tools, grounding vocabulary and the deterministic chat path.
No network and no LLM. Run from backend/ with the venv active:
    python -m pytest test_pesticide_registry.py -v
"""

import json
import re

import testing_env  # (must precede app imports: throwaway DB, no LLM keys, empty library)
from fastapi.testclient import TestClient

from app.main import app
from app.ml.orchestrator import agent_tools, grounding
from app.ml.orchestrator.thinking_engine import orchestrator
from app.ml.treatment_advisor import registry as R

client = TestClient(app)


def _records():
    return R._load()["records"]


# ─── 1. Dataset ──────────────────────────────────────────────────────────────

def test_dataset_has_provenance_and_enough_verified_rows():
    raw = json.loads(R.DATA_PATH.read_text(encoding="utf-8"))
    assert raw["edition"] == "2026-09-30"
    assert raw["source_url"].startswith("https://ppqs.gov.in/")
    assert "not for legal purposes" in raw["disclaimer"]
    assert {f["category"] for f in raw["files"]} == {"insecticide", "fungicide", "herbicide"}
    assert all(re.fullmatch(r"[0-9a-f]{64}", f["sha256"]) for f in raw["files"])
    verified = [r for r in raw["records"] if r["check"] == "verified"]
    assert len(raw["records"]) > 2000 and len(verified) > 1500


def test_every_verified_row_satisfies_the_dose_identity():
    from ml_training.build_cibrc_major_uses import parse_dose, product_concentration
    for r in _records():
        if r["check"] != "verified":
            continue
        conc = product_concentration(r["product"])
        a, f = parse_dose(r["ai_dose"]), parse_dose(r["formulation_dose"])
        scale = {"g": 1, "ml": 1, "kg": 1000, "L": 1000}[r["formulation_unit"]]
        ok = any(all(abs(fv * conc / 100 * s - av) <= max(0.06 * av, 0.6) for fv, av in zip(f, a, strict=True))
                 for s in (scale, 0.001))
        assert ok, r["product"]


def test_row_matches_the_pdf():
    # Printed on p.3 of the insecticide list: Cotton, Whiteflies, a.i. 20 g, formulation 100 g, 500–600 L, 15 days.
    rows = [r for r in _records() if r["product"] == "Acetamiprid 20 % SP" and r["crop"] == "Cotton"
            and "Whiteflies" in r["target"]]
    assert len(rows) == 1
    r = rows[0]
    assert (r["ai_dose"], r["formulation_dose"], r["water_l"], r["phi_days"], r["page"]) == ("20", "100", "500 – 600", 15, 3)
    assert r["check"] == "verified" and r["formulation_unit"] == "g" and r["section"] == "single"


def test_non_agricultural_sections_are_excluded():
    assert not any("public health" in r["crop"].lower() or "household" in r["crop"].lower() for r in _records())


# ─── 2. Arithmetic ───────────────────────────────────────────────────────────

def test_quantities_per_acre_area_and_tank():
    r = next(r for r in _records() if r["product"] == "Acetamiprid 20 % SP" and "Whiteflies" in r["target"])
    q = R.quantities(r, area_acres=2.5, tank_litres=15)
    # 100 g/ha x 0.404686 = 40.5 g/acre; 2.5 acres = 101 g; water 500 L/ha = 202 L/acre = 13.5 tanks -> 3 g/tank
    assert q["per_acre"] == "40 g" and q["for_your_area"] == "101 g"
    assert q["tanks_per_acre"] == 13.5 and q["per_tank"] == "3 g"
    assert q["spray_water_per_acre"] == "202–243 L"


def test_unverified_rows_get_no_computed_quantities():
    r = next(r for r in _records() if r["check"] == "mismatch")
    assert R.quantities(r) is None
    row = R._row_out(r, 1.0, 15.0)
    assert "quantities" not in row and row["dose_check"].startswith("as printed")


def test_percent_rows_give_per_tank_amounts():
    r = {"check": "percent", "percent_range": [0.1, 0.1], "kind": "spray", "formulation": "WP"}
    q = R.quantities(r, tank_litres=15)
    assert q["per_tank"] == "15 g" and q["per_litre"] == "1 g"


# ─── 3. Matching ─────────────────────────────────────────────────────────────

def test_crop_names_resolve_without_substitution():
    assert R.resolve_crop("dhan") == "rice" and R.resolve_crop("गेहूं") == "wheat"
    assert R.resolve_crop("Tomatoes") == "tomato" and R.resolve_crop("kapus") == "cotton"
    assert R.resolve_crop("transplanted rice") == "rice"
    assert R.resolve_crop("black gram") == "blackgram" and R.resolve_crop("gram") == "chickpea"
    assert R.resolve_crop("sweet potato") is None and R.resolve_crop("xyz") is None


def test_pest_matching_is_whole_word():
    assert R.target_matches("bollworm", "Pink boll worm, Spotted boll worm", "insecticide")
    assert R.target_matches("white fly", "Whiteflies", "insecticide")
    assert R.target_matches("मावा", "Aphids, Jassids", "insecticide")
    assert not R.target_matches("mite", "Termite", "insecticide")
    assert R.target_matches("weeds", "Echinochloa crusgalli", "herbicide")


# ─── 4. Spray Plans ──────────────────────────────────────────────────────────

def test_spray_plan_lists_registered_products_and_ready_mixes():
    plan = R.spray_plan("cotton", ["whitefly", "pink bollworm"], area_acres=3)
    assert plan["status"] == "ok" and plan["crop"] == "cotton"
    assert all(b["options"] for b in plan["by_problem"])
    assert plan["registered_ready_mixes_covering_several"]
    assert "not for legal purposes" in plan["source"]


def test_spray_plan_never_offers_a_banned_active():
    assert any("Paraquat" in r["product"] for r in _records())  # still printed in the 30.09.2026 list
    plan = R.spray_plan("tea", ["weeds"], max_options=50)
    names = [o["product"] for b in plan["by_problem"] for o in b["options"]]
    assert names and not any("paraquat" in n.lower() for n in names)


def test_unknown_crop_is_not_available():
    assert R.spray_plan("dragon fruit", ["aphid"])["status"] == "not_available"


# ─── 5. Tank Mix ─────────────────────────────────────────────────────────────

def mix(products, crop=None):
    return R.check_tank_mix(products, crop)


def test_banned_product_means_do_not_mix():
    assert mix(["Endosulfan", "Mancozeb"], "chilli")["verdict_code"] == "do_not_mix"


def test_restricted_product_is_avoided_not_called_banned():
    res = mix(["Monocrotophos", "urea"], "cotton")
    assert res["verdict_code"] == "avoid"
    assert any("restricted list" in f["reason"] for f in res["findings"])
    assert not any("not allowed in India" in f["reason"] for f in res["findings"])


def test_daesi_specific_rules():
    assert mix(["glyphosate", "2,4-D"])["verdict_code"] == "avoid"
    res = mix(["Metsulfuron methyl", "Profenofos"])
    assert res["verdict_code"] == "avoid" and any("p.231" in f["source"] for f in res["findings"])


def test_daesi_type_table():
    assert mix(["Mancozeb 75% WP", "Imidacloprid 17.8% SL"], "tomato")["verdict_code"] == "test_first"
    assert mix(["Hexaconazole", "Pendimethalin"])["verdict_code"] == "avoid"  # fungicide + herbicide


def test_documented_combination_and_ready_mix():
    res = mix(["Atrazine", "urea"], "maize")
    assert res["verdict_code"] == "generally_compatible"
    assert any(f["verdict"] == "Documented combination" for f in res["findings"])
    res = mix(["Azoxystrobin", "Tebuconazole"], "rice")
    assert res["ready_mixes"] and res["verdict_code"] == "generally_compatible"


def test_every_answer_carries_the_jar_test_and_order():
    res = mix(["Mancozeb 75% WP", "Imidacloprid 17.8% SL", "sticker"])
    assert len(res["jar_test"]) == 4 and "30 minutes" in " ".join(res["jar_test"])
    assert res["mixing_order"]["your_products_in_order"] == ["Mancozeb 75% WP", "Imidacloprid 17.8% SL", "sticker"]
    assert "100%" not in res["verdict"] and "safe" not in res["verdict"].lower()


def test_unknown_product_needs_a_jar_test_and_the_label():
    res = mix(["Coragen", "Mancozeb"])
    assert res["verdict_code"] == "test_first"
    assert any("Not found in the official lists" in f["reason"] for f in res["findings"])


def test_mix_input_bounds():
    assert mix(["Mancozeb"])["status"] == "invalid_input"
    assert mix(["a1", "b2", "c3", "d4", "e5", "f6"])["status"] == "invalid_input"


# ─── 6. API, Tools, Grounding, Chat ──────────────────────────────────────────

def test_endpoints_require_a_token():
    assert client.post("/api/v1/treatment/spray-plan", json={"crop": "rice", "problems": ["blast"]}).status_code == 401
    assert client.post("/api/v1/treatment/mix-check", json={"products": ["a", "b"]}).status_code == 401


def test_spray_plan_and_mix_check_endpoints():
    h = testing_env.auth_headers(client)
    r = client.get("/api/v1/treatment/registered-crops", headers=h)
    assert r.status_code == 200 and "rice" in r.json()["crops"]
    r = client.post("/api/v1/treatment/spray-plan", headers=h,
                    json={"crop": "Rice", "problems": ["blast"], "area_acres": 2, "soil_ph": 8.2})
    assert r.status_code == 200
    body = r.json()
    assert body["by_problem"][0]["options"] and body["soil"]["ph"]["status"] == "Moderately Alkaline"
    assert client.post("/api/v1/treatment/spray-plan", headers=h,
                       json={"crop": "dragon fruit", "problems": ["aphid"]}).status_code == 404
    assert client.post("/api/v1/treatment/spray-plan", headers=h,
                       json={"crop": "rice", "problems": []}).status_code == 422
    assert client.post("/api/v1/treatment/spray-plan", headers=h,
                       json={"crop": "rice", "problems": ["blast"], "area_acres": 0}).status_code == 422
    r = client.post("/api/v1/treatment/mix-check", headers=h, json={"products": ["glyphosate", "2,4-D"]})
    assert r.status_code == 200 and r.json()["verdict"] == "Avoid mixing"
    assert client.post("/api/v1/treatment/mix-check", headers=h,
                       json={"products": ["Mancozeb", "mancozeb"]}).status_code == 422


def test_agent_tools_validate_and_return_grounded_numbers():
    res, thought = agent_tools.execute_tool("find_registered_pesticides",
                                            {"crop": "cotton", "problem": "whitefly", "area_acres": 2})
    assert res["status"] == "ok" and res["by_problem"][0]["options_shown"]
    assert thought["stage"].startswith("Tool: CIB&RC")
    answer = f"Use {res['by_problem'][0]['options_shown'][0]['quantities']['per_tank']} per 15 litre tank."
    assert grounding.ungrounded_quantities(answer, [res], "") == []
    res, _ = agent_tools.execute_tool("check_tank_mix", {"product_1": "glyphosate", "product_2": "2,4-D"})
    assert res["verdict"] == "Avoid mixing"
    res, _ = agent_tools.execute_tool("check_tank_mix", {"product_1": "glyphosate"})
    assert res["status"] == "invalid_input"


def test_grounding_catches_an_active_no_tool_returned():
    assert "flonicamid" in grounding.CHEMICAL_TERMS
    assert grounding.ungrounded_chemicals("Spray Flonicamid on cotton.", [], "") == ["flonicamid"]


def test_deterministic_chat_answers_mix_and_registered_use_questions():
    r = orchestrator.process_query("Can I mix glyphosate with 2,4-D?", [], {})
    assert r["intent"] == "pesticide_treatment" and "Avoid mixing" in r["response_text"]
    assert "Jar test" in r["response_text"]
    r = orchestrator.process_query("cotton me whitefly aur pink bollworm ke liye kaunsi dawai, 3 acre", [], {})
    assert r["models_used"] == [agent_tools.TOOL_LABELS["find_registered_pesticides"]]
    assert "3 acres" in r["response_text"] and "Per tank" in r["response_text"]
    r = orchestrator.process_query("धान में ब्लास्ट के लिए कौन सी दवाई", [], {})
    assert "Registered pesticides for rice" in r["response_text"]


# ─── 7. Review Regressions ───────────────────────────────────────────────────

def test_herbicide_tolerant_rows_never_match_the_ordinary_crop():
    ht = [r for r in _records() if "toleran" in r["crop"].lower()]
    assert ht and all(not r["_crops"] for r in ht)
    for crop in ("rice", "wheat", "mustard"):
        names = [o["product"] for o in R.spray_plan(crop, ["weeds"], max_options=500)["by_problem"][0]["options"]]
        assert not any(o.startswith(("Imazethapyr 10", "Imazapic")) for o in names), crop


def test_seed_treatment_and_non_per_ha_rows_get_no_quantities():
    for r in _records():
        if r["check"] == "verified" and (r["kind"] == "seed_treatment" or re.search(r"tree|plant|m2", r["water_l"], re.I)):
            assert R.quantities(r) is None, (r["product"], r["water_l"])


def test_directed_spray_rows_say_so():
    rows = [R._row_out(r, 1, 15) for r in _records() if "directed" in r["crop"].lower()]
    assert rows and all("Directed spray only" in row["note"] for row in rows)


def test_documented_pair_applies_only_on_its_crop():
    assert mix(["Mancozeb 75% WP", "2,4-D amine salt"], "tomato")["verdict_code"] == "avoid"
    assert mix(["Mancozeb", "2,4-D"], "wheat")["verdict_code"] == "generally_compatible"


def test_other_crops_are_not_read_as_a_registered_crop():
    assert R.crop_keys_in("spray for weevil in sweet potato") == set()
    assert R.resolve_crop("horse gram") is None


def test_products_without_percent_sign_and_unrated_pairs():
    assert R.resolve_product("Imidacloprid 17.8 SL")["kind"] == "pesticide"
    assert mix(["urea", "sticker"])["verdict_code"] == "test_first"


def test_named_product_is_not_bypassed_by_the_registry_list():
    r = orchestrator.process_query("imidacloprid for aphids on cotton, 2 acres", [], {})
    assert "Imidacloprid" in r["response_text"]
