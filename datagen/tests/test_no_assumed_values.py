"""The engine never guesses a value: unknown categorical values are reported (and stop the run), and phone numbers
are converted with the row's own country or not at all."""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import mapping_engine as me  # noqa: E402

MAPS = {"order_status": {"Activated": "placed", "Fulfilled": "fulfilled"}, "country_name_to_iso2": {"United States": "US", "Canada": "CA"}}


def run(v, t, defaults=None, rec=None):
    me.issues.clear()
    ctx = {"maps": MAPS, "defaults": defaults or {}, "_rec": rec}
    return me.transform(v, t, ctx), Counter(me.issues)


def test_unknown_value_is_not_replaced_but_reported():
    assert run("Fulfilled", {"map": "order_status"})[0] == "fulfilled"
    v, issues = run("On Hold", {"map": "order_status"})
    assert v is None and issues["value not in map order_status: 'On Hold'"] == 1


def test_no_value_map_has_a_default():
    import json
    maps = json.loads((Path(me.ROOT) / "data_model/mappings/cpg_demo/value_maps.json").read_text())["maps"]
    assert not [m for m, v in maps.items() if "_default" in v]


def test_phone_uses_the_rows_country():
    d = {"e164_country_from": "MailingCountryCode"}
    assert run("212-555-0904", "e164", d, {"MailingCountryCode": "US"})[0] == "+12125550904"
    assert run("020 7946 0958", "e164", d, {"MailingCountryCode": "GB"})[0] == "+442079460958"
    assert run("+44 20 7946 0958", "e164", d, {})[0] == "+442079460958"           # already international
    assert run("212-555-0904", "e164", {"e164_country_from": "country"}, {"country": "United States"})[0] == "+12125550904"
    v, issues = run("212-555-0904", "e164", d, {"MailingCountryCode": ""})          # no country: not guessed
    assert v is None and issues["phone without a known country: not converted to E.164"] == 1


def test_curated_stage_stops_on_an_unmapped_value():
    src = (Path(me.ROOT) / "scripts/build_curated_domain.py").read_text()
    assert 'raise SystemExit(f"raw values not in their value map' in src
