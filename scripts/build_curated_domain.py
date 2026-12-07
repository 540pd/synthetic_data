"""Build the curated DOMAIN layer: harmonized source tables -> customer / engagement / commerce domain entities.

Runs after the identity stage (scripts/build_identity.py), which has already written identity_link,
customer_identity_map and customer_registry.
1. Applies the harmonized -> domain mappings in data_model/mappings/<client>/curated/ (engine: scripts/mapping_engine.py):
   sources are split / combined into the domain model (data_model/domain_model/), one file per entity:
   data/curated/<domain>/<entity>.csv (all sources together; lineage columns say where each row came from).
2. Stamps customer_id and identity_match_rule on every customer-level entity: the first rule of the entity's
   customer_resolution (entities.json) whose identifier resolves in customer_identity_map wins; children (order lines,
   events) take their parent's. Recomputed every run.
3. Web visits and events also get identity_level / identity_basis / identity_confidence: how strongly
   each one is tied to its customer (authenticated, cookie_stitched, device_stitched, anonymous, unresolved).
Rows that break their schema go to data/curated/_quarantine/domain/<entity>.csv with a _reason. Deterministic output.

Usage: python scripts/build_curated_domain.py [--client cpg_demo]      (run after scripts/build_identity.py)
"""
import argparse, csv, json
from collections import Counter
from pathlib import Path

from harmonize import write_valid_and_quarantine
from mapping_engine import run

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "curated"
QUARANTINE = "domain"            # own quarantine folder: each stage clears only its own
DOMAINS = ("customer", "engagement", "commerce")


def resolved_identifiers():
    """(id_namespace, id_value) -> (customer_id, match_rule) from the identity stage's customer_identity_map."""
    with (OUT / "customer" / "customer_identity_map.csv").open(encoding="utf-8", newline="") as f:
        return {(r["id_namespace"], r["id_value"]): (r["customer_id"], r["match_rule"]) for r in csv.DictReader(f) if r["customer_id"]}


