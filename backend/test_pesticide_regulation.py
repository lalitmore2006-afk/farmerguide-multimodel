"""
AgriMind AI — Pesticide Regulation Test Suite
Validates AgriMind's banned and restricted chemical data against the Government of India list
(DPPQ&S "List of pesticides which are banned, refused registration and restricted in use", updated 31.10.2026):
1. Corrected statuses and notification references of the curated entries (carbofuran, chlorpyrifos and
   monocrotophos are restricted, not banned outright; paraquat dichloride was banned by S.O. 5234(E) in 2026).
2. Chemicals added from the official list are detected, including trade names and Hindi/Marathi spellings.
3. A name inside a longer banned name is not reported twice (methyl parathion is not also ethyl parathion), but
   two names mentioned separately are both reported; Markdown emphasis does not hide a name.
4. The safety check's partial-name fallback no longer flags generic words such as "copper" or "calcium", nor
   registered relatives such as meptyldinocap (Karathane Gold).
5. Crop/use restrictions (RESTRICTED_USES) are reported as information, never as a ban.
No network and no LLM. Run from backend/ with the venv active:
    python -m pytest test_pesticide_regulation.py -v
"""

import testing_env  # noqa: F401  (must precede app imports: throwaway DB, no LLM keys, empty library)
from app.ml.orchestrator import agent_tools
from app.ml.orchestrator import thinking_engine as te
from app.ml.treatment_advisor import (APPROVED_PESTICIDES, BANNED_CHEMICALS, RESTRICTED_USES, find_banned_chemicals,
                                      find_restricted_uses, treatment_advisor)

BANNED = "Banned for manufacture, import and use in India"


def keys(text, **kw):
    return [c["key"] for c in find_banned_chemicals(text, **kw)]


# ─── 1. Curated Entries Follow the Official List ─────────────────────────────

def test_curated_entries_have_the_official_status_and_order():
    expected = {
        "endosulfan": (BANNED, "Writ Petition (Civil) No. 213 of 2011"),
        "methyl parathion": (BANNED, "S.O. 3951(E) dated 8 August 2018"),
        "phosphamidon": (BANNED, "S.O. 3951(E) dated 8 August 2018"),
        "memc": (BANNED, "S.O. 3951(E) dated 8 August 2018"),
        "paraquat": (BANNED, "S.O. 5234(E) dated 22 September 2026"),
    }
    for key, (status, ref) in expected.items():
        assert BANNED_CHEMICALS[key]["status"] == status, key
        assert ref in BANNED_CHEMICALS[key]["notification_ref"], key
    for key in ("dichlorvos", "phorate"):
        assert BANNED_CHEMICALS[key]["status"].startswith(BANNED)
        assert "S.O. 1196(E) dated 20 March 2020" in BANNED_CHEMICALS[key]["notification_ref"]
    # Restricted by law (AgriMind still does not recommend them): the status must not claim a full ban.
    assert BANNED_CHEMICALS["chlorpyrifos"]["status"] == "Restricted in India: banned for use on ber, citrus and tobacco"
    assert "Carbofuran 3% encapsulated granule (CG)" in BANNED_CHEMICALS["carbofuran"]["status"]
    assert BANNED_CHEMICALS["monocrotophos"]["status"].startswith("Restricted in India: banned for use on vegetables")
    for key in ("chlorpyrifos", "carbofuran", "monocrotophos"):
        assert "S.O. 4294(E) dated 3 October 2023" in BANNED_CHEMICALS[key]["notification_ref"]


def test_added_entries_state_only_what_the_list_says():
    for key in ("carbaryl", "triazophos", "dicofol", "nicotine sulphate", "simazine", "epn", "ddt"):
        info = BANNED_CHEMICALS[key]
        assert info["safe_alternatives"] == [] and info["hazard_category"] == ""
        assert "DPPQ&S list" in info["notification_ref"]
    assert BANNED_CHEMICALS["carbaryl"]["notification_ref"].startswith("S.O. 3951(E) dated 8 August 2018")
    assert BANNED_CHEMICALS["dicofol"]["notification_ref"].startswith("S.O. 4294(E) dated 3 October 2023")
    assert BANNED_CHEMICALS["simazine"]["status"].startswith("Withdrawn in India")
    assert BANNED_CHEMICALS["epn"]["status"] == "Refused registration in India"
    # Official list: 50 banned rows (paraquat's two salts share one entry, so 49) + nicotine sulphate (export only)
    # + 8 withdrawn + 18 refused registration + DDT + fenitrothion, plus the curated carbofuran, chlorpyrifos and
    # monocrotophos, which are on the official restricted list.
    assert len(BANNED_CHEMICALS) == 49 + 1 + 8 + 18 + 2 + 3


def test_no_restricted_only_chemical_is_in_the_banned_list_and_none_is_approved_where_banned():
    assert not set(RESTRICTED_USES) & set(BANNED_CHEMICALS)
    approved = " ".join(p["active_ingredient"].lower() for p in APPROVED_PESTICIDES)
    assert find_banned_chemicals(approved) == []
    assert agent_tools.find_banned_in_knowledge() == []


