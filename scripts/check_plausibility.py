"""Gate 4 - plausibility rules on the harmonized layer (rules: data_model/quality/plausibility_rules.csv).

Applies to any delivery, real or synthetic. Rules never change data: they report violations per rule with examples to
data/harmonized/_plausibility_report.json. Exit code 1 when any error-severity rule fails, 0 otherwise.

Usage: python scripts/check_plausibility.py      (run after scripts/harmonize.py)
"""
import csv, json, os, sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
H = Path(os.environ.get("CDF_HARMONIZED_DIR", ROOT / "data" / "harmonized"))  # override to check another copy
RULES = list(csv.DictReader((ROOT / "data_model/quality/plausibility_rules.csv").open(encoding="utf-8")))
OUT = H / "_plausibility_report.json"


def read(name):
    path = next((p for p in sorted(H.rglob(f"{name}.csv")) if "_quarantine" not in p.parts), None)   # never the quarantined copy
    return list(csv.DictReader(path.open(encoding="utf-8"))) if path else []


ts = lambda s: datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S") if s else None
num = lambda s: float(s) if s not in ("", None) else None
contacts, orders, items, events = read("contact"), read("salesforce_order"), read("salesforce_order_item"), read("clickstream_events")
as_of = max([r["as_of_date"] for r in contacts + orders + events if r.get("as_of_date")] or [date.today().isoformat()])
visits = defaultdict(list)
for e in events:
    visits[e["visit_id"]].append(e)
lines = defaultdict(list)
for li in items:
    lines[li["order_id"]].append(li)
created = {c["contact_id"]: ts(c["created_date"]) for c in contacts}
reduction = {o["order_id"] for o in orders if o.get("is_reduction_order") == "true"}     # returns and credits
by_id = {o["order_id"]: o for o in orders}
item_by_id = {li["order_item_id"]: li for li in items}


def pl01():
    bad = [("contact", c["contact_id"], c["created_date"]) for c in contacts if c["created_date"][:10] > as_of]
    bad += [("salesforce_order", o["order_id"], o["ordered_date"]) for o in orders if (o["ordered_date"] or "")[:10] > as_of]
    bad += [("clickstream_events", e["event_id"], e["event_ts"]) for e in events if e["event_ts"][:10] > as_of]
    bad += [("clickstream_events", e["event_id"], e["session_start_time"]) for e in events if (e["session_start_time"] or "")[:10] > as_of]
    return bad, len(contacts) + len(orders) + 2 * len(events)


def pl02():
    chk = [o for o in orders if o["bill_to_contact_id"] in created and o["ordered_date"]]
    return [(o["order_id"], o["ordered_date"], created[o["bill_to_contact_id"]].isoformat()) for o in chk
            if ts(o["ordered_date"]) < created[o["bill_to_contact_id"]]], len(chk)


def pl03():
    bad, n = [], 0
    for vid, evs in visits.items():
        evs = sorted(evs, key=lambda e: e["event_ts"])
        for i, e in enumerate(evs):
            if e["event_name"] == "purchase":
                n += 1
                if not any(x["event_name"] == "add_to_cart" for x in evs[:i]):
                    bad.append((vid, e["event_id"]))
    return bad, n


def pl04():
    web = {o["order_reference_number"]: o["order_id"] for o in orders if o["sales_channel"] == "web" and o.get("is_reduction_order") != "true"}
    bought = {e["event_transaction_id"] for e in events if e["event_name"] == "purchase" and e["event_transaction_id"]}
    bad = [("web order without purchase event", r) for r in web if r not in bought]
    bad += [("purchase event without web order", r) for r in bought if r not in web]
    return bad, len(web) + len(bought)


def pl05():
    return [(v, len(e)) for v, e in visits.items() if not 1 <= len(e) <= 30], len(visits)


def pl06():
    return [(e["visit_id"], e["event_id"]) for e in events if e["session_start_time"] and e["event_ts"] < e["session_start_time"]], len(events)


def pl07():
    return [(e["event_id"], e["event_engagement_time_msec"]) for e in events
            if (num(e["event_engagement_time_msec"]) or 0) > 30 * 60 * 1000], len(events)


def pl08():
    bad = []
    for o in orders:
        tot = sum(num(li["total_price"]) or 0 for li in lines[o["order_id"]])
        if abs(tot - (num(o["total_amount"]) or 0)) > 0.01:
            bad.append((o["order_id"], o["total_amount"], round(tot, 2)))
    return bad, len(orders)


