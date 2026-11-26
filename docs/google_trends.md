# Google Trends

> Snapshot of the "Google Trends" tab of the live Claude Doc [CDF Customer Data Schema — Status](https://claude.ai/artifact/N278hi3tNujqAwHQEfM8Ak), exported 2026-11-26.

Google Trends is now a source (decision OD20). It describes the market, not a person: it is joined to customers by market (their mailing country) and by the product categories they buy, never by identity. Market evidence only supports a reading, so no use-case status or audience changed.

## What changed

Before, the curated Trends tables were made up inside curated, the raw sample ended in mid-2026, and HS01's market evidence read "no market data" for every customer. Now Trends runs raw → harmonized → curated → signals like the other sources, and every signal and golden column traces to raw.

| Layer | Table | Rows | Notes |
| --- | --- | --- | --- |
| Raw | google_trends_<yyyymmdd>_1.csv (contract google_trends, 9 columns) | 1,600 | The client's export format: month as text ("Feb 2025"), interest index 0–100 scaled to each series' own peak, momentum score, year-on-year change, Google category, is_partial for the current month |
| Harmonized | google_trends (10 columns) | 1,600 | Month as a date; keyword lower-cased; market upper-cased; every tracked keyword kept, including 6 outside the client's categories |
| Catalogue | keyword_theme_map (data_model/signal_model) | 26 keywords | Keyword → theme, product category, personas; kept by the insights team with valid_from. Moved out of harmonized: it is reference data, not a delivery |
| Curated | search_interest_monthly | 1,196 | The mapped keywords from their valid_from (Jan 2025): 1- and 3-month changes, direction, 6-month volatility |
| Curated | search_interest_theme_monthly | 506 | Theme × category × market × month: rising share and theme direction |
| Signals | hs_customer_evidence (HS01_MARKET_BALANCE_RISING) | 200 | Read per category the customer bought |

## The generated extract

32 keywords (the theme map's 26 plus 6 the export also tracks, such as laundry detergent) in 2 markets over 25 months, Nov 2024 to Nov 2026, with the current month partial.

| Market | Scenario | Window (Aug–Oct) vs baseline (May–Jul) in Oct 2026 |
| --- | --- | --- |
| US (our customers) | HS01 pattern | Chocolate: mindful indulgence rising (+13), self-permission rising (+12), treats stable (+3), restriction declining (−11). Cookies: mindful indulgence rising (+10), treats stable (+1), restriction declining (−12). Balance (cross-category) rising (+12). Beauty self-care stable |
| GB (control, no customers) | Restriction and category exit | Restriction rising (chocolate +12, cookies +10), treats declining (−10, −8) |

Seasonality repeats every year: treats and gifting peak in December, with Valentine's in February and Halloween in October; restriction and wellness searches lift in January. Benchmarks R21 (treat searches peak in December, 100%) and R22 (restriction and wellness lift in January, 100%) pass. Each series has its own random stream, so generating it moves no customer data.

## Market evidence

HS01_MARKET_BALANCE_RISING supports a customer when, in a category they bought in the baseline or window and in their market's last window month, a balance-family theme (balance, mindful indulgence, self-permission) is rising, treat occasions are stable or rising, and restriction is not rising. Without purchases it is unknown.

| Who | Result |
| --- | --- |
| Snack buyers (chocolate or cookies) | Supports: 148 customers |
| Beauty-only buyers: 39 customers (P06, P08, P11, 2 of P07, 7 of P12) | Does not support: self-care is stable, and the HS01 pattern is about indulgence |
| Anonymous browsers (P18) and customers without purchases (3 of P12) | Unknown: 13 customers |

Results: hs01_supporting_evidence_count rises by 1 for the 148. Status rules ignore supporting-only evidence, so no status and no audience membership changed; HS01 audience members now list the market evidence among their qualifying evidence. Need-state scores moved for 37 customers, and no primary use case changed. Spec expectations: P01 must have the market evidence, P11 (beauty only) must not.

## Checks

| Rule | Level | Check | Checked | Result |
| --- | --- | --- | --- | --- |
| PL30 | error | Interest index and momentum score are 0–100, and each series peaks at 100 exactly once | 1,600 | pass |
| PL31 | warning | Every keyword and market series covers its months without a gap | 64 | pass |
| PL32 | error | Only the latest month of the extract is marked partial | 1,600 | pass |
| PL33 | warning | Every keyword of the theme map is tracked in every market of the extract | 52 | pass |

The downstream lineage audit recomputes both curated market tables from harmonized and every market evidence row from them, with 0 mismatches. Tests in datagen/tests/test_trends_raw.py check the export format, scaling, the US pattern, the GB control and seasonality. The raw-to-harmonized notebook harmonizes the Trends file, and the curated-to-signals notebook builds the two market tables before the signals; all five notebooks match the reference build. 698 tests pass.

## Not yet

- Market support for other use cases (HS04 sustainable searches, HS03 self-care routines, HS02 smaller packs, HS09 / HS10 low sugar and kids' snacks): new keywords in the theme map and one rule each.
- HS06 ("a niche behaviour is becoming normal"), which needs Trends together with Sprinklr.
- GB customers (OD08): GB stays market-level only.