def read_identity(table):
    """A table written by the identity stage (customer_identity_map / customer_registry) as a list of dicts."""
    with (OUT / "customer" / f"{table}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def entity_rules():
    out = {}
    for dom in DOMAINS:
        for ent, spec in json.loads((ROOT / "data_model/domain_model" / dom / "entities.json").read_text())["entities"].items():
            if "customer_resolution" in spec:
                out[ent] = spec["customer_resolution"]
    return out


def stamp(produced, schemas, resolved):
    """customer_id + identity_match_rule on every customer-level row: the first customer_resolution rule that resolves.
    Rules: {"ref": col} = an identity reference '<namespace>:<value>'; {"id": [namespace, col]}; {"parent": [entity, key]}."""
    rules = entity_rules()
    done = {}
    for ent in sorted(rules, key=lambda e: any("parent" in r for r in rules[e])):      # parents before children
        keyed, key_col = {}, (schemas[ent].get("x-primary-key") or schemas[ent]["primary_key"])[0]   # repo or notebook schema
        for row in produced.get(ent, []):
            hit = (None, None)
            for rule in rules[ent]:
                if "ref" in rule and row.get(rule["ref"]):
                    hit = resolved.get(tuple(str(row[rule["ref"]]).split(":", 1)), hit)
                elif "id" in rule and row.get(rule["id"][1]):
                    hit = resolved.get((rule["id"][0], str(row[rule["id"][1]])), hit)
                elif "parent" in rule and row.get(rule["parent"][1]):
                    hit = done.get(rule["parent"][0], {}).get(row[rule["parent"][1]], hit)
                if hit[0]:
                    break
            row["customer_id"], row["identity_match_rule"] = hit
            keyed[row.get(key_col)] = hit
        done[ent] = keyed
    return {ent: (sum(bool(r["customer_id"]) for r in produced.get(ent, [])), len(produced.get(ent, []))) for ent in rules}

IDENTITY_LEVELS = ("authenticated", "cookie_stitched", "device_stitched", "anonymous", "unresolved")   # strongest first


def identity_levels(produced, identity_map, registry):
    """identity_level, identity_basis, identity_confidence on digital_session and digital_event.

    How strongly a visit / event is tied to its customer, first rule that applies:
      authenticated    the row's login_ref resolves to the row's customer (logged in)
      cookie_stitched  no login, but browser_ref resolves to a known customer (the browser logged in on another visit)
      device_stitched  no login, no cookie link, but device_ref resolves to a known customer
      anonymous        the customer is anonymous (a browser never linked to a person)
      unresolved       no customer_id
    identity_basis = the ref column that made the link; identity_confidence = its match_confidence in customer_identity_map.
    A visit takes the strongest level of itself and its events (a login later in the visit makes it authenticated).
    """
    known = {r["customer_id"] for r in registry if r["customer_type"] == "known"}
    ident = {(r["id_namespace"], r["id_value"]): (r["customer_id"], r["match_confidence"])
             for r in identity_map if r["customer_id"]}

    def lookup(ref):
        if not ref:
            return None, None
        cust, conf = ident.get(tuple(str(ref).split(":", 1)), (None, None))
        return cust, (float(conf) if conf not in (None, "") else None)

    def level(row):
        cust = row.get("customer_id")
        if not cust:
            return {"identity_level": "unresolved", "identity_basis": None, "identity_confidence": None}
        if cust not in known:
            return {"identity_level": "anonymous", "identity_basis": "browser_ref", "identity_confidence": None}
        for basis, name in (("login_ref", "authenticated"), ("browser_ref", "cookie_stitched"), ("device_ref", "device_stitched")):
            ref_cust, conf = lookup(row.get(basis))
            if ref_cust == cust:
                return {"identity_level": name, "identity_basis": basis, "identity_confidence": conf}
        return None                                     # tied only through its visit: takes the visit's level

    sessions = {r["session_id"]: r for r in produced.get("digital_session", [])}
    for row in sessions.values():
        row.update(level(row) or level({**row, "customer_id": None}))
    rank = {name: i for i, name in enumerate(IDENTITY_LEVELS)}
    for row in produced.get("digital_event", []):
        own = level(row)
        visit = sessions.get(row.get("session_id"))
        if own is None:
            own = {k: visit[k] for k in ("identity_level", "identity_basis", "identity_confidence")} if visit else \
                level({**row, "customer_id": None})
        row.update(own)
        if visit and rank[own["identity_level"]] < rank[visit["identity_level"]] and visit.get("customer_id") == row.get("customer_id"):
            visit.update(own)                           # e.g. a login later in the visit
    counts = Counter((ent, r["identity_level"]) for ent in ("digital_session", "digital_event") for r in produced.get(ent, []))
    return dict(sorted(counts.items()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", default="cpg_demo")
    a = ap.parse_args()
    produced, schemas, domains, log, report = run(a.client, "curated")
    print("\n".join(log) + "\n")
    unmapped = {k: v for k, v in report.items() if k.startswith("value not in map")}
    if unmapped:                 # a raw value no value map knows: never guessed, the run stops (add it to value_maps)
        raise SystemExit(f"raw values not in their value map: {unmapped}")
    stamped = stamp(produced, schemas, resolved_identifiers())
    levels = identity_levels(produced, read_identity("customer_identity_map"), read_identity("customer_registry"))
    summary = write_valid_and_quarantine(produced, schemas, lambda e: OUT / domains[e] / f"{e}.csv", OUT / "_quarantine" / QUARANTINE)
    for ent in sorted(summary, key=lambda e: (domains[e], e)):
        s = summary[ent]
        print(f"{domains[ent]:10} {ent:22} rows={s['rows']:5} quarantined={s['quarantined']:3}")
    print("\ncustomer_id stamped: " + ", ".join(f"{e} {n}/{t}" for e, (n, t) in sorted(stamped.items())))
    print("identity level: " + ", ".join(f"{e} {lvl} {n}" for (e, lvl), n in levels.items()))
    (OUT / "_run_report.json").write_text(json.dumps({"client": a.client, "stage": "curated_domain", "tables": summary,
                                                       "customer_id_stamped": {e: {"resolved": n, "rows": t} for e, (n, t) in stamped.items()},
                                                       "load_notes": dict(report)}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
