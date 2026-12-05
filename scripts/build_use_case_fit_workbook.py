"""Excel workbook of use-case fit: a Read me, a Summary (formulas over the tabs) and one tab per use case HS01-HS10.

Each use-case tab: every customer ranked by fit (data/use_case/use_case_customer_fit.csv), with the use case's own
features (golden customer_features: baseline, window and direction of each indicator its evidence reads).
Run scripts/build_use_case_fit.py first.
Usage: python scripts/build_use_case_fit_workbook.py -> data/use_case/use_case_customer_fit.xlsx
"""
import csv
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, DataBarRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/use_case/use_case_customer_fit.xlsx"
rd = lambda p: list(csv.DictReader((ROOT / p).open(encoding="utf-8")))

fit = rd("data/use_case/use_case_customer_fit.csv")
feat = {r["customer_id"]: r for r in rd("data/golden/customer_features.csv")}
ind_desc = {r["indicator_code"]: r["description"] for r in rd("data_model/signal_model/indicator_catalog.csv")}
uc_cat = {r["use_case"]: r for r in rd("data_model/signal_model/use_case_catalog.csv")}
uc_ind = defaultdict(list)
for e in rd("data_model/signal_model/hs_evidence_catalog.csv"):
    for x in e["indicators"].split(";"):
        if x.strip() and x.strip() not in uc_ind[e["use_case"]]:
            uc_ind[e["use_case"]].append(x.strip())

TIERS = ["strong", "good", "possible", "weak", "not_a_fit"]
LEVELS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "X"]
LEVEL_FILL = {"1": "63BE7B", "2": "A9D08E", "3": "C6EFCE", "4": "E2F0D9", "5": "FFE699", "6": "FFF2CC",
              "7": "EDEDED", "8": "F2F2F2", "9": "F7F7F7", "10": "FFFFFF", "X": "F8CBAD"}
TIER_FILL = {"strong": "C6EFCE", "good": "E2F0D9", "possible": "FFF2CC", "weak": "F2F2F2", "not_a_fit": "F8CBAD"}
F = "Arial"
HEAD_FILL = PatternFill("solid", fgColor="1F3864")
GROUP_FILL = PatternFill("solid", fgColor="D9E1F2")
COLS = [  # (csv column, header, width, kind)
    ("rank", "Rank", 6, "int"), ("customer_id", "Customer ID", 38, ""), ("full_name", "Name", 22, ""),
    ("customer_type", "Type", 10, ""), ("age_band", "Age band", 9, ""), ("city", "City", 14, ""),
    ("country", "Country", 8, ""), ("loyalty_status", "Loyalty", 10, ""), ("top_category", "Top category", 12, ""),
    ("fit_level", "Fit level (1 best – 10, X excluded)", 9, "level"), ("fit_score", "Evidence score (0–100)", 9, "num"),
    ("fit_tier", "Tier (summary of level)", 10, ""), ("fit_level_reason", "Level", 40, "wrap"), ("fit_reason", "Why", 60, "wrap"),
    ("status", "Status", 10, ""), ("role", "Role", 11, ""), ("confidence", "Confidence", 11, ""),
    ("score_depth", "Score: hidden signals (/40)", 11, "num"), ("score_breadth", "Score: sources (/30)", 11, "num"),
    ("score_quality", "Score: signal quality (/30)", 11, "num"), ("signals_fired", "Hidden signals fired", 9, ""),
    ("core_fired", "Core fired", 9, ""), ("supporting_fired", "Supporting fired", 10, ""),
    ("sources_fired", "Sources fired", 9, ""), ("counter_fired", "Counter fired", 9, "int"),
    ("core_evidence", "Core evidence", 40, "wrap"), ("supporting_evidence", "Supporting evidence", 40, "wrap"),
    ("missing_core_evidence", "Missing core evidence", 34, "wrap"), ("counter_evidence", "Counter evidence", 30, "wrap"),
    ("in_audience", "In audience", 9, ""), ("audience_id", "Audience", 22, ""),
    ("is_activatable", "Activatable", 10, ""), ("eligible_channels", "Channels", 15, ""),
    ("seeded_profile", "Seeded profile (test data)", 30, ""), ("built_to_fit", "Built to fit (test data)", 10, ""),
]


COL = {key: get_column_letter(i) for i, (key, _, _, _) in enumerate(COLS, 1)}
IDX = {key: i for i, (key, _, _, _) in enumerate(COLS, 1)}


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return v if v != "" else None


wb = Workbook()
readme = wb.active
readme.title = "Read me"
summary = wb.create_sheet("Summary")

