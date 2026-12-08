"""Use-case scenarios from the data: for every Hidden Signal, real customers of the reference build, what they did, what the
pipeline found and what it concluded. Writes docs/reference/generated/use_case_scenarios.md (regenerate after every build; nothing is typed by hand).

For each use case: the profile's story (its spec), one example customer of the positive profile with the indicators behind the
use case's evidence (baseline May-Jul vs window Aug-Oct), every evidence item with what was observed, the status, need state and
audience; then the look-alike (control or ambiguous profile) and why it reads differently. Controls with no use case follow.
Reads data/ (golden, curated signals, seed manifest) and data_model/signal_model catalogues; changes nothing.

Usage: python scripts/build_use_case_scenarios.py
"""
import csv
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/reference/generated/use_case_scenarios.md"
rd = lambda p: list(csv.DictReader((ROOT / p).open(encoding="utf-8")))

uc_cat = {r["use_case"]: r for r in rd("data_model/signal_model/use_case_catalog.csv")}
ev_cat = defaultdict(list)
for e in rd("data_model/signal_model/hs_evidence_catalog.csv"):
    ev_cat[e["use_case"]].append(e)
ind_cat = {r["indicator_code"]: r for r in rd("data_model/signal_model/indicator_catalog.csv")}
imap = {(r["id_namespace"], r["id_value"]): r["customer_id"] for r in rd("data/curated/customer/customer_identity_map.csv")}
seed = rd("data/seed/seed_manifest.csv")
ns = {"Contact": "salesforce.contact_id", "Browser": "web.ga_client_id"}
users = defaultdict(list)                                     # profile -> [(user no, customer id, contact / browser id, persona)]
for s in seed:
    cust = imap.get((ns.get(s["source_object"], ""), s["source_id"]))
    if cust:
        users[s["profile_id"]].append((int(s["profile_user"]), cust, s["source_id"], s["seed_persona"]))
c360 = {r["customer_id"]: r for r in rd("data/golden/customer_360.csv")}
need = {r["customer_id"]: r for r in rd("data/golden/customer_need_state.csv")}
aud = defaultdict(list)
for a in rd("data/golden/customer_audience.csv"):
    aud[a["customer_id"]].append(a)
ev = defaultdict(dict)
for e in rd("data/curated/signals/hs_customer_evidence.csv"):
    ev[e["customer_id"]][e["evidence_code"]] = e
chg = {(r["customer_id"], r["indicator_code"]): r for r in rd("data/curated/signals/customer_signal_change.csv")}
specs = {}
for f in sorted((ROOT / "datagen/specs").glob("P*.yaml")):
    text = f.read_text(encoding="utf-8")
    head = []
    for l in text.splitlines()[1:]:                          # the spec's header comment: the lines after the title, before the first key
        if not l.startswith("#"):
            break
        head.append(l.lstrip("# ").strip())
    story = " ".join(head).strip()
    specs[f.name[:3]] = (yaml.safe_load(text), story, text)       # the text: which use cases a control is built to resemble
PROFILES = {pid: (s["name"], s["use_case"], s["role"]) for pid, (s, _, _) in specs.items()}


def reads_as(uc):
    """The profile(s) built to read as the use case: the positive one, else the profile that reaches supported (e.g. HS05)."""
    own = [p for p, (_, puc, _) in PROFILES.items() if puc == uc]
    pos = [p for p in own if PROFILES[p][2] == "positive"]
    return pos or [p for p in own if status_mix(p, uc).get("supported", 0) > len(users[p]) / 2]


def look_alikes(uc):
    """Profiles built to resemble the use case but not to read as it: its own controls, and no-use-case controls whose spec names it."""
    own = [p for p, (_, puc, _) in PROFILES.items() if puc == uc and p not in reads_as(uc)]
    ctl = [p for p, (_, puc, _) in PROFILES.items() if puc == "none"
           and (uc in specs[p][2] or uc.lower() + "_" in str((specs[p][0].get("expect", {}).get("golden") or {}).get("audience", "")))]
    return own + ctl
AS_OF = next(iter(need.values()))["as_of_date"] if need else ""

yes = lambda e: {"true": "yes", "false": "no", "": "unknown"}.get(e["supports"], e["supports"]) if e else "-"


def status_mix(pid, uc):
    col = f"{uc.lower()}_status"
    return Counter(c360[c][col] for _, c, _, _ in users[pid] if col in c360[c])


def fmt(v):
    try:
        x = float(v)
        return f"{x:g}"
    except (TypeError, ValueError):
        return v or "-"


