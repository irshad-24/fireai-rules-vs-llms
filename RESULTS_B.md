# B • NYC 311
Annual monthly aggregates cover 3,224,723 requests. Subtracting non-null counts gives 39,318 missing descriptors, 48,579 missing latitudes and 38,520 missing ZIPs. Absence can be legitimate. The 20,000-row detail sample spans Dec 29–31 only. Three cases have a close earlier than creation, including 59871154. See evidence/profile.csv for examples and evidence/monthly.csv for aggregates.

## Controlled experiment
After complete-case filtering, chronological and coordinate checks, retain closed tickets. Split by seeded shuffle into a reference set and 1,000 held-out controls. Inject one defect family per batch. Two structural changes affect entire batches. Ten row-level corruptions target 50 rows each. The structural checks dominate pooled recall. Control alarm rate is a proxy for false alarms because real records have no adjudicated labels. Detector speed includes feature construction, excludes file I/O and may vary substantially. Local checks cost zero model API fees per million rows. CPU cost per million equals 1,000,000 / rows per second / 3,600 times hourly machine cost.

|Problem|Method|Recall %|Control alarms %|Rows/s|API tokens per million row-checks|
|---|---|---:|---:|---:|---:|
|schema|rule|100.0|0.0|30864184|0|
|schema|stat|100.0|0.0|26455028|0|
|schema|Gemini revised|100.0|100.0|26.90|14,825,000|
|type|rule|100.0|0.0|8952548|0|
|type|stat|100.0|0.0|1984126|0|
|type|Gemini revised|0.0|0.0|26.90|23,700,000|
|date_format|rule|100.0|0.0|937294|0|
|date_format|stat|100.0|0.0|212080|0|
|date_format|Gemini revised|100.0|0.0|24.89|33,750,000|
|swapped|rule|100.0|0.0|1241002|0|
|swapped|stat|100.0|0.0|1424298|0|
|swapped|Gemini revised|100.0|0.0|20.88|38,850,000|
|exact|rule|100.0|0.0|333133|0|
|exact|stat|100.0|0.0|153749|0|
|exact|Gemini revised|100.0|0.0|21.45|25,025,000|
|near|rule|100.0|0.2|459263|0|
|near|stat|100.0|0.4|219206|0|
|near|Gemini revised|100.0|0.0|32.65|25,075,000|
|null_spike|rule|100.0|0.0|4123711|0|
|null_spike|stat|100.0|0.0|766224|0|
|null_spike|Gemini revised|100.0|0.0|18.71|16,575,000|
|chronology|rule|100.0|0.0|2540005|0|
|chronology|stat|100.0|0.0|40722|0|
|chronology|Gemini revised|100.0|0.0|18.70|61,425,000|
|zip_pair|rule|100.0|0.0|154092|0|
|zip_pair|stat|100.0|0.0|131412|0|
|zip_pair|Gemini revised|100.0|0.0|26.22|21,425,000|
|topic_pair|rule|100.0|1.3|106041|0|
|topic_pair|stat|100.0|1.3|130023|0|
|topic_pair|Gemini revised|100.0|0.0|26.23|21,000,000|
|status_text|rule|100.0|0.0|122006|0|
|status_text|stat|100.0|3.5|71746|0|
|status_text|Gemini revised|100.0|0.0|26.34|35,875,000|
|pii|rule|100.0|2.4|142936|0|
|pii|stat|88.0|10.7|539|0|
|pii|Gemini revised|100.0|5.0|29.16|40,600,000|

## Interpretation
The rule/stat rows describe 1,000 controls. Each Gemini check uses just 20 controls and 20 dirty rows, with three target rows for most defects. For a like-sized comparison see analysis/matched.csv plus analysis/followup_b.csv. One schema decision applies to all 20 rows. Throughput is measured on dirty local batches and both Gemini batches, excluding rate-limit sleeps. All methods have zero API charges per million within the free-tier assumption. Quota may prevent that volume. The table gives consumption for pricing without assuming a commercial rate.