def pl09():
    bad = []
    for li in items:
        want = (num(li["quantity"]) or 0) * (num(li["unit_price"]) or 0) - (num(li["discount_amount"]) or 0)
        if abs(want - (num(li["total_price"]) or 0)) > 0.01:
            bad.append((li["order_item_id"], li["total_price"], round(want, 2)))
    return bad, len(items)




def pl10():
    bad = [("order without lines", o["order_id"]) for o in orders if not lines[o["order_id"]]]
    for li in items:
        q = num(li["quantity"])
        sign_ok = q is not None and (q <= -1 if li["order_id"] in reduction else q >= 1)
        if not sign_ok or q != int(q):
            bad.append(("bad quantity", li["order_item_id"], li["quantity"]))
    return bad, len(orders) + len(items)


def pl11():
    ok = lambda o, t: (-500 <= t < 0) if o["order_id"] in reduction else (0 < t <= 500)
    return [(o["order_id"], o["total_amount"]) for o in orders if not ok(o, num(o["total_amount"]) or 0)], len(orders)


def pl14():
    bad = []
    for oid in reduction:
        o, orig = by_id[oid], by_id.get(by_id[oid].get("original_order_id"))
        if orig is None:
            bad.append((oid, "original order missing", by_id[oid].get("original_order_id")))
        elif orig["bill_to_contact_id"] != o["bill_to_contact_id"] or orig["ordered_date"] >= o["ordered_date"] or orig["order_id"] in reduction:
            bad.append((oid, "original order of another buyer, not earlier, or itself a reduction", orig["order_id"]))
    return bad, len(reduction)


def pl15():
    returned = defaultdict(float)
    for li in items:
        if li["order_id"] in reduction and li.get("original_order_item_id"):
            returned[li["original_order_item_id"]] += -(num(li["quantity"]) or 0)
    bad = [(oli, q, item_by_id[oli]["quantity"]) for oli, q in returned.items() if oli in item_by_id and q > (num(item_by_id[oli]["quantity"]) or 0)]
    return bad, len(returned)


def pl16():
    bad, n = [], 0
    for li in items:
        if li["order_id"] not in reduction:
            continue
        n += 1
        orig = item_by_id.get(li.get("original_order_item_id"))
        if orig is None or orig["product_id"] != li["product_id"] or orig["order_id"] != by_id[li["order_id"]].get("original_order_id"):
            bad.append((li["order_item_id"], li.get("original_order_item_id")))
    return bad, n


def pl12():
    a = date.fromisoformat(as_of)
    chk = [c for c in contacts if c["birth_date"]]
    age = lambda b: a.year - b.year - ((a.month, a.day) < (b.month, b.day))
    return [(c["contact_id"], c["birth_date"]) for c in chk if not 13 <= age(date.fromisoformat(c["birth_date"])) <= 110], len(chk)


def pl13():
    vals = [(c["contact_id"], col, c[col]) for c in contacts for col in ("phone", "mobile_phone", "home_phone", "other_phone") if c.get(col)]
    ok = lambda p: p.startswith("+") and p[1:].isdigit() and 8 <= len(p) - 1 <= 15
    return [v for v in vals if not ok(v[2])], len(vals)


products = {p["product_id"]: p for p in read("salesforce_product")}


def pl17():
    subs = [li for li in items if li.get("substituted_for")]
    bad = []
    for li in subs:
        a, b = products.get(li["substituted_for"]), products.get(li["product_id"])
        if a is None or b is None or a["product_id"] == b["product_id"] or a.get("family") != b.get("family") or li["order_id"] in reduction:
            bad.append((li["order_item_id"], li["substituted_for"], li["product_id"]))
    return bad, len(subs)


def pl18():
    enrolled = [c for c in contacts if c.get("loyalty_program") or c.get("loyalty_member") == "true"]
    bad = [(c["contact_id"], c.get("loyalty_program"), c.get("loyalty_status"), c.get("loyalty_tier")) for c in enrolled
           if not (c.get("loyalty_program") and c.get("loyalty_status") and c.get("loyalty_tier"))]
    return bad, len(enrolled)