for uc in sorted(uc_cat):
    ws = wb.create_sheet(uc)
    rows = sorted((r for r in fit if r["use_case"] == uc), key=lambda r: int(r["rank"]))
    inds = uc_ind[uc]
    u = uc_cat[uc]
    ws["A1"] = f"{uc} — {u['name']}"
    ws["A1"].font = Font(name=F, size=14, bold=True)
    ws["A2"] = (f"{u['signal_type']} · {u['understanding_need']} {u['understanding_need_name']} · "
                f"{u['brand_act']} {u['brand_act_name']} · customers ranked by fit level (1 best), then evidence score. "
                "Filter 'Fit level' to pick a subset.")
    ws["A2"].font = Font(name=F, italic=True, color="595959")
    # group header row 3, column header row 4
    n_base = len(COLS)
    ws.cell(3, 1, "Customer").fill = GROUP_FILL
    ws.cell(3, IDX["fit_level"], "Fit").fill = GROUP_FILL
    ws.cell(3, IDX["core_fired"], "Evidence").fill = GROUP_FILL
    ws.cell(3, IDX["in_audience"], "Audience & seeding").fill = GROUP_FILL
    ws.cell(3, n_base + 1, f"Use-case features: baseline (May–Jul) → window (Aug–Oct) → direction").fill = GROUP_FILL
    for c in range(1, n_base + 3 * len(inds) + 1):
        ws.cell(3, c).fill = GROUP_FILL
        ws.cell(3, c).font = Font(name=F, bold=True)
    headers = [h for _, h, _, _ in COLS]
    for x in inds:
        d = ind_desc.get(x, x)
        headers += [f"{d} – baseline", f"{d} – window", f"{d} – direction"]
    for c, h in enumerate(headers, 1):
        cell = ws.cell(4, c, h)
        cell.font = Font(name=F, bold=True, color="FFFFFF")
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[4].height = 60
    for i, r in enumerate(rows, 5):
        vals = []
        for key, _, _, kind in COLS:
            v = r[key]
            if kind in ("num", "int"):
                v = num(v)
            elif kind == "level":
                v = int(v) if v.isdigit() else v
            elif v in ("True", "False"):
                v = v == "True"
            vals.append(v)
        f = feat.get(r["customer_id"], {})
        for x in inds:
            vals += [num(f.get(f"{x}_baseline", "")), num(f.get(f"{x}_window", "")), f.get(f"{x}_direction", "")]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(i, c, v)
            cell.font = Font(name=F, size=10)
            if c <= n_base and COLS[c - 1][3] == "wrap":
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            else:
                cell.alignment = Alignment(vertical="top")
        ws.cell(i, IDX["fit_score"]).number_format = "0.0"
    last = 4 + len(rows)
    for c, (_, _, w, _) in enumerate(COLS, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    for c in range(n_base + 1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(c)].width = 13
    ws.freeze_panes = "D5"
    ws.auto_filter.ref = f"A4:{get_column_letter(len(headers))}{last}"
    for t, col in TIER_FILL.items():
        ws.conditional_formatting.add(f"{COL['fit_tier']}5:{COL['fit_tier']}{last}", CellIsRule(
            operator="equal", formula=[f'"{t}"'], fill=PatternFill("solid", fgColor=col)))
    for lvl, col in LEVEL_FILL.items():
        ws.conditional_formatting.add(f"{COL['fit_level']}5:{COL['fit_level']}{last}", CellIsRule(
            operator="equal", formula=[lvl if lvl.isdigit() else f'"{lvl}"'], fill=PatternFill("solid", fgColor=col)))
    ws.conditional_formatting.add(f"{COL['fit_score']}5:{COL['fit_score']}{last}", DataBarRule(
        start_type="num", start_value=0, end_type="num", end_value=100, color="5B9BD5"))

# ---- Summary: formulas over the use-case tabs
summary["A1"] = "Customers per fit level, by use case"
summary["A1"].font = Font(name=F, size=14, bold=True)
summary["A2"] = ("Counts are live formulas over each use-case tab. Level 1 = strongest fit, 10 = no must-have met, X = excluded "
                 "by a disqualifier. Click a use case to open its tab.")
summary["A2"].font = Font(name=F, italic=True, color="595959")
head = ["Use case", "Name", *[f"Level {x}" for x in LEVELS], "Qualify (1–4)", "Candidate (5–6)", "Partial (7–9)",
        *TIERS, "In audience", "Avg evidence score", "Top evidence score", "Customers"]
for c, h in enumerate(head, 1):
    cell = summary.cell(4, c, h)
    cell.font = Font(name=F, bold=True, color="FFFFFF")
    cell.fill = HEAD_FILL
    cell.alignment = Alignment(wrap_text=True)
for i, uc in enumerate(sorted(uc_cat), 5):
    n = sum(r["use_case"] == uc for r in fit)
    rng = lambda key: f"'{uc}'!${COL[key]}$5:${COL[key]}${4 + n}"
    summary.cell(i, 1, f'=HYPERLINK("#\'{uc}\'!A1","{uc}")').font = Font(name=F, color="0563C1", underline="single")
    summary.cell(i, 2, uc_cat[uc]["name"])
    c = 3
    for x in LEVELS:
        summary.cell(i, c, f'=COUNTIF({rng("fit_level")},{x if x.isdigit() else chr(34) + x + chr(34)})')
        c += 1
    L = lambda k: get_column_letter(3 + k)          # column of level index k (0 = level 1)
    summary.cell(i, c, f"=SUM({L(0)}{i}:{L(3)}{i})"); summary.cell(i, c + 1, f"=SUM({L(4)}{i}:{L(5)}{i})")
    summary.cell(i, c + 2, f"=SUM({L(6)}{i}:{L(8)}{i})")
    c += 3
    for t_ in TIERS:
        summary.cell(i, c, f'=COUNTIF({rng("fit_tier")},"{t_}")')
        c += 1
    summary.cell(i, c, f"=COUNTIF({rng('in_audience')},TRUE)")
    summary.cell(i, c + 1, f"=AVERAGE({rng('fit_score')})").number_format = "0.0"
    summary.cell(i, c + 2, f"=MAX({rng('fit_score')})").number_format = "0.0"
    summary.cell(i, c + 3, f"=COUNTA({rng('customer_id')})")
    for cc in range(2, c + 4):
        summary.cell(i, cc).font = Font(name=F)
tot = 5 + len(uc_cat)
summary.cell(tot, 1, "Total").font = Font(name=F, bold=True)
for c in list(range(3, len(head) - 2)) + [len(head)]:
    Lc = get_column_letter(c)
    summary.cell(tot, c, f"=SUM({Lc}5:{Lc}{tot - 1})").font = Font(name=F, bold=True)
summary.column_dimensions["A"].width = 10
summary.column_dimensions["B"].width = 46
for c in range(3, len(head) + 1):
    summary.column_dimensions[get_column_letter(c)].width = 9
summary.freeze_panes = "A5"

# ---- Read me
notes = [
    ("Use-case customer fit", None),
    ("What this is", f"How well each of the {len({r['customer_id'] for r in fit})} customers fits each use case HS01–HS10, to "
                     "pick customer subsets. One tab per use case; every customer is ranked (fit level first, then evidence score)."),
    ("How to pick a subset", "On a use-case tab, filter 'Fit level': 1–2 = safest for activation; 1–4 = everyone who "
                             "qualifies; 5–6 = candidates (the core must-haves met); 7–9 = watch list (part of the story; "
                             "see 'Why' for what is missing). X = excluded by a disqualifier: another explanation, do not target."),
    ("Fit level", "The definition card decides the band: qualifies (every must-have group met, no disqualifier) = 1–4; "
                  "candidate (the use case's core must-have groups met) = 5–6; partial = 7 (two groups), 8–9 (one group); "
                  "10 = no must-have group met; X = a disqualifier fired. The evidence score places the customer within "
                  "the band: qualifies 1 ≥ 80, 2 ≥ 70, 3 ≥ 60, else 4; candidate 5 ≥ 55, else 6; one group 8 ≥ 35, else 9."),
    ("Evidence score (0–100)", "Hidden signals up to 40 (the use case's must-have and strengthener rules that fired, "
                               "must-haves 1 and strengtheners 0.5, as a share of the use case's own) + sources up to 30 "
                               "(distinct personal sources, capped at 4) + signal quality up to 30 (per signal: declared "
                               "profile 1.0 > care 0.9 > orders 0.85 > web 0.7, × how surely the source is linked to the "
                               "customer, × core 1.0 / supporting 0.8; the mean). Weights: data_model/signal_model/use_case_levels.json."),
    ("Tier", "A summary of the level, kept for existing users: 1–2 strong, 3–4 good, 5–6 possible, 7–9 weak, 10 and X not_a_fit."),
    ("Use-case features", "The right-hand columns of each tab: the indicators that use case's evidence reads, with the "
                          "baseline (May–Jul 2026) and window (Aug–Oct 2026) values and the direction "
                          "(rising / declining / stable / new / stopped / no_activity)."),
    ("Test-data columns", "'Seeded profile' and 'Built to fit' come from the synthetic-data seed manifest: they show what "
                          "each customer was built to be, to check the fit. They will not exist with real client data."),
    ("Sources", "golden customer_360, customer_need_state, customer_audience, customer_features; curated "
                "hs_customer_evidence and customer tables; data_model/signal_model catalogues. "
                "Built by scripts/build_use_case_fit.py and scripts/build_use_case_fit_workbook.py."),
]
for i, (k, v) in enumerate(notes, 1):
    a = readme.cell(i * 2 - 1 if i > 1 else 1, 1, k)
    a.font = Font(name=F, bold=True, size=14 if i == 1 else 11)
    if v:
        b = readme.cell(i * 2 - 1, 2, v)
        b.font = Font(name=F)
        b.alignment = Alignment(wrap_text=True, vertical="top")
        a.alignment = Alignment(vertical="top")
readme.column_dimensions["A"].width = 22
readme.column_dimensions["B"].width = 110

wb.calculation.fullCalcOnLoad = True  # Summary formulas compute when the file opens
wb.save(OUT)
print(f"wrote {OUT.relative_to(ROOT)}")
