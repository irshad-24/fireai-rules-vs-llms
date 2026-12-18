# Rules vs LLMs • Fire AI
Use Python 3.12 or 3.13. From this directory, install with `python -m pip install -r requirements.txt`. Run **python reproduce.py** to recompute the local benchmarks and validate both model experiments offline. No API key is needed. Timings vary. The reports retain the submitted Windows measurements. The replay works in a temporary directory. Keep the original evidence folder intact.

For the demo install `python -m pip install -r requirements-demo.txt` then launch `python -m streamlit run dashboard.py`. Use the salary tab for labelled resident salary input, NYC tab for injection, and evidence tab for recorded Gemini results. The app runs locally. Review the results and limitations in RESULTS_A.md and RESULTS_B.md.

## Repository guide

|Assignment task|Implementation and evidence|
|---|---|
|A1 • Test suite|project_a/cases.py generates profiles and expected totals. project_a/test_tax.py and project_a/test_language.py cover calculations and language_tests.txt.|
|A2 • Three paths|project_a/tax.py runs handwritten rules. engines.py handles direct inference and the original schedule extractor. program.py executes the expanded approved programs. compiled.py preserves the schedule-only baseline.|
|A3 • Free text|project_a/intake.py, project_a/demo.py and the shared dashboard.py|
|A4–A6 • Comparisons and design|project_a/repeat.py, project_a/migration.py, RESULTS_A.md, evidence/programs and evidence/rehearsals|
|B1–B2 • Profile and inject|project_b/quality.py contains profile, prepare and inject. monthly_sample.py defines the optional NYC query.|
|B3–B4 • Detect and compare|project_b/quality.py contains detect. review.py and batch_review.py handle the original and revised model checks. robust.py evaluates local sensitivity.|
|B5–B6 • Pipeline and scale|project_b/quality.py contains hybrid and combined. alerts.py explains alerts. test_quality.py checks behaviour. See RESULTS_B.md.|
|Shared evidence|evidence/ holds fixed inputs and recorded responses. analysis/ holds derived results. checksums.json protects the data snapshots.|
|Shared entry points|reproduce.py coordinates offline checks. dashboard.py serves both projects. live.py handles optional transport. Root replay scripts reconcile recorded trials.|

Review DECISION_MATRIX.md for choices and AI_USAGE.md for assistance and observed failures. The main run requires no credentials. Do not commit local .env or runs/ files.

## Recorded official verification
The candidate entered 30 pairs of final liabilities from the Income Tax Department calculator on 18–19 December 2026. All 60 recorded totals match. Run `python verify_official.py` to repeat the comparisons without network access. The full replay includes this check. A mismatch, duplicate profile or missing observation fails the run.

Method: AY 2025–26, Income-tax Act 1961, resident individual under 60, salary only. For each gross salary S, the manual calculator inputs were max(0, S − ₹50,000) with opting out set to Yes and max(0, S − ₹75,000) with opting out set to No. The comparison covers tax after deductions, including cess. The calculator received net taxable income, so these checks do not independently validate deduction eligibility, free-text parsing or FY 2025–26. See evidence/official.csv for observations and dates. The interactive entry tool skips saved rows.

## Evidence map
- evidence/cases.csv and evidence/detectors.csv contain local runs. analysis/tax_scored.csv and evidence/live_b.csv capture the original model tests.
- analysis/followup_a.csv and analysis/followup_b.csv are the revised tests. analysis/Findings.md documents the original experiment before retesting.
- For fresh Gemini requests only, use a separate copy and set GEMINI_API_KEY in a local .env. run_gemini.py runs the original protocol. retest.py --live runs the revised protocol. Cached requests reuse their recorded responses. These paths can transmit public text and synthetic inputs to Gemini. Review inputs and quotas first.
- Original editing time was not logged. The migration drill measures execution time separately from historical Gemini request timing.

Sources limited to the Income Tax Department, Finance Acts and NYC Open Data:
- https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1
- https://incometaxindia.gov.in/Tutorials/79.Computation-of-Tax-for-Individual.pdf
- https://incometaxindia.gov.in/tutorials/78.calculation-of-taxable-salary-income.pdf
- https://incometaxindia.gov.in/income-tax-calculator
- https://data.cityofnewyork.us/resource/erm2-nwe9.csv

Snapshot filter: created_date between '2023-01-01T00:00:00' and '2023-12-31T23:59:59'. First 20,000 returned rows, selected fields only. Annual aggregate groups by date_extract_m(created_date) and counts *, descriptor, latitude and incident_zip. Live source can change. Use bundled snapshots for identical inputs.

## Evaluation guide
Run `python -m unittest discover` for all 15 test methods. Run python page5.py for the annual policy replay, latency distribution and timestamp-shift experiment. Both are included in python reproduce.py. The initial recorded runs predate the additional input guards and duplicate signal. The replay rechecks deterministic outputs without overwriting historical CSVs.