def pl19():
    bad, n = [], 0
    for c in contacts:
        for vals, date_col in ((("declared_preferences", "preferred_category"), "preferences_updated_date"), (("life_stage",), "life_stage_updated_date"),
                               (("household_type", "household_size"), "household_updated_date"), (("preferred_channel",), "preferred_channel_updated_date")):
            if any(c.get(v) for v in vals):
                n += 1
                if not c.get(date_col):
                    bad.append((c["contact_id"], date_col))
    return bad, n


def pl20():
    rep = H / "_run_report.json"
    notes = json.loads(rep.read_text(encoding="utf-8")).get("load_notes", {}) if rep.exists() else {}
    bad = [(k, n) for k, n in notes.items() if k.startswith("value not in map")]
    return bad, len(json.loads((ROOT / "data_model/mappings/cpg_demo/value_maps.json").read_text())["maps"])   # value maps in force


cases = read("pega_service_request")
order_by_no = {o["order_number"]: o for o in orders}
skus = {p["sku"] for p in read("salesforce_product")}


def pl21():
    done = [c for c in cases if c["service_request_resolved_on"]]
    return [(c["service_request_id"], c["service_request_created_on"], c["service_request_resolved_on"]) for c in done
            if c["service_request_resolved_on"] < c["service_request_created_on"]], len(done)


def pl22():
    bad = []
    for c in cases:
        resolved = c["status"] in ("resolved", "withdrawn")              # closed, with or without the consumer's reply
        if resolved != bool(c["service_request_resolved_on"]) or resolved != bool(c["resolution"]) \
                or (c["status"] == "withdrawn" and c["resolution"] != "none"):
            bad.append((c["service_request_id"], c["status"], c["service_request_resolved_on"], c["resolution"]))
    return bad, len(cases)


def pl23():
    ref = [c for c in cases if c["order_reference"]]
    return [(c["service_request_id"], c["order_reference"]) for c in ref if c["order_reference"] not in order_by_no], len(ref)


def pl24():
    ref = [c for c in cases if c["product_sku"]]
    return [(c["service_request_id"], c["product_sku"]) for c in ref if c["product_sku"] not in skus], len(ref)


def pl25():
    ref = [c for c in cases if c["order_reference"] in order_by_no]
    return [(c["service_request_id"], c["order_reference"]) for c in ref
            if c["service_request_created_on"] < (order_by_no[c["order_reference"]]["ordered_date"] or "")], len(ref)


def pl26():
    care_credits = [o for o in orders if o.get("is_reduction_order") == "true" and o["sales_channel"] == "customer_care"
                    and o.get("type") == "Credit Order" and o.get("return_reason") != "out_of_stock"]
    opened = defaultdict(list)
    for c in cases:
        if c["case_type"] == "complaint" and c["order_reference"]:
            opened[c["order_reference"]].append(c["service_request_created_on"])
    bad = []
    for o in care_credits:
        orig = by_id.get(o.get("original_order_id"))
        if not orig or not any(t <= o["ordered_date"] for t in opened.get(orig["order_number"], [])):
            bad.append((o["order_id"], orig["order_number"] if orig else None))
    return bad, len(care_credits)


def pl27():
    by = {c["service_request_id"]: c for c in cases}
    kids = [c for c in cases if c["parent_service_request_id"]]
    return [(c["service_request_id"], c["parent_service_request_id"]) for c in kids
            if c["parent_service_request_id"] not in by or by[c["parent_service_request_id"]]["service_request_created_on"] >= c["service_request_created_on"]], len(kids)


def pl28():
    """A reopened case: opened <= first resolved < last reopened, and resolved again after the reopen (or open again)."""
    re_ = [c for c in cases if int(c["service_request_reopen_count"] or 0) > 0]
    return [(c["service_request_id"], c["service_request_first_resolved_on"], c["service_request_last_reopened_on"], c["service_request_resolved_on"])
            for c in re_ if not (c["service_request_created_on"] <= c["service_request_first_resolved_on"] < c["service_request_last_reopened_on"])
            or (c["service_request_resolved_on"] and c["service_request_resolved_on"] <= c["service_request_last_reopened_on"])
            or (not c["service_request_resolved_on"] and c["status"] != "open")], len(re_)


def pl29():
    """A case never reopened carries no reopen dates; only a resolved complaint is reopened."""
    return [(c["service_request_id"], c["service_request_reopen_count"], c["case_type"]) for c in cases
            if (int(c["service_request_reopen_count"] or 0) == 0) != (not c["service_request_first_resolved_on"] and not c["service_request_last_reopened_on"])
            or (int(c["service_request_reopen_count"] or 0) > 0 and c["case_type"] != "complaint")], len(cases)


