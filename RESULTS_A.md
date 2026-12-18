# A • Salary tax engine
**Decision.** Use deterministic arithmetic for both regimes. Limit a model to drafting policy changes for human review. All 30 manually recorded AY 2025–26 calculator pairs matched the current code. The independent check covers salary-only net inputs for age 35, including surcharge boundaries. It does not test HRA, claim eligibility or FY 2025–26. The independent local fixture function and the engine may share legal assumptions.

|FY | Paired rule matches | Paired compiled matches | Gemini old | Gemini new | Gemini both |
|---|---:|---:|---:|---:|---:|
|2024–25|402/402|402/402|55/402|117/402|55/402|
|2025–26|402/402|402/402|57/402|165/402|54/402|
|Overall|804/804|804/804|112/804|282/804|109/804|

There are 768 distinct year/input combinations. Matching requires both rounded amounts. The direct prompts use summaries, batches of up to 20 and positional alignment without IDs. Errors could include order changes. These results characterize this prompt and workload only.

## Repeatability
Ten repeats of each local path agreed. The approved expanded programs also matched both expected totals in all 8,040 executions across 804 fixture positions (project_a/test_tax.py). The direct model first repeated only zero-tax cases. A second experiment used positions 380–399 each year, reusing the initial response as trial zero. All 40 positions were stable over ten trials. Zero of 400 pairs matched the reference. At FY 2024–25 index 380, salary ₹1,700,000, age 79 and eligible senior parent premium ₹50,000, Gemini returned ₹265,200 and ₹156,000 against ₹301,600 and ₹184,600 locally. Repetition measures consistency, not factual correctness.

## Performance and audit
Recorded Windows medians per pair were 35.78 µs for rules and 33.80 µs for a preloaded policy with the same arithmetic. The timing difference is too small to justify a design choice. The initial schedule-only compiler extracts new bands, rates and the rebate threshold. The later expanded interpreter is reported separately below. The shared interpreter handles deductions, relief, cess and rounding. Trace keys list statutory provisions and contributions. Model traces are free text with no guaranteed clause mapping.

First-pass direct inference consumed 113,972 total reported tokens and 202.66 seconds over 42 batches. This is 4.83 seconds per request or 252 ms allocated per case, excluding artificial sleeps. Per 1,000 cases this projects to about 141,756 tokens and zero API fees within free quota. Both local paths use zero runtime model tokens. Machine cost is excluded. The original repeated workload including the first pass used 146,255 tokens, excluding compilation and the separate follow-up.

## Change log and release design
FY 2025–26 required a new schedule and rebate threshold. Running stale FY 2024–25 rules silently changed 286 of 402 expected new totals. Explicit versions eliminated those discrepancies. The initial compiler proposed 600,000 and 900,000 in place of 700,000 and 1,000,000 for FY 2024–25. The equality gate rejected the draft. Explicit rupee thresholds then passed. Direct paired matches moved from 55 to 54. Original implementation-change durations were not recorded. Inference timings are not development time.

For 100,000 users, isolate versioned read-only schedules behind a stateless service. Confirm annual fields and residency, surface ambiguities, and show the trace with the recommendation. The prototype supports labelled English and limited Hinglish. The current 50 distinct language tests include 25 requests for clarification. Require expert approval, official checks, threshold fixtures and a shadow comparison before each Budget release. Archive the policy version with the decision and roll back by year. Inspect evidence/official.csv for actual external checks.

## Timed migration drill
The offline replay in page5.py compares the same 402 inputs against FY 2025–26 **new-regime** targets. The first timing snapshot is analysis/migration.txt. Rows below show old version → updated version.

|Path|Incorrect amounts|Measured replay time (ms)|What the timer includes|
|---|---:|---:|---|
|Rules|286 → 0|42.36 → 41.62|Apply selected year and compare totals|
|Compiled|286 → 0|57.34 → 46.44|Read and validate schedule, calculate and compare|
|Direct|263 → 237|1.38 → 0.66|Select cached outputs and compare only|

The direct replay is a cache lookup. The recorded API work took 100.14 and 102.52 seconds for the two initial sweeps, with batch p50/p95 of 4.82/7.31 and 4.62/8.32 seconds. The original local p95s were 146.51 and 136.29 µs per pair. Direct errors include arithmetic and interpretation errors even after update. Never attribute all 263 to outdated rules. The new guard rejects any compiled schedule that disagrees with the approved year. The timings do not measure human editing effort.

## Additional evidence
The revised parser passed 50 separate descriptions in project_a/language_tests.txt. Twenty-five require the full expected field dictionary, including amounts and flags. Twenty-five require clarification. These developer-authored regression tests extend the original templates. An 80D amount without a household/parent split now triggers a question. Monthly amounts require confirmation of annual totals. This is a limited grammar, so the proposed service must show extracted facts for confirmation.

The compiler adapter binds both original accepted Gemini outputs after checking field names, integer types and the reviewed schedule. All 804 reference pairs pass. Annual schedule extraction is the only measured model compilation. Handwritten logic controls deduction eligibility, rebate mechanics, surcharge, relief and rounding. The direct experiment processed 32,909 prompt tokens and 81,063 remaining reported tokens across 804 initial cases. If I and O are prices per million prompt and other tokens, the 1,000-case estimate is (32909 I + 81063 O) / 804000. This is a sensitivity model. Billing treatment of non-prompt tokens may differ.

