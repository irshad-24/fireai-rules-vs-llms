# Fire AI • Evidence review
Run python audit_results.py from the extracted project root with the original evidence folder. It rebuilds both model CSVs in a temporary directory from the cached responses and compares them with the supplied files. Both matched. The recorded model is gemini-3.1-flash-lite.

## A
The initial 804 rows contain 768 distinct year and input combinations. Score by fixture position as prescribed by the original prompt. Batch responses lack IDs, so ordering is assumed. Correctness is against a separate local calculation. The later external check matched 60/60 recorded totals. See RESULTS_A.md.

|FY|Old exact|New exact|Both exact|
|---|---:|---:|---:|
|2024–25|55/402|117/402|55/402|
|2025–26|57/402|165/402|54/402|
|Total|112/804|282/804|109/804|

The local rule engine and model-extracted policy passed 804/804 using shared Python arithmetic. Only new-regime bands, rates and rebate threshold were compiled. The initial compiler disagreement on FY 2024–25 was rejected. Explicit annual rupee thresholds resolved it. For direct generation, FY 2024–25 case 25 returned 10 old vs 0 expected on salary 300001. The trace missed rounding and rebate. Keep monetary arithmetic in code.

42 first-pass requests consumed 113,972 reported tokens in 202.66 seconds of measured API time, about 4.83 seconds per batch or 252 ms allocated per case. This is not single-request latency. Including 18 repeats, 146,255 tokens and 260.19 seconds. Compiler calls excluded. First-pass projection per 1,000 cases is about 141,756 tokens at this mix. Free-tier API fees are zero if unbilled. Tokens are not a paid invoice.

All 40 repeated positions stayed identical across ten runs, but both expected totals were zero throughout. Follow-up uses positions 380–399 per year. Report separately.

## B
On one 20-row control and one dirty batch per check, original macro recall was 89.31% and control alarms 72.08%. Both are compromised by prompt design. The original prompt listed a complete schema with projected inputs. Six control responses explicitly complained of omitted columns. Repeated values were flagged on unrelated checks. Schema output identified a column position rather than affected rows. Control rows were not manually adjudicated. The attached matched table puts the local detectors on the same small batches. Keep the larger local benchmark separate.

24 requests consumed 26,764 reported tokens in 53.19 seconds, about 9.02 row-checks/s. One million row-checks at this mix would use about 55.76 million tokens. A row-check is one detector task on one record. The schema check only transmitted headers. Do not extrapolate this into a full production pipeline without accounting for selectivity.

## Follow-up
Run python -u retest.py --live only on the free-tier project. It sends selected public NYC fields including resolution text, and synthetic financial inputs. Expected new calls are 24 for B and 18 repeats for A with both initial batches cached. Run python retest.py for offline replay after completion. Outputs go to analysis/followup_a.csv and analysis/followup_b.csv. Keep the raw cache. This is a diagnostic retest on the same sample, not an independent holdout. No live follow-up measurements are included.