# ─── 2. Detection of the Added Chemicals ─────────────────────────────────────

def test_added_banned_chemicals_are_detected_in_english_hindi_and_marathi():
    assert keys("Spray Carbaryl 50 WP for the borer") == ["carbaryl"]
    assert keys("Sevin dust on okra") == ["carbaryl"]
    assert keys("ट्रायझोफॉसची फवारणी करा") == ["triazophos"]
    assert keys("मिथोमिल का छिड़काव") == ["methomyl"]
    assert keys("Use Paraquat dichloride 24 SL for weeds") == ["paraquat"]
    assert keys("Apply Lindane dust") == ["lindane"]


def test_name_inside_a_longer_banned_name_is_not_reported_twice():
    assert keys("Methyl parathion 2% dust") == ["methyl parathion"]
    assert keys("methyl-parathion dust") == ["methyl parathion"]
    assert keys("Methoxy Ethyl Mercury Chloride seed dressing") == ["memc"]
    assert keys("Emisan (Methoxy Ethyl Mercury Chloride)") == ["memc"]
    assert keys("Ethyl parathion is banned") == ["ethyl parathion"]
    assert keys("Parathion spray") == ["ethyl parathion"]


def test_both_names_are_reported_when_each_is_named_separately():
    assert keys("Can I use ethyl parathion or methyl parathion?") == ["methyl parathion", "ethyl parathion"]
    assert keys("methyl-parathion and ethyl-parathion") == ["methyl parathion", "ethyl parathion"]
    assert keys("MEMC and also Ethyl Mercury Chloride") == ["memc", "ethyl mercury chloride"]


def test_markdown_emphasis_and_spelling_variants_do_not_hide_a_banned_name():
    assert keys("Spray **Pho**rate 10G") == ["phorate"]
    assert keys("Use `Carbaryl` dust") == ["carbaryl"]
    for text in ("apply 2,4, 5-T", "2,4,5 T weedicide", "245T weedicide"):
        assert keys(text) == ["2,4,5-t"], text
    assert keys("use 2,4-D amine salt") == []


def test_registered_relatives_of_banned_chemicals_are_not_flagged():
    # Meptyldinocap (brand Karathane Gold) is a different fungicide from the banned dinocap.
    for text in ("Meptyldinocap 35.7% EC", "Karathane Gold 48 EC"):
        assert keys(text) == [], text
        assert treatment_advisor.check_chemical_safety(text).get("is_banned") is not True, text
    assert treatment_advisor.check_chemical_safety("Dinocap")["is_banned"] is True


def test_safety_check_fallback_ignores_generic_words():
    for word in ("Copper", "Calcium", "Ammonium", "Nickel", "Sodium", "Copper oxychloride", "Calcium nitrate"):
        assert treatment_advisor.check_chemical_safety(word).get("is_banned") is not True, word
    assert treatment_advisor.check_chemical_safety("monocroto")["is_banned"] is True
    assert treatment_advisor.check_chemical_safety("parathion")["is_banned"] is True
    assert treatment_advisor.check_chemical_safety("Triazophos 40 EC")["is_banned"] is True


# ─── 3. Crop / Use Restrictions ──────────────────────────────────────────────

def test_restricted_uses_are_found_with_the_official_wording():
    found = find_restricted_uses("Spray Mancozeb 75% WP or Quinalphos 25 EC")
    assert [c["key"] for c in found] == ["mancozeb", "quinalphos"]
    assert found[0]["restriction"] == "Mancozeb is banned for use on guava, jowar (sorghum) and tapioca."
    assert found[0]["notification_ref"] == "S.O. 4294(E) dated 3 October 2023"
    assert [c["key"] for c in find_restricted_uses("मॅन्कोझेबची फवारणी")] == ["mancozeb"]
    assert find_restricted_uses("Spray Imidacloprid 17.8 SL") == []


def test_guardrail_adds_restriction_as_information_and_ban_notice_only_for_banned():
    text, thought = te.orchestrator._validate_guardrails("Which fungicide for tomato?", "Spray Mancozeb 75% WP.")
    assert "Legal restriction on use (Government of India)" in text
    assert "Mancozeb is banned for use on guava, jowar (sorghum) and tapioca." in text
    assert "Safety notice — banned or restricted chemical" not in text and "Do not buy" not in text
    assert "not a recommendation to use the product" in text
    assert "Added the official use restriction for Mancozeb" in thought["detail"]

    text, thought = te.orchestrator._validate_guardrails("Can I use carbaryl and malathion on brinjal?", "No.")
    assert "Safety notice — banned or restricted chemical" in text and "**Carbaryl**" in text
    assert "Malathion is banned for use on sorghum" in text
    assert text.index("Safety notice") < text.index("Legal restriction on use")

    text, thought = te.orchestrator._validate_guardrails("How do I grow onion?", "Plant in rabi.")
    assert text == "Plant in rabi." and "No chemical with a recorded use restriction" in thought["detail"]