In a second drill, project_a/migration.py creates an old active file and times the generation or retrieval, validation and atomic activation of an updated local artifact. Median over 21 runs in ms: rule 0.0738, prompt 0.1385, compiled 0.1772. The prompt gate checks the year and a known request fingerprint. These small local deployment times exclude human interpretation, network calls and review. Neither drill reconstructs original development effort.

**100,000-user component choices.** Input and clarification → rules plus explicit user confirmation (50 regression examples). Compilation → hybrid offline drafting with human approval and equality gate (one prior rejected schedule). Runtime → rules (804 vs 109 paired matches). Recommendation and trace → rules with comparison of final amounts. Regression monitoring → rules with threshold and official fixtures. Keep the query model in evaluation only. A confirmed policy change should rerun the external reference set for that year before release.

## Interactive input
The dashboard starts with an empty description. A local normalization layer handles common English and Hinglish wording, followed by the labelled parser. Missing fields can be supplied without replacing the original description. Corrections invalidate confirmation. Every profile requires deliberate confirmation before showing tax. The 50 language regression cases pass through the same intake layer. This development set is not a measure of accuracy on arbitrary language.

Regression checks cover ambiguous crore shorthand, malformed comma grouping and missing or negated senior status for parents.

## Additional independent interpreter check

project_a/program.py executes an allowlisted instruction format for both regimes with no call to solve. The approved specification controls claims, age bands, caps, rounding, rebate method, surcharge tiers and cess. Python implements the operations, including the marginal relief formula. A new law outside this vocabulary requires an interpreter change. The full program prompt uses the project's salary-rule summary. The gate requires exact agreement with the reference structure, so even equivalent alternative encodings can be rejected.

The locally authored reference programs matched 804/804 expected pairs. This is an interpreter test. The subsequent live run is reported below. The original compiled measurements above cover the earlier schedule extractor. The additional drill in analysis/drill.csv compared 402 matched profiles with FY 2025 expectations. Both local paths went from 286 incorrect new totals to zero. Direct recorded estimates went from 263 incorrect to 237. The timer measures setup and checking, including reference comparisons for local paths. Recorded lookup excludes inference. No original human editing duration can be inferred.

## Live compilation with the expanded interpreter

Gemini 3.1 Flash-Lite converted supplied salary-rule summaries into JSON instructions for both regimes. The first FY 2024 draft substituted 600000 and 900000 for 700000 and 1000000. The approval gate rejected it before execution. A revised prompt spelled out each lower bound in rupees alongside its rate. The two revised drafts passed exact specification checks and the operator approved each before testing.

|FY start and attempt|Tokens|API seconds|Approval wait seconds|Local execution ms|Pairs matched|
|---|---:|---:|---:|---:|---|
|2024 initial|1203|2.253|—|—|Rejected|
|2024 revised|1289|2.567|158.053|25.368|402/402|
|2025 revised|1321|1.800|32.486|22.082|402/402|

The successful requests used 2,610 tokens. Including rejection, the experiment used 1,887 input and 1,926 output tokens, 3,813 total, with 6.620 seconds of API time excluding throttling. For 1,000 subsequent local queries, incremental inference use is zero. At prices I and O per million input and output tokens, the one-time cost is (1887 I + 1926 O) / 1000000. No paid invoice was observed.

Approval wait includes time spent at the terminal prompt, including possible interruptions. It cannot establish engineering effort. Execution measures the batch of 402 pairs on the original laptop. These are recorded measurements. The matched pairs are internal fixtures. External verification remains limited to the earlier 30 profiles. This experiment measures compilation within an approved vocabulary and does not demonstrate autonomous interpretation of new legislation.

Run `python program_replay.py` to check the response hashes, reproduce rejection and compare all saved totals with fresh execution and expected pairs. The earlier schedule-only measurements remain a separate experiment.

## Operator rehearsal for FY 2025–26

One operator repeated a guided change in a fixed order. The targets and answers were supplied in advance. Practice included assistance during timing and one invalid hand entry. The intervening session ended after a rejected hand entry at 18.43 s. Its log is preserved and excluded from completed comparisons. The last session used the prepared answers and recorded one accepted entry per task.

|Task|Practice s|Repeat s|Repeat validation ms|Wrong new totals before → after, out of 402|
|---|---:|---:|---:|---:|
|Enter bands, rates and rebate|59.58|14.44|22.87|286 → 0|
|Replace prompt clause|24.35|1.06|1.75|263 → 237|
|Review compiled changes|25.10|9.06|23.23|286 → 0|

Each completed run produced the same counts with zero missing totals. Stale versions returned values without raising an error. The replay detected those discrepancies by comparison with the FY 2025–26 fixtures. The direct path selects saved model outputs after an exact prompt match. Its validation excludes inference. The compiled path reviews existing annual programs. The hand path enters values into an existing interpreter interface. The tasks differ in both effort and prior preparation. These stopwatch readings cannot rank engineering speed or recover original implementation time.

See evidence/rehearsals and replay_migration.py. Recorded elapsed times are historical. The replay independently checks the before and after counts for all completed tasks.