Original mean recall was 89.31% with 72.08% control alarms. Full schema instructions conflicted with partial records. Task-specific prompts yielded 91.67% and 8.75% on the same sample, using 14,325 tokens in 19.80 seconds. The revised schema explanation said the columns matched while its indices flagged all rows. Type review accepted quoted numbers. One phone number was flagged on the unchanged PII batch. Use schema contracts and dtype checks. Treat language-based flags as review candidates. No model is justified on the hot path by these results.

## Scale and limitations
The hybrid checks schema and type first, uses agency missingness rates and runs remaining rules locally. It caught 2,500/2,500 labels on separate injected batches, including 2,000 structural labels, and flagged 3.8% of control rows. The recorded Windows run reached 34,870 rows/s including early exits. At the same mix 50 million rows require about 23.9 worker-minutes, or 0.398 times the hourly worker price per day excluding I/O. This is an extrapolation. At 3.8%, 1.9 million daily alerts require aggregation.

Version 120 tenant mappings independently. Partition by tenant and date, bound duplicate windows, keep agency baselines, and quarantine broken batches. Group flags into incidents. Review redacted ambiguous text within a tenant budget. Sampling 0.01% in batches of 20 means 250 daily calls. Queue failures and monitor queue age. Test peak bursts before sizing. The current near-duplicate key misses shifted dates, pair dictionaries penalize unseen valid pairs and PII patterns are incomplete.

## Additional stress test and cost sensitivity
The original rule missed 50 of 50 records copied with a seven-second timestamp shift. A repeated ID with a changed payload caught all 50 and produced zero alerts on 1,000 control rows where keys were unique by construction. The hybrid now adds this signal to the original key check. Treat it as a possible update requiring review. The original throughput is historical. Rerun for current throughput.

Revised model p50/p95 per 20-row check was 0.777/1.173 seconds. The observed mix projects to 29.84 million tokens per million row-checks. At a hypothetical blended price P per million tokens, that costs 29.84 × P. Reviewing 0.01% of 50 million rows once would consume about 149,219 tokens per day at this average, compared with 29.84 million per million if applied throughout. Text-only traffic can be much larger. Measure input and output separately before procurement. The local hybrid uses zero API tokens.

## Matched controls and coverage
A separate NYC Open Data pull obtained 100 records per month for 2023 with 1,200 distinct request IDs. It yielded 35 missing descriptors, 13 missing ZIPs, 15 missing latitudes, 20 missing closure dates and zero reversed timestamps. These month-end slices are not random. Do not add them to December or annual counts. See analysis/month_profile.csv and evidence/slices. The full-year aggregates and the two detail samples address different questions.

For equal-sized comparisons, analysis/equal_batches.csv contains all 36 method/check combinations on the same 20-row controls and corresponding injected batches. Scoring units are the same, although Gemini sees projected fields and the local detectors can use reference distributions. Results are macro means over 12 checks.

|Method|Detection|Control alarms|
|---|---:|---:|
|Rule|100%|0%|
|Statistical|100%|1.67%|
|Revised Gemini|91.67%|8.75%|

The 480 model row-checks consumed 13,435 prompt tokens and 890 other reported tokens. At prices I and O per million tokens, projected cost per million row-checks is (13435 I + 890 O) / 480. For each problem multiply the final two columns of analysis/token_split.csv by I and O respectively and sum. Local checks use no paid API. A model call was not justified in the selected pipeline.

For actionability, analysis/alert_examples.json contains a structured alert per problem with scope, cause, severity and action. Schema and type errors produce one quarantine event. Local rule alerts explain the failed predicate. Statistical masks require the detector and baseline context to interpret. Model reasons are readable but can contradict the indices, as in the revised schema control. This is a qualitative comparison, not a human-rated explanation study.

A regression test checks that a missing descriptor cannot hide email in resolution text.

## Sensitivity to batch selection