trends = read("google_trends")
series = defaultdict(list)
for r in trends:
    series[(r["keyword"], r["market_code"])].append(r)


def pl30():
    """Interest index, momentum score are 0-100; each series peaks at 100 once (Google scales a series to its own peak)."""
    bad = [(r["keyword"], r["market_code"], r["month"]) for r in trends
           if not (0 <= int(r["search_volume_index"]) <= 100 and 0 <= int(r["trend_score"]) <= 100)]
    bad += [(k, m, "peak") for (k, m), rs in series.items() if sum(int(r["search_volume_index"]) == 100 for r in rs) != 1]
    return bad, len(trends)


def pl31():
    """Every series covers its months without a gap."""
    bad = []
    for (k, m), rs in series.items():
        ms = sorted(r["month"] for r in rs)
        n = lambda s: int(s[:4]) * 12 + int(s[5:7])
        if n(ms[-1]) - n(ms[0]) + 1 != len(ms):
            bad.append((k, m, ms[0], ms[-1], len(ms)))
    return bad, len(series)


def pl32():
    """Only the latest month of the extract is partial."""
    last = max((r["month"] for r in trends), default="")
    return [(r["keyword"], r["market_code"], r["month"]) for r in trends if (r["is_partial"] == "true") != (r["month"] == last)], len(trends)


def pl33():
    """Every keyword of the theme map is tracked in every market of the extract."""
    kmap = [r["keyword"] for r in csv.DictReader((ROOT / "data_model/signal_model/keyword_theme_map.csv").open(encoding="utf-8")) if r["is_active"] == "true"]
    markets = sorted({r["market_code"] for r in trends})
    return [(k, m) for k in kmap for m in markets if (k, m) not in series], len(kmap) * len(markets)


posts = {r["social_post_id"]: r for r in read("social_interactions")}


def pl34():
    """A post id is unique; a post is ingested after it was published."""
    rows = read("social_interactions")
    bad = [(r["social_post_id"], "duplicate") for r in rows if sum(x["social_post_id"] == r["social_post_id"] for x in rows) > 1]
    bad += [(r["social_post_id"], r["created_at"], r["ingested_at"]) for r in rows if r["ingested_at"] < r["created_at"]]
    return bad, len(rows)


def pl35():
    """A web visit from social names an existing Sprinklr post, on the same platform, published before the visit."""
    refs = [e for e in events if e.get("event_social_post_id")]
    bad = [(e["visit_id"], e["event_social_post_id"]) for e in refs if e["event_social_post_id"] not in posts
           or posts[e["event_social_post_id"]]["platform"] != e.get("event_social_platform")
           or posts[e["event_social_post_id"]]["created_at"] >= e["event_ts"]]
    return bad, len(refs)


def pl36():
    """Owned content is written by the brand; earned mentions by consumers or influencers."""
    return [(r["social_post_id"], r["post_type"], r["perspective"]) for r in posts.values()
            if (r["post_type"] == "Owned Content") != (r["perspective"] == "Brand")], len(posts)


CHECKS = {f"PL{i:02d}": f for i, f in enumerate([pl01, pl02, pl03, pl04, pl05, pl06, pl07, pl08, pl09, pl10, pl11, pl12, pl13, pl14, pl15, pl16, pl17, pl18, pl19, pl20,
                                                 pl21, pl22, pl23, pl24, pl25, pl26, pl27, pl28, pl29, pl30, pl31, pl32, pl33, pl34, pl35, pl36], 1)}

if __name__ == "__main__":
    results, errors = [], 0
    for r in RULES:
        bad, n = CHECKS[r["rule_id"]]()
        status = "pass" if not bad else ("fail" if r["severity"] == "error" else "warn")
        errors += status == "fail"
        results.append({**r, "checked": n, "violations": len(bad), "status": status, "examples": [list(map(str, b)) for b in bad[:5]]})
        print(f"{r['rule_id']} {r['severity']:7} {status:4} checked={n:5} violations={len(bad):4}  {r['rule']}")
    OUT.write_text(json.dumps({"as_of_date": as_of, "rules": results}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{sum(x['status'] == 'pass' for x in results)}/{len(results)} rules pass; {errors} error rule(s) failed -> {OUT}")
    sys.exit(1 if errors else 0)
