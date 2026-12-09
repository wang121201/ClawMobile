# ClawMobile Expanded15 experiments

Start here for the workload, routing policies, data, and offline verification behind **ClawMobile – Research Presentation – Consolidated (2026-12-06)**. The study asks how delegating grounded UI calls changes task completion, model traffic, and latency relative to a pure DSV4-Flash agent. The review bundle can be checked without a phone, a provider account, or model calls; it is not a live experiment release.

[Plan and configurations](#experiment-design) · [Results and denominators](#how-to-read-the-results) · [Selector sensitivity](#selector-sensitivity-two-ui24-studies) · [Historical and supporting studies](#related-results-and-slide-map) · [Reproduction limits](#reproduction-and-review-boundary)

| Start here | What it contains |
| --- | --- |
| [main-cells.csv](main-cells.csv) | 300 original outcome rows: 60 planned inputs per presentation group. Numeric service and latency fields are included only for the published comparison slices. |
| [calendar-retest.csv](calendar-retest.csv) | Eight separately dispatched Pure DSV4 retest rows, with task check, whole-run status, and restoration evidence separated. |
| [replay-decisions.csv](replay-decisions.csv) | 225 anonymous model–prefix verdicts (45 prefixes × five models), without prompt, response, tool, or argument content. |
| [selector-sensitivity.csv](selector-sensitivity.csv) | 144 redacted task rows: two FSM interfaces × three selectors × the same 24 inputs, with separate checker and whole-run outcomes, request and token coverage, and task latency. |
| [supporting-results.json](supporting-results.json) | Public 60-cell plan, slide 16 role and tool counts, historical registry, replay, and sensitivity summaries. |
| [verify_panel.py](verify_panel.py) | Standard-library verifier for the fixed workload, main-panel results, and selector-sensitivity tables. |

```sh
cd docs/research/clawmobile-expanded15
python3 verify_panel.py
```

The public `expanded15_plan` in [supporting-results.json](supporting-results.json) comes from ClawMobile revision `44507c459700a179c86e4a2b1349e5d7fcbc7ee4`. It preserves only task IDs, levels, case indices by repetition, and level rotation. The verifier does not read the live configuration. The [task implementations](../../../clawmobile-router-test-kit/clawbench-runtime/tasks) define the task inputs and original program checks. The [Router Test Kit guide](../../../clawmobile-router-test-kit/PROJECT_GUIDE_AND_RESULTS.md) covers the historical experiments; its group labels are not the presentation labels below.

## Experiment design

Expanded15 has 15 tasks, three per level. Each group uses the same four rounds of 15 tasks; the plan rotates the starting level by round and supplies the original case index per task and repetition. The dataset joins on `(task_id, case_index, repetition)`. The `schedule` column is the frozen workload position, not proof that all historical arms ran in that order or on the same date.

A cell is an end-to-end Android task. Setup establishes the case fixture; ClawMobile gets a fresh session and submits real tool actions; the original checker reads the resulting state; teardown and capture close the cell. An agent's own declaration does not score the task. A positive task check can coexist with failed restoration or capture. This is why both outcomes are preserved.

The routed configurations decide whether to use a bounded UI call before handing work to the cloud agent. A finite-state machine (FSM) tracks evidence from actual tools and their returns. Scoped context supplies the relevant goal, current UI evidence, recent action/return, and an allowed tool or tool menu. Validation rejects stale or ambiguous targets; optional repair binds a parameter only when its source is uniquely established. A call that cannot be executed safely falls back to DSV4-Flash. A selector dispatch is not proof of task progress or one avoided cloud call.

| Presentation ID | Router / selection policy | Selector service | Main agent / fallback |
| --- | --- | --- | --- |
| **G0** | Pure direct; no Router, Filter, selector, or repair | None | DSV4-Flash via FreeInference |
| **G1** | Static FSM chooses one exact tool; selector supplies arguments; bounded repair | FreeInference-hosted Qwen3.6-35B | DSV4-Flash via FreeInference. This is historical **G4-Explicit-Binary-Tool**, not the September G4 repair retest. |
| **G2** | Static FSM supplies the eligible UI tool menu; selector chooses name and arguments; bounded repair | Self-hosted XMU Llama 3 8B | DSV4-Flash |
| **G3** | Tiny Transformer predicts UI presence; the FSM still gates and supplies the same tool menu; same repair contract as G2 | Self-hosted XMU Llama 3 8B | DSV4-Flash |
| **G4** | ClawMobile adaptation of MTRouter: history/backend value selects a backend; Qwen proposes a scoped call; ordinary validation and fallback stay in place | FreeInference-hosted Qwen3.6-35B | DSV4-Flash; the recorded campaign changes to dual FreeInference from schedule 046. Not the author's original benchmark or model pool. |

XMU is a self-hosted network service, not inference on the phone. Hosted Qwen is external even when it serves the logical-local role. DSV4-Flash is one display model label; service and collection window remain part of experiment provenance. These arms have aligned inputs and an original-checker scoring contract, but do not form a single time- and device-controlled causal trial.

## How to read the results

| Cohort | Denominator | What can be checked |
| --- | ---: | --- |
| Full task outcomes (slide 14) | 60 planned cells per arm | Whole-run successes: G0 **44**, G1 **52**, G2 **49**, G3 **53**, G4 **39**. Original-checker passes: **44, 52, 55, 56, 45**. |
| Common five-policy comparison (slide 17) | The same **41** inputs in every arm | All included rows have complete service/latency receipts for this comparison. Whole-run wins are **32, 34, 37, 36, 35**. External requests are **927, 674, 743, 788, 1,149**. |
| G0–G4 pair for the fee exhibit (slide 15) | The same **46** inputs in G0 and G4 | Complete metering for the paired fee readout, not the five-arm intersection. Historical DSV4 fee estimate: **$0.522 vs $0.467**; this excludes Qwen and value-model costs. |
| G0 calendar follow-up (slides 14 and 21) | **8** selected calendar inputs, Pure G0 only | **4/8** original-checker passes; **2/8** whole-run successes. L5-04 passes **4/4**, L3-02 **0/4**. G1 and the other 52 were not rerun; historical G0 and G1 remain **44/60** and **52/60**. |

All five arms dispatched 60 inputs. G4 did not have complete metering for 14 of them (seven infrastructure failures, six capture-unverified cells, one timeout). Five additional G2 inputs within the G4 46-key set lack the complete receipts required here. This yields `60 - 14 - 5 = 41` for the five-way table. It is a complete-case comparison, not a success-only filter and not the overall completion-rate denominator. A G2 cell excluded from the paired metering table may still have a trustworthy task check in the full panel.

In the calendar follow-up, stock tools and the original checker were first verified against the same writable Google test calendar using success and near-miss controls. The agent wrote to that calendar on seven of eight retest inputs. The first-pass infrastructure statuses on schedules 015, 020 and 027 remain unchanged; all eight later had two matching restoration readbacks. The missing whole-cell times on three rows are not zeros. This selected follow-up diagnoses a confound; it does not isolate a routing effect.

### Slide 15: full-arm DSV4 fee estimates

The G0–G3 rows price observed DSV4-Flash token usage across each arm's **60-cell campaign**, not just its successful cells. The denominator for **USD per success** is the number of whole-run `SUCCESS` cells, not 60 and not the number of original-checker passes. The G0 row is the current Pure Direct run (44 whole-run successes), not the earlier 48/60 retest.

| Group | Archived usage source (not bundled) | Cached input tokens | Uncached input tokens | Output tokens | Whole-run successes / 60 | DSV4 fee | USD / success |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| G0 | `mtr-pure-final/evidence.json`, `pure60`: native Pure DSV4-Flash usage rollup | 52,397,312 | 2,649,068 | 211,856 | 44/60 | $0.682 | $0.0155 |
| G1 | `g4_ppt_counts.py`, `roles.cloud_agent`: 606 DSV4 calls joined to the historical `G4-Explicit-Binary-Tool` canonical 60-cell index | 21,956,096 | 2,651,861 | 79,311 | 52/60 | $0.511 | $0.0098 |
| G2 | `fee-evidence.json`, `static.offpeak`: 1,334 terminal DSV4 usage receipts joined to static-FSM routes (388 direct, 946 fallback) | 63,844,608 | 2,951,206 | 110,373 | 49/60 | $0.700 | $0.0143 |
| G3 | Archived Transformer panel, `T.fee`: usage rollup covering 1,383 DSV4 responses | 68,307,968 | 4,203,763 | 130,382 | 53/60 | $0.914 | $0.0172 |

The common historical tariff is **$0.003 cached input, $0.15 uncached input, and $0.60 output per million tokens**. Compute `fee_usd = (cached_input * 0.003 + uncached_input * 0.15 + output * 0.60) / 1_000_000`, then divide the unrounded result by the whole-run success count. Round the displayed components and totals separately. These are DSV4 estimates at one reference tariff, not provider invoices or total system costs; hosted Qwen, XMU Llama and router computation are not priced here.

**What can be reproduced:** [main-cells.csv](main-cells.csv) verifies the four success denominators. The full-arm token counts themselves can only be checked against the archived usage sources above; the table preserves those aggregates so the fee arithmetic can be checked, but the submitted CSV cannot regenerate the 60-cell token totals, fee components, totals, or USD per success from individual cells. Its metering is limited to the five-arm **41-key** subset (slide 17) and the separate **46-key** G0/G4 comparison (slide 15, **$0.522 / $0.467**), which can be recomputed from the included rows. G4's slide 15 row uses only its 46 sealed cells and 39 whole-run successes; it is not a 60-cell fee total.

### Slide 16: execution counts

For each group, `full_panel_resource_summary` stores `call_roles` and `actions_full_panel` stores `by_tool`: G0–G3 cover 60 cells each; G4 covers its 46 sealed cells. Tool bins count delegated Android dispatches by type, not every tool call or a verified task effect. The aggregate G0–G3 breakdowns cannot be derived from the 41-cell CSV slice. G4's resource totals can also be checked against the 46 metered rows, but its tool-type split is available only as an aggregate.

G0 records 28 extra HTTP attempts. For G1 to G2, **all model evaluations** increase by **1,510** (1,194 → 2,704, including XMU); **external HTTP requests** increase by **140** (1,194 → 1,334). G4's value-model forwards are not HTTP calls. Use the same 41 inputs on slide 17 for the five-way comparison.

### Data contract

- `whole_run_status` preserves the scored success/failure, infrastructure failure, capture-unverified state, or timeout. `original_checker_status=UNAVAILABLE` means a trustworthy checker result is not carried by the source, **not** a model failure. Statuses in the calendar file refer to the new retest, not to the original panel.
- `common_41=1` identifies the same 41 keys in every group. `g0_g4_pair_46=1` applies only to G0 and G4. Numeric cells are blank outside the two exported metering slices; blanks mean not included, not zero traffic. Separately reported whole-panel resource totals in the supporting file are not a replay of the blank values.
- `logical` counts logical agent/controller turns under the source measurement. `external = dsv + hosted` counts external DSV4 and hosted selector HTTP requests. `all_models = external + xmu + value` additionally counts XMU inferences and MTR value-model forwards. Do not label CPU value-model forwards as HTTP requests. Actual in-band retry attempts can make physical requests exceed logical turns.
- `local` is an observed native dispatch. `fallback` is a cloud decision after selector use under the recorded policy, not every cloud call. `cache`, `uncache`, and `output` are DSV4 token categories for the paired cost table; they do not include hosted Qwen, XMU, or the value encoder. `wall` is elapsed cell time in seconds. The verifier uses linear interpolation for p50/p95 and the disclosed historical DSV4 rates, not actual bills or current pricing.
- The replay sheet uses release-local prefix IDs shared across the five model columns. `class_parsed` and `class_correct` refer to the separate UI/non-UI prompt. `strict_parse` and `strict_exact` require a directly parseable call. `parsed`, `tool`, and `exact` allow extraction of just one call from framing prose, without changing its name or arguments. An unparseable result remains in the denominator; `truncated` marks the output limit.

## Related results and slide map

| Slides | Supporting evidence and limits |
| --- | --- |
| **6–7: motivation** | Full-agent controls are separate deployments, not a randomized ranking. The matched next-action replay has 24 UI and 21 non-UI single-call targets across 13 tasks. Report UI/non-UI classification, tool name, full tool-plus-arguments and parse coverage separately. The older S10 full-history/72-tool replay is a distinct protocol; on its 107 UI turns DSV4 and Qwen35B had 42 and 43 strict exact calls. The 1.5B Level 1 run and the two full-agent context limits do not supply new Expanded15 scores. |
| **8–12: design evidence** | The historical DSV4 tool mix, successful-run adjacency graph, direct argument-reuse checks, and G2 transition ledger have separate denominators. Adjacency alone does not prove a dependency. Matching a fresh dump ID or a unique query-return center is stronger evidence for binding arguments, not proof the tap is intended. |
| **13–17: main systems** | Use the alias table above, the full-panel outcome rows, the 46/41 metering slices, and the separate calendar file. Slide 16 counts actual dispatches. G2's OCR fallbacks and native OCR errors are not task failures by themselves. |
| **18: learned gate** | The UI-presence shadow replay labels 1,333 of 1,758 observed prefixes. It is separate from model training/calibration/held-out splits, excludes 425 unlabeled turns, and does not prove safe eligibility or live savings. Only the Tiny Transformer was run as the formal learned gate. |
| **19–20: sensitivity** | Luna repair arms cover 60 inputs each; their fee estimates price OpenAI tokens only. Repair allowed eight local queries, but neither additional task win involved local execution. The scoped selector diagnostic has 16 positive and seven negative examples, is offline, and does not provide full-agent scores. Luna Responses effort results are a separate admitted 42-per-arm comparison, not complete 60-per-arm results. |
| **21: one-slide summary** | Read the 60-input task panel, 41-input service comparison and 8-input calendar follow-up separately. |

Present the current and historical results side by side, with the same column definitions where available: configuration, successes/planned, logical turns, external HTTP, all model evaluations, and whole-cell latency. Identify each measurement's cohort and denominator; leave unavailable or differently counted metrics blank or explicitly labeled. Use the current five-arm panel for the shared-input comparison and `historical_expanded15` for design history, including Filter, RouteClass, scope, repair, and full-agent references. PPT G1 and historical G4-Explicit reuse one run, not two observations. PPT G4 is MTRouter, not the historical G4 retest. Do not pool the results or infer a causal improvement across different windows. Five-task/50-cell, Full-L1, follow-up diagnostics, and independent benchmark reproductions are outside the main comparison.

## Selector sensitivity: two UI24 studies

This addendum is separate from the consolidated slide map and the Luna repair study. Both studies use the same 24 Expanded15 inputs: four frozen repetitions of L3-01, L3-05, L4-01, L4-02, L4-03 and L5-02. They retain a static FSM, scoped UI evidence, bounded repair, DSV4-Flash as the agent and fallback, and the original ClawBench program checker. **G1 (exact tool)** has the FSM pick one tool and the selector fill its arguments. **G2 (tool menu)** has the FSM supply the eligible UI tools and the selector choose the name and arguments. Compare selectors within each interface; do not pool the studies.

| Study | Selector | Whole-run success / 24 | Original checker pass / 24 | Failure / unverified / infra | Logical | HTTP attempts (DSV4 + selector) | Known input / output tokens | Usage coverage | Task p50 / p95 (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| G1 · exact tool | Qwen3.6-35B (historical reference) | 23/24 | 23/24 | 1 / 0 / 0 | 649 | 656 (323 + 333) | 17,775,058 / 52,662 | 656/656 | 85.4 / 211.0 |
| G1 · exact tool | Llama 3 8B | 16/24 | 19/24 | 3 / 1 / 4 | 892 | 907 (465 + 442) | 20,194,202 / 76,582 | 905/907 | 292.8 / 687.0 |
| G1 · exact tool | ToolAlpaca-7B | 18/24 | 20/24 | 3 / 2 / 1 | 953 | 970 (497 + 473) | 23,272,154 / 95,078 | 968/970 | 258.6 / 653.1 |
| G2 · tool menu | Qwen3.6-35B | 12/24 | 16/24 | 1 / 10 / 1 | 758 | 1,085 (516 + 569) | 22,716,653 / 84,154 | 1,065/1,085 | 460.2 / 2,520.0 |
| G2 · tool menu | Llama 3 8B (historical reference) | 16/24 | 21/24 | 3 / 0 / 5 | 803 | 1,218 (584 + 634) | 29,919,088 / 71,327 | 1,218/1,218 | 128.0 / 380.1 |
| G2 · tool menu | ToolAlpaca-7B | 16/24 | 16/24 | 8 / 0 / 0 | 784 | 1,562 (784 + 778) | 36,020,760 / 197,845 | 1,562/1,562 | 313.7 / 1,244.7 |

In G1, historical Qwen had the most checker passes. Among the later G1 runs, ToolAlpaca had one more checker pass than Llama. In G2, historical Llama had the most checker passes and the lowest observed latency. Qwen and ToolAlpaca each passed 16 checker cases; Qwen's four additional positive checks did not become whole-run successes because of evidence or cleanup problems. These are same-input comparisons, not causal rankings of the models: the historical references were not rerun in the newer window. The G2 Llama reference used the official DeepSeek API; the other rows used FreeInference for DSV4-Flash. Qwen inference was also hosted by FreeInference; Llama and ToolAlpaca used self-hosted XMU vLLM, not on-phone inference.

**How to read the export.** The key is `(task_id, case_index, repetition)`; `slot` indexes that shared 24-input grid, while `schedule` is the position in each original source. All planned inputs contribute to the status counts and observed service/latency totals. HTTP attempts include requests without a returned status. Role-specific `*_usage` counts show coverage; token sums with incomplete coverage are observed lower bounds, not zero-filled totals. The observed logical turns are source proxy turns for the historical G1 reference and recorded relay decisions for the other rows. Task latency is from submission to the agent's terminal reply, excluding fixture setup, verification, and teardown; p95 uses nearest rank. This is distinct from the main panel's whole-cell timing. If a comparison requires all three whole-run seals, there are 19 paired inputs in G1 and 11 in G2; neither subset replaces the /24 denominator.

**Evidence.** The two historical subsets join the G1 canonical exact-tool index and G2 native tool-origins audit to their run-bound checker and timing records. The four newer arms use first-dispatch records, native result and restoration receipts, and per-role request receipts. `evidence_gap` records only finite, redacted categories (including overlapping problems); it never changes the original outcome. For G2 Qwen, 13 cells are fully sealed: six of the remaining rows first failed transport audit, three first lacked the native tool list, one lacked a native tool return, and one failed cleanup. Two later matching restoration reads do not upgrade these verdicts. Historical G1 does not export a two-readback field.

## Reproduction and review boundary

The offline script checks the 60-cell outcomes, slides 16–17, the separate 46-cell fee comparison, the calendar follow-up, and the five-model replay tallies. It also checks the two UI24 grids, verifies historical outcomes against the main panel, and recomputes the tables from the sanitized per-cell rows. It runs with Python's standard library even if this directory is copied outside the repository. It cannot rescore raw model output, validate app side effects, or recreate the devices. The pinned kit's [phone-native runbook](../../../clawmobile-router-test-kit/PHONE_NATIVE_RUNBOOK.md) is a separate reference for authorized live runs, not a requirement to rerun these cells.

The bundle uses an allowlist. It does not include raw prompts, tool arguments or returns, recordings, screenshots, account data, application state, provider responses, credentials, native run IDs, or device topology. Original artifacts remain in the research archive. Before sharing any additional traces, review them separately against the repository's [privacy and artifact policy](../../../CONTRIBUTING.md#privacy-and-artifacts).