Ten seeds (101–110) select 20-row controls from the same held-out pool. Each seed covers 12 controls, two whole-batch schema/type changes and ten other issues at 10% and 25% requested corruption. Actual label counts are recorded. Across 340 batches per method the unweighted mean dirty recall was 100% for rules and 98.73% for statistics. Mean unchanged-row alerts were 0.33% and 1.00%. Rules flagged some unchanged PII and topic pairs. Review labels before calling these errors. Scores weight each batch equally, including separate rates for nonstructural problems.

analysis/robust.csv contains scores. analysis/intervals.csv reports approximate 95% t intervals on ten batch means per method, check and rate. Rate zero means control. Overlap among samples, fixed injection patterns and zero observed variance limit the intervals. They do not estimate production risk. The original Gemini numbers come from a different sample. The following comparison uses the same three seeds for all methods.

## Expanded matched evaluation

Each method saw the same 102 batches from seeds 101–103. Each batch covers 20 row-checks. The 36 controls and 66 corrupted batches reuse records. We average each check across its batches, then weight all 12 checks equally. The table gives injected recall / unchanged-row alert rate. Controls have no injected changes and can include real problems.

|Check|Rules|Statistics|Gemini|Gemini tokens per million row-checks|API rows/s|
|---|---:|---:|---:|---:|---:|
|chronology|100.00% / 0.00%|100.00% / 0.00%|100.00% / 0.00%|61,516,667|13.64|
|date_format|100.00% / 0.00%|100.00% / 0.00%|100.00% / 0.00%|33,644,444|9.28|
|exact|100.00% / 0.00%|100.00% / 0.00%|91.67% / 0.00%|25,911,111|16.20|
|near|100.00% / 0.00%|100.00% / 0.00%|93.33% / 0.00%|26,083,333|12.38|
|null_spike|100.00% / 0.00%|100.00% / 0.00%|100.00% / 0.00%|17,427,778|9.24|
|pii|100.00% / 1.67%|85.00% / 5.00%|100.00% / 0.00%|43,194,444|14.49|
|schema|100.00% / 0.00%|100.00% / 0.00%|100.00% / 100.00%|14,825,000|12.98|
|status_text|100.00% / 0.00%|100.00% / 1.67%|100.00% / 0.00%|36,244,444|12.34|
|swapped|100.00% / 0.00%|100.00% / 0.00%|100.00% / 0.00%|38,966,667|16.86|
|topic_pair|100.00% / 0.00%|100.00% / 0.00%|100.00% / 0.00%|21,244,444|17.16|
|type|100.00% / 0.00%|100.00% / 0.00%|0.00% / 0.00%|23,641,667|14.50|
|zip_pair|100.00% / 0.00%|100.00% / 0.00%|100.00% / 0.00%|21,583,333|14.48|
|Macro rates and pooled usage|100% / 0.14%|98.75% / 0.56%|90.42% / 8.33%|31,011,275|13.09|

Gemini 3.1 Flash-Lite consumed 59,567 prompt and 3,696 remaining tokens. Total recorded API time was 155.85 seconds, with 1.166 s median and 3.813 s p95 per request. API throughput excludes intentional waits, local preparation and retries. For the observed mix, cost per million row-checks is (59567 × input price + 3696 × remaining-token price) / 2040, using prices per million tokens. This is a usage projection, not an invoice. Applying all twelve checks to every row would have a different mix. Local methods have no inference fee.

On all three schema controls the model explained that columns matched but returned all 20 indices. The scorer uses indices, since they trigger actions. On all three type corruptions it accepted numeric strings despite the explicit type constraint. The schema prompt exposes only column names, and the type prompt projects latitude. These outcomes concern these prompts and batches. Gemini avoided one control PII alert raised by rules. That single difference needs human adjudication before it justifies sending sensitive text to an external service.

Run `python reproduce.py --verify` to regenerate the local scores, reconstruct every prompt and validate the expanded response hashes, row indices, rates and usage. For the expanded comparison alone run `python quality_replay.py` against the bundled local scores in a scratch copy. The per-request durations are historical.
