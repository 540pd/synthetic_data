"""Identity stage: harmonized -> identity_link, customer_identity_map, customer_registry (curated customer domain).

Runs right after harmonize (and its plausibility gate), BEFORE the curated domain, so every curated table can carry the
resolved customer_id (scripts/build_curated_domain.py looks it up in customer_identity_map).
1. Collects identifiers from the harmonized tables with the identity mappings in data_model/mappings/<client>/identity/
   (Contact id, email, phone, User id and username, order buyer and web transaction id, browser, web user, device):
   one identity_link row per identifier per observing source object.
2. Anchors are the harmonized Contacts that are not deleted (one known customer per Contact); a browser that never links
   to a Contact anchors an anonymous customer.
3. Resolves (rules: data_model/domain_model/customer/entities.json -> customer_identity_map.resolution_rules), fills the
   resolution columns of identity_link and writes customer_identity_map and customer_registry. identity_link is the
   stage's working data: data/curated/_identity/identity_link.csv (audit, debugging; not published, not in Athena).
Rows that break their schema go to data/curated/_quarantine/identity/. Deterministic output.

Usage: python scripts/build_identity.py [--client cpg_demo]      (after scripts/harmonize.py)
"""
import argparse, json, uuid
from collections import defaultdict
from pathlib import Path

from harmonize import write_valid_and_quarantine
from mapping_engine import load_harmonized, run

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "curated"
QUARANTINE = "identity"          # own quarantine folder: each stage clears only its own
NAMESPACE = uuid.UUID("6f1d3c2a-8b4e-5a7f-9c0d-2e4b6a8c0f13")  # fixed for this CDP: never change it
HOP, FLOOR = 0.95, 0.8


def customer_id(client, ns, value):
    return "cus_" + uuid.uuid5(NAMESPACE, f"{client}|{ns}|{value}").hex


def resolve(client, links, individuals):
    """Identity resolution over identity_link observations. Returns (identity map rows, registry rows, key -> result)."""
    nodes = {}
    for r in links:
        k = (r["id_namespace"], r["id_value"])
        n = nodes.setdefault(k, {"id_type": r["id_type"], "sources": set(), "count": 0, "first": None, "as_of": None, "via": set()})
        n["sources"].add(f"{r['source_system']}:{r['source_object']}")
        n["count"] += 1
        n["first"] = min(x for x in (n["first"], r["first_seen_at"]) if x) if (n["first"] or r["first_seen_at"]) else None
        n["as_of"] = max(x for x in (n["as_of"], r["as_of_date"]) if x)
        if r["linked_via"]:
            n["via"].add(r["linked_via"])
    anchors = {i["source_record_id"] for i in individuals if i["source_object"] == "Contact" and not i["is_deleted"]}

    def parse(ref):
        ns, _, v = ref.partition(":")
        return ns, v

    def follow(key, seen=()):
        """Walk linked_via refs until a Contact anchor (or a dead end). Returns (terminal key, path, hops)."""
        if key[0] == "salesforce.contact_id" and key[1] in anchors:
            return key, [key], 0
        best = (key, [key], 0)
        for ref in sorted(nodes.get(key, {}).get("via", ())):
            nxt = parse(ref)
            if nxt in seen or nxt == key:
                continue
            t, path, hops = follow(nxt, seen + (key,))
            if t[0] == "salesforce.contact_id" and t[1] in anchors:
                return t, [key] + path, hops + 1
            if len(path) + 1 > len(best[1]):
                best = (t, [key] + path, hops + 1)
        return best

    result = {}
    for key in sorted(nodes):
        ns, v = key
        if ns.startswith("social."):
            result[key] = (None, "blocked_by_policy", False, "blocked_by_policy", None, None)
            continue
        if ns == "salesforce.contact_id" and v in anchors:
            result[key] = (customer_id(client, ns, v), "resolved", True, "anchor", 1.0, f"{ns}:{v}")
            continue
        term, path, hops = follow(key)
        trail = " > ".join(f"{a}:{b}" for a, b in path)
        if term[0] == "salesforce.contact_id" and term[1] in anchors:
            rule = ("exact_email" if ns == "email" and hops <= 1 else "exact_phone" if ns == "phone" and hops <= 1 else "via_linked_record") \
                if not (ns == "salesforce.contact_id") else "exact_key"     # exact only when seen on the Contact itself
            conf = 1.0 if rule in ("exact_email", "exact_phone", "exact_key") else max(FLOOR, round(HOP ** hops, 4))
            result[key] = (customer_id(client, *term), "resolved", False, rule, conf, trail)
        elif term[0] == "web.ga_client_id":  # browser never linked to a Contact: anonymous customer anchored on it
            cid = customer_id(client, *term)
            result[key] = ((cid, "anonymous_anchor", True, "anchor", 1.0, trail) if term == key
                           else (cid, "resolved", False, "via_linked_record", max(FLOOR, round(HOP ** hops, 4)), trail))
        else:
            result[key] = (None, "unresolved", False, "unresolved", None, trail if hops else None)

    imap = []
    for key in sorted(nodes):
        n, (cid, status, is_anchor, rule, conf, trail) = nodes[key], result[key]
        imap.append({"id_namespace": key[0], "id_value": key[1], "id_type": n["id_type"], "customer_id": cid,
                     "resolution_status": status, "is_anchor": is_anchor, "match_rule": rule, "match_confidence": conf,
                     "resolution_path": trail, "observed_in": ";".join(sorted(n["sources"])), "observation_count": n["count"],
                     "first_seen_at": n["first"], "as_of_date": n["as_of"]})
    by_cust = defaultdict(list)
    for r in imap:
        if r["customer_id"]:
            by_cust[r["customer_id"]].append(r)
    registry = []
    for cid in sorted(by_cust):
        rows = by_cust[cid]
        anchor = next(r for r in rows if r["is_anchor"])
        registry.append({"customer_id": cid, "customer_type": "known" if anchor["id_namespace"] == "salesforce.contact_id" else "anonymous",
                         "anchor_namespace": anchor["id_namespace"], "anchor_value": anchor["id_value"], "identifier_count": len(rows),
                         "has_web_login": any(r["id_namespace"] == "salesforce.user_id" for r in rows),
                         "browser_count": sum(r["id_namespace"] == "web.ga_client_id" for r in rows),
                         "first_seen_at": min((r["first_seen_at"] for r in rows if r["first_seen_at"]), default=None),
                         "as_of_date": max(r["as_of_date"] for r in rows)})
    return imap, registry, result


