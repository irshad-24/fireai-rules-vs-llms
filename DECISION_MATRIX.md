# Decision matrix
Measured on the bundled sample. See both results files and evidence/detectors.csv. Each B rule achieved 100% injected recall on this experiment. See RESULTS_B.md for final model measurements and sample sizes.

|Component|Choice|Evidence and explanation|
|---|---|---|
|Input|Rule|25 exact profiles and 25 clarification checks in the additional varied set. Confirm before use.|
|Calculation|Rule|804 paired internal matches vs 109 direct model matches. 60/60 recorded external totals matched. Clause amounts are inspectable.|
|Annual update|Hybrid draft plus review|286 stale totals. Require fixture and official gates.|
|Recommendation|Rule|Compare both rounded totals. Checked stable across 10 repetitions.|
|Schema|Rule|0 local vs 100% Gemini control alarms. Name the unexpected or missing field.|
|Type|Rule|100% detection vs 0% Gemini. Report expected dtype and actual dtype.|
|Date format|Rule|0 control alarms. Report invalid timestamp.|
|Coordinates|Rule|0 control alarms. Explain NYC bounds.|
|Exact|Rule|0 control alarms. Keep first copy.|
|Near|Rule|0.2% vs 0.4% baseline alarms. Add repeated-ID review after 50 timestamp misses. See stress test.|
|Null spike|Statistical|Both 0 alarms. Agency rate identifies concentration.|
|Chronology|Rule|0 alarms. Show reversed timestamps.|
|ZIP|Rule|0 alarms. Flag unseen pairs for review.|
|Topic|Rule|Both 1.3% alarms. Unseen pair alone cannot justify deletion.|
|Status|Rule|0 vs 3.5% alarms. Quote the conflicting phrase after redaction.|
|PII|Rule|2.4% vs 10.7% alarms and 100% vs 88% recall. Mask matches.|

The matched comparison uses 20 rows per condition (analysis/equal_batches.csv). All twelve rule checks caught all their injected targets there. Local rules remain easier to audit than generated explanations. The agency rate adds a concentration threshold, trading sensitivity for fewer isolated notifications. Maintain mappings by tenant and revalidate unknown category pairs. For text fields, prioritize human review where alerts could block valid records.

## Additional checks

|Component|Choice|Evidence and trade-off|
|---|---|---|
|Full program execution|Restricted interpreter with review|804/804 pairs after review. One bad draft rejected. Three live requests used 3,813 tokens including rejection. No per-profile model calls. Exact matching increases maintenance but blocks unreviewed changes.|
|Sample sensitivity|Keep inexpensive checks first|Ten seeds produced 0.33% mean control alerts for rules and 1.00% for statistics. Investigate topic and contact alerts before enforcement.|

## Three-seed follow-up

Retain schema and type checks in code. Gemini returned all 60 unchanged schema indices despite explaining that the schemas matched, and missed all 60 type-change targets. Rules caught every injected duplicate while Gemini averaged 91.67% on exact and 93.33% on near duplicates. Review the single PII control disagreement locally before considering any external escalation. See RESULTS_B.md for the matched rates and per-check cost units. The expanded run used 63,263 tokens for 2,040 row-checks.

## Migration decision

Require version selection and a regression gate for every policy release. In both guided rehearsals the reviewed program and hand path removed 286 stale discrepancies each. Replacing the prompt clause still left 237 wrong totals in the recorded direct run. Operator times cover different tasks, so correctness determines this choice.