def customer_block(pid, uc, lines, title):
    no, cust, sid, persona = sorted(users[pid])[0]
    r, nd = c360[cust], need.get(cust, {})
    name, _, role = PROFILES[pid]
    lines += [f"#### {title}: {pid} {name} ({role.replace('_', ' ')}), user {no}", "",
              f"- **Customer:** `{cust}` (source {sid}; persona {persona.replace('_', ' ')}; {r['customer_type']} customer, market {r['country_code'] or '-'}, "
              f"top category {r['top_category'] or '-'}, {r['orders_window'] or 0} orders and {r['visits_window'] or 0} visits in the window)"]
    # indicators behind this use case's evidence, where the customer did something
    codes = []
    for e in ev_cat[uc]:
        codes += [c for c in e["indicators"].split(";") if c and c not in codes]
    rows = []
    for c in codes:
        s = chg.get((cust, c))
        if s and (float(s["baseline_value"] or 0) or float(s["window_value"] or 0)):
            rows.append(f"| {ind_cat.get(c, {}).get('description', c)} (`{c}`) | {fmt(s['baseline_value'])} | {fmt(s['window_value'])} | {s['direction']} |")
    if rows:
        lines += ["", "| Behaviour | Baseline (May–Jul) | Window (Aug–Oct) | Direction |", "| --- | --- | --- | --- |"] + rows
    lines += ["", "| Evidence | Source | Strength | Observed | Fired |", "| --- | --- | --- | --- | --- |"]
    for e in ev_cat[uc]:
        x = ev[cust].get(e["evidence_code"])
        kind = ("counter" if e["is_counter_evidence"] == "true" else e["strength"])
        obs = (x["observed_value"] if x else "").replace("|", "/")
        obs = obs if len(obs) <= 110 else obs[:107] + "..."
        lines.append(f"| {e['evidence_code']} | {e['evidence_source']} | {kind} | {obs} | **{yes(x)}** |" if x and x["supports"] == "true"
                     else f"| {e['evidence_code']} | {e['evidence_source']} | {kind} | {obs} | {yes(x)} |")
    fired = [e for e in ev_cat[uc] if (ev[cust].get(e["evidence_code"]) or {}).get("supports") == "true"]
    sig = [e["brief_requirement"] for e in fired if e["is_counter_evidence"] == "false"]
    ctr = [e["brief_requirement"] for e in fired if e["is_counter_evidence"] == "true"]
    label = "Hidden signal in the data" if title == "Example" else "What looks like the signal"
    lines += ["", f"- **{label}:** {'; '.join(sig) if sig else 'none of the evidence fired'}."]
    if ctr:
        lines.append(f"- **Why it reads differently:** {'; '.join(ctr)} (counter evidence).")
    st = r.get(f"{uc.lower()}_status", "")
    members = [a for a in aud.get(cust, []) if a["use_case"] == uc]
    au = (f"member of **{members[0]['audience_name']}** (`{members[0]['audience_id']}`), "
          + ("activatable" if members[0]["is_activatable"] == "true" else f"held back ({members[0]['suppression_reason']})")
          + f", channels {members[0]['eligible_channels'] or 'none'}") if members else "not in the use case's audience"
    lines += [f"- **Result:** {uc} status **{st}**; need state {nd.get('primary_use_case') or 'none'} ({nd.get('primary_status') or '-'}, "
                  f"confidence {nd.get('confidence') or '-'}{', alternative ' + nd['alternative_use_case'] if nd.get('alternative_use_case') else ''}); {au}.",
              f"- **Across the profile's {len(users[pid])} customers:** " + ", ".join(f"{k} {v}" for k, v in status_mix(pid, uc).most_common()) + "."]


lines = ["# Use-case scenarios in the data", "",
         f"Generated from the reference build (as of {AS_OF}) by `scripts/build_use_case_scenarios.py`; regenerate after every build. "
         "Each Hidden Signal is shown with a real customer of the data: what they did in the baseline (May–Jul 2026) and the window (Aug–Oct 2026), "
         "the evidence the pipeline found, and the status, need state and audience it concluded. A look-alike follows: a customer whose data "
         "resembles the signal but should not, or only weakly, read as it. Customer ids are the golden `customer_id`; the source id is the "
         "Salesforce Contact (or the browser id of an anonymous visitor).", "",
         "Status rules: **supported** needs core web and core order evidence and no counter evidence; **partial** has some core evidence; "
         "**counter** means counter evidence fired; supporting evidence (including market and social context) adds confidence but never qualifies. "
         "Audiences take supported customers whose primary need state is the use case with high or medium confidence.", "",
         "## Summary", "", "| Use case | Name | Positive profile | Look-alikes | Supported / partial / counter (positive profile) | Audience members |",
         "| --- | --- | --- | --- | --- | --- |"]
audience_size = Counter(a["use_case"] for rs in aud.values() for a in rs)
for uc, u in uc_cat.items():
    pos, look = reads_as(uc), look_alikes(uc)
    mix = Counter()
    for p in pos:
        mix += status_mix(p, uc)
    lines.append(f"| {uc} | {u['name']} | {', '.join(f'{p} {PROFILES[p][0]}' for p in pos) or 'none yet'} | "
                 f"{', '.join(f'{p} {PROFILES[p][0]}' for p in look) or '-'} | "
                 f"{mix.get('supported', 0)} / {mix.get('partial', 0)} / {mix.get('counter', 0)} | {audience_size.get(uc, 0)} |")