def anchors_from_harmonized():
    """The Contacts that can anchor a customer, read from harmonized contact (curated individual is built later)."""
    schema = json.loads((ROOT / "data_model/data_schema/harmonized/consumer/user_management/salesforce/user_directory/contact.schema.json").read_text())
    _, recs, _ = load_harmonized(schema)
    return [{"source_object": "Contact", "source_record_id": r["contact_id"], "is_deleted": bool(r.get("is_deleted"))} for r in recs]


def path_for(ent):
    """identity_link is the stage's working data (data/curated/_identity/); the map and registry are published curated tables."""
    return OUT / "_identity" / f"{ent}.csv" if ent == "identity_link" else OUT / "customer" / f"{ent}.csv"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", default="cpg_demo")
    a = ap.parse_args()
    produced, schemas, domains, log, report = run(a.client, "identity")
    print("\n".join(log) + "\n")
    imap, registry, result = resolve(a.client, produced["identity_link"], anchors_from_harmonized())
    for r in produced["identity_link"]:  # resolution columns of each observation
        cid, _, is_anchor, rule, conf, _ = result[(r["id_namespace"], r["id_value"])]
        r.update({"customer_id": cid, "is_anchor": is_anchor, "match_rule": rule, "match_confidence": conf})
    for ent, rows in (("customer_identity_map", imap), ("customer_registry", registry)):
        produced[ent] = rows
        schemas[ent] = json.loads((ROOT / "data_model/data_schema/curated/customer" / f"{ent}.schema.json").read_text())
        domains[ent] = "customer"
    summary = write_valid_and_quarantine(produced, schemas, path_for, OUT / "_quarantine" / QUARANTINE)
    for ent in sorted(summary):
        s = summary[ent]
        print(f"identity   {ent:22} rows={s['rows']:5} quarantined={s['quarantined']:3}")
    status = defaultdict(int)
    for r in imap:
        status[r["resolution_status"]] += 1
    print(f"\nidentity: {len(imap)} identifiers -> {dict(status)}; customers: "
          f"{sum(r['customer_type'] == 'known' for r in registry)} known, {sum(r['customer_type'] == 'anonymous' for r in registry)} anonymous")
    (OUT / "_identity_run_report.json").write_text(json.dumps({"client": a.client, "stage": "identity", "tables": summary,
                                                                "identity_status": dict(status), "load_notes": dict(report)},
                                                               indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