## Additional review checks
- project_a/engines.py contains the original model experiments. project_a/compiled.py binds cached model schedules to the approved interpreter. project_a/test_language.py checks 50 additional inputs.
- project_b/review.py contains the original review detector. project_b/alerts.py formats actionable hybrid alerts. project_b/batch_review.py defines the revised detector. retest.py runs the follow-up protocols. live.py handles the shared request cache.
- extended.py recomputes the matched comparison, 12 monthly summaries, alert examples, token accounting and both compiled schedules. The offline reproduction command includes these steps. Run python smoke_demo.py after installing the demo dependencies to exercise the UI.
- project_b/monthly_sample.py contains the optional public NYC query. The frozen monthly slices are bundled. No download is needed for reproduction. Timing measurements are hardware dependent. Local runs do not measure original human development hours.

## Four-minute walkthrough

1. Start the local dashboard from this directory. Start in My own profile. Type a salary description, click outside the text area or press Ctrl+Enter, then confirm the extracted facts. If a field is missing, append it in the follow-up box. Edit contradictions directly. Try the optional Deductions example across both financial years, then Missing details.
2. Under NYC 311 checks select Reversed dates and change the injection percentage. Compare the original and modified closure dates. Column rename and Type change are batch events.
3. Under Benchmark results inspect the repeatable error. Filter by Type change and compare control alarms with recall. Prices are user-entered USD scenarios. The filter changes the detection charts only. Costs use the entire recorded workload.
4. Open Design decisions to inspect the decision matrix. The UI never requests a model response. Use python smoke_demo.py to exercise the interface offline.

## Free-text scope
The dashboard and CLI use project_a/intake.py. The local parser accepts common English and Hinglish phrases for annual INR salary and labelled claims. No live API receives a typed profile. Review the structured fields before confirming. Monthly figures require a confirmed annual amount. For split insurance claims, supply separate household and parent amounts with senior status. Do not enter real identifiers. This is a limited demonstration and may require rephrasing.

Try entering "I earn ₹18 lakh annually." Then add "I am 32 years old, Indian resident, no deductions." Confirm the extracted profile. Edit the salary and check that confirmation clears. The five preset examples are optional.

## Audited extension

After installation run `python reproduce.py --verify` to verify the SHA-256 manifest and replay both projects. The ordinary `python reproduce.py` skips the manifest comparison. Timings and externally recorded observations are historical inputs. Discovery includes both project suites and two shared transport and validation tests. The dashboard compares both hand-coded totals with the approved Gemini programs offline. Run `python program_replay.py` for the three recorded compiler attempts in evidence/programs. See project_a/program.py for the separate instruction interpreter.

### Optional fresh Gemini measurements

Use a local .env following .env.example. Keep it and runs/ private. Check quota and billing first. Fresh trials send the supplied summaries, synthetic salary profiles or projected public sample fields to Gemini depending on the selected section. No dashboard user profiles are sent. The public sample may include personal details. Review the sample before enabling quality trials.

- `python -u reproduce.py --live` runs only the two compiler requests. Inspect each printed candidate against the source, then type APPROVE only if satisfied. Invalid programs stop before execution. Results stay in runs/<id>/ and do not replace the baseline.
- `python -u reproduce.py --live --section direct` runs 60 requests, including 10 trials of the first batch each year.
- `python -u reproduce.py --live --section quality` runs 102 requests across three seeds. Use the first three seeds of analysis/robust.csv for matched comparisons.
- `python -u reproduce.py --live --section all` runs all 164 requests. With the default 15 second delay, waiting alone takes 41 minutes. Add network time and manual review.
- Append `--resume RUN_ID` to the same command to reuse completed requests from that run after a network interruption. Keep settings fixed. For a rejected answer inspect the candidate and start a new run after any prompt change. Only complete.json signals successful completion. Raw JSON, prompts, model, token usage, response hashes and timings are local. Do not commit the whole runs folder.

For a fresh human timing study use `python migration_clock.py` with a disposable copy per design. Start with the older schedule, change the policy, prompt or compiler source, and time validation separately. Record the command, discrepancies and evidence in the prompts. The clock records self-reported events. It does not verify edits. Use the unchanged original repository for the reported replay.

### Expanded Project B evidence

The dashboard and offline replay include the completed three-seed comparison. No API key is required. The earlier small sample and ten-seed local study remain separately labelled in RESULTS_B.md. The 102 recorded responses in evidence/expanded were collected before adding them to the manifest. baseline.json preserves the original input manifest. Keep the repository private. The saved prompts contain projected public service records and synthetic test data.

## Rehearsal evidence

Run `python replay_migration.py` to check the three saved sessions. This is included in `python reproduce.py --verify`. For a fresh optional exercise, `python guided_migration.py` writes a new local log in runs/. It cannot change the bundled results. See the final section of RESULTS_A.md for the tasks and timing limits. The historical analysis/replay_log.txt predates the expanded experiments. The current command includes the additional checks.
