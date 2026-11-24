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
    path = next(H.rglob(f"{name}.csv"), None)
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
    web = {o["order_reference_number"]: o["order_id"] for o in orders if o["sales_channel"] == "web"}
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
    bad += [("bad quantity", li["order_item_id"], li["quantity"]) for li in items
            if num(li["quantity"]) is None or num(li["quantity"]) < 1 or num(li["quantity"]) != int(num(li["quantity"]))]
    return bad, len(orders) + len(items)


def pl11():
    return [(o["order_id"], o["total_amount"]) for o in orders if not 0 < (num(o["total_amount"]) or 0) <= 500], len(orders)


def pl12():
    a = date.fromisoformat(as_of)
    chk = [c for c in contacts if c["birth_date"]]
    age = lambda b: a.year - b.year - ((a.month, a.day) < (b.month, b.day))
    return [(c["contact_id"], c["birth_date"]) for c in chk if not 13 <= age(date.fromisoformat(c["birth_date"])) <= 110], len(chk)


def pl13():
    vals = [(c["contact_id"], col, c[col]) for c in contacts for col in ("phone", "mobile_phone", "home_phone", "other_phone") if c.get(col)]
    ok = lambda p: p.startswith("+") and p[1:].isdigit() and 8 <= len(p) - 1 <= 15
    return [v for v in vals if not ok(v[2])], len(vals)


CHECKS = {f"PL{i:02d}": f for i, f in enumerate([pl01, pl02, pl03, pl04, pl05, pl06, pl07, pl08, pl09, pl10, pl11, pl12, pl13], 1)}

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