for uc, u in uc_cat.items():
    profs = reads_as(uc) + look_alikes(uc)
    lines += ["", f"## {uc} — {u['name']}", "",
              f"*{u['signal_type']}.* Understanding need {u['understanding_need']} {u['understanding_need_name']}; brand act {u['brand_act']} {u['brand_act_name']}.", ""]
    if not profs:
        lines += ["No profile in the data yet: this use case has no generated customers, evidence rules or audience to show."]
        continue
    for p in profs:
        lines += [f"**Story ({p} {PROFILES[p][0]}):** {specs[p][1]}", ""]
        customer_block(p, uc, lines, "Example" if p in reads_as(uc) else "Look-alike")
        lines.append("")

lines += ["", "## Controls with no use case", "",
          "These profiles look like several signals at once but should reach none of them: they test that the rules do not over-read the data."]
for p, (name, puc, role) in PROFILES.items():
    if puc != "none":
        continue
    no, cust, sid, persona = sorted(users[p])[0]
    r, nd = c360[cust], need.get(cust, {})
    sup = sorted(c for c, x in ev[cust].items() if x["supports"] == "true" and x["is_counter_evidence"] == "false")
    cnt = sorted(c for c, x in ev[cust].items() if x["supports"] == "true" and x["is_counter_evidence"] == "true")
    statuses = {k[:4].upper(): v for k, v in r.items() if k.endswith("_status") and v not in ("none", "")}
    lines += ["", f"### {p} {name}", "", specs[p][1], "",
              f"- **Customer:** `{cust}` (source {sid}, user {no}; {r['customer_type']}, top category {r['top_category'] or '-'})",
              f"- **Evidence that fired:** {', '.join(sup) or 'none'}" + (f"; counter: {', '.join(cnt)}" if cnt else ""),
              f"- **Result:** {', '.join(f'{k} {v}' for k, v in statuses.items()) or 'no use case above none'}; need state "
              f"{nd.get('primary_use_case') or 'none'} (confidence {nd.get('confidence') or '-'}); "
              + ("audiences: " + ", ".join(a["audience_id"] for a in aud[cust]) if aud.get(cust) else "in no audience") + "."]

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"wrote {OUT.relative_to(ROOT)} ({len(lines)} lines)")


# ---------------------------------------------------------------- compact view (the Claude Doc tab): one row per example customer
def behaviour(cust, uc, n=3):
    """The use case's indicators that changed most for this customer, as 'description baseline -> window'."""
    codes = []
    for e in ev_cat[uc]:
        codes += [c for c in e["indicators"].split(";") if c and c not in codes]
    rows = [(abs(float(s["window_value"] or 0) - float(s["baseline_value"] or 0)), c, s) for c in codes if (s := chg.get((cust, c)))
            and s["direction"] not in ("stable", "no_activity", "insufficient_data") and fmt(s["baseline_value"]) != fmt(s["window_value"])]
    rows.sort(key=lambda x: -x[0])
    short = lambda d: d.replace(" (threshold 2: one cancelled or missed order is noise, not a decline)", "").replace(" (order currency)", "")
    return "; ".join(f"{short(ind_cat.get(c, {}).get('description', c))} {fmt(s['baseline_value'])} → {fmt(s['window_value'])}" for _, c, s in rows[:n]) or "no change"


compact = ["# Use-case scenarios", "",
           f"One real customer per profile, from the reference build (as of {AS_OF}): what they did between the baseline (May–Jul) and the window (Aug–Oct), "
           "which evidence fired and what the pipeline concluded. Full detail (every indicator and evidence item) is in docs/reference/generated/use_case_scenarios.md, "
           "generated by scripts/build_use_case_scenarios.py.", ""]
for uc, u in uc_cat.items():
    profs = reads_as(uc) + look_alikes(uc)
    compact += [f"## {uc} — {u['name']}", ""]
    if not profs:
        compact += ["No profile in the data yet.", ""]
        continue
    compact += ["| Profile | Customer | What they did | Evidence that fired | Result |", "| --- | --- | --- | --- | --- |"]
    for p_ in profs:
        no, cust, sid, _ = sorted(users[p_])[0]
        fired = [e["evidence_code"] for e in ev_cat[uc] if (ev[cust].get(e["evidence_code"]) or {}).get("supports") == "true"]
        r, nd = c360[cust], need.get(cust, {})
        members = [a for a in aud.get(cust, []) if a["use_case"] == uc]
        res = f"{uc} {r.get(uc.lower() + '_status')}" + (f"; audience {members[0]['audience_id']}" if members else "") + \
              f"; need state {nd.get('primary_use_case') or 'none'} ({nd.get('confidence') or '-'})"
        role = "reads as the signal" if p_ in reads_as(uc) else "ambiguous" if PROFILES[p_][2] == "ambiguous" else "look-alike"
        compact.append(f"| {p_} {PROFILES[p_][0]} ({role}) | {cust} (source {sid}) | {behaviour(cust, uc)} | {', '.join(fired) or 'none'} | {res} |")
    compact.append("")
(ROOT / "docs/reference/generated/use_case_scenarios_summary.md").write_text("\n".join(compact) + "\n", encoding="utf-8")
print(f"wrote docs/reference/generated/use_case_scenarios_summary.md ({len(compact)} lines)")
