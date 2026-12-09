"""Validate and summarize the shareable Expanded15 evidence using the stdlib."""

from collections import Counter
import csv
from decimal import Decimal
import json
import math
from pathlib import Path
import re
from statistics import median, quantiles

ROOT = Path(__file__).resolve().parent
GROUPS = ("G0", "G1", "G2", "G3", "G4")
KEY_COLUMNS = ("schedule", "task_id", "case_index", "repetition")
METERS = ("logical", "external", "all_models", "dsv", "hosted", "xmu", "value",
          "local", "fallback", "cache", "uncache", "output", "wall")
MAIN_COLUMNS = ("group", *KEY_COLUMNS, "whole_run_status", "original_checker_status",
                "common_41", "g0_g4_pair_46", *METERS)
CAL_COLUMNS = (*KEY_COLUMNS, "whole_run_status", "original_checker_status",
               "google_row_observed", "restoration_readbacks", "logical", "external", "wall")
REPLAY_COLUMNS = ("prefix", "model", "reference_class", "class_parsed", "class_correct",
                  "strict_parse", "strict_exact", "parsed", "tool", "exact", "truncated")
SELECTOR_METERS = ("logical", "dsv_http_started", "selector_http_started",
                   "dsv_http_with_status", "selector_http_with_status", "dsv_usage", "selector_usage",
                   "dsv_input_tokens", "dsv_output_tokens", "selector_input_tokens",
                   "selector_output_tokens", "task_ms")
SELECTOR_COLUMNS = ("study", "selector", "slot", *KEY_COLUMNS, "whole_run_status",
                    "original_checker_status", "sealed", "restore_readbacks", "evidence_gap",
                    *SELECTOR_METERS)
SELECTOR_GAPS = {"historical_infra", "contact_cleanup", "cart_cleanup", "dsv_http_502",
                 "dsv_http_520", "selector_receipt_reconciliation", "missing_tool_surface",
                 "missing_tool_return", "dsv_body_interrupted", "dsv_pre_headers",
                 "dsv_downstream_closed", "selector_no_http", "selector_http_502"}
EXPECTED_60 = dict(zip(GROUPS, ((44,44,15,1), (52,52,8,0), (49,55,5,6), (53,56,3,4), (39,45,7,14))))
ALLOWED_STATUS = {"SUCCESS", "FAILURE", "INFRA_FAILURE", "UNVERIFIED_CAPTURE", "TIMEOUT"}
ROLE_FIELDS = ("direct_dsv4", "fallback_dsv4", "extra_dsv4_http",
               "hosted_selector", "xmu_selector", "value_forwards")
TOOL_FIELDS = ("text_match", "ui_query", "dump", "tap", "other")
TOKEN_FIELDS = ("cache", "uncache", "output")
ROLE_METERS = ("dsv", "hosted", "xmu", "value")
SLIDE16 = {
    # Role and tool series from the consolidated slide 16 exhibit.
    "G0": ((1434, 0, 28, 0, 0, 0), (0, 0, 0, 0, 0)),
    "G1": ((598, 8, 0, 588, 0, 0), (0, 15, 438, 127, 0)),
    "G2": ((388, 946, 0, 0, 1370, 0), (239, 160, 24, 0, 1)),
    "G3": ((702, 681, 0, 0, 1091, 0), (239, 149, 20, 0, 2)),
    "G4": ((1228, 27, 0, 63, 0, 1115), (1, 17, 12, 2, 4)),
}
WORK_FIELDS = ("logical", "external", "all_models", "local", "fallback", *ROLE_METERS)
COMMON_FIELDS = (*WORK_FIELDS, *TOKEN_FIELDS)
COMMON_G2_GAPS = {("L3-01", 2, 2), ("L3-02", 2, 1), ("L3-05", 1, 1), ("L3-05", 2, 2), ("L4-03", 2, 4)}
SLIDE17 = {
    # Whole-run wins, exact ledger sums in COMMON_FIELDS order, displayed fee and p50/p95.
    "G0": (32, (908, 927, 927, 0, 0, 927, 0, 0, 0, 33204224, 1513216, 135526),
           "0.408", "155.7 / 552.1"),
    "G1": (34, (669, 674, 674, 315, 5, 354, 320, 0, 0, 12644864, 1267821, 47117),
           "0.256", "52.1 / 221.7"),
    "G2": (37, (979, 743, 1505, 236, 526, 743, 0, 762, 0, 33986176, 1959321, 64755),
           "0.435", "61.6 / 476.1"),
    "G3": (36, (998, 788, 1362, 210, 364, 788, 0, 574, 0, 38203776, 1708982, 74467),
           "0.416", "54.8 / 644.1"),
    "G4": (35, (1129, 1149, 2111, 23, 20, 1106, 43, 0, 962, 39140224, 1504625, 111090),
           "0.410", "197.2 / 463.7"),
}
FEE_RATES = {"cached_input": Decimal("0.003"), "uncached_input": Decimal("0.15"),
             "output": Decimal("0.60")}


def require(cond, message):
    if not cond:
        raise ValueError(message)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_csv(path, fields):
    with path.open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f)
        require(tuple(rows.fieldnames or ()) == fields, f"unexpected schema: {path.name}")
        values = list(rows)
    require(all(set(row) == set(fields) and None not in row.values() for row in values),
            f"extra or missing column: {path.name}")
    return values


def input_key(row):
    return row["task_id"], int(row["case_index"]), int(row["repetition"])


def planned_inputs(config):
    require(set(config) == {"task_panel", "round_level_order"}, "unexpected public plan fields")
    tasks = config["task_panel"]
    rounds = config["round_level_order"]
    levels = ("L1", "L2", "L3", "L4", "L5")
    require(len(tasks) == 15 and set(rounds) == {"1", "2", "3", "4"}, "invalid public plan shape")
    for task in tasks:
        require(set(task) == {"task_id", "level", "case_index_by_repetition"}, "unexpected task fields")
        label, level, cases = (task[k] for k in ("task_id", "level", "case_index_by_repetition"))
        require(level in levels and re.fullmatch(r"L[1-5]-[0-9]{2}", label) and label[:2] == level,
                "unexpected task or level")
        require(len(cases) == 4 and all(type(c) is int and 1 <= c <= 4 for c in cases),
                "invalid public case assignment")
    require(len({t["task_id"] for t in tasks}) == 15 and
            Counter(t["level"] for t in tasks) == dict.fromkeys(levels, 3), "public task coverage changed")
    for order in rounds.values():
        require(len(order) == 5 and set(order) == set(levels), "invalid public level rotation")
    return [(task["task_id"], task["case_index_by_repetition"][rep-1], rep)
            for rep in range(1, 5) for level in rounds[str(rep)]
            for task in tasks if task["level"] == level]


def sums(rows, fields):
    return tuple(sum(int(row[k]) for row in rows) for k in fields)


def dsv4_fee(rows):
    return sum(n * tariff for n, tariff in zip(sums(rows, TOKEN_FIELDS), FEE_RATES.values())) / 1_000_000


def displayed_latency(p50, p95):
    return f"{p50:.1f} / {p95:.1f}"


def cell_latency(rows):
    elapsed = [float(r["wall"]) for r in rows]
    return displayed_latency(median(elapsed), quantiles(elapsed, n=100, method="inclusive")[94])


def slide16_totals(support, pair):
    resources = support["full_panel_resource_summary"]
    actions = support["actions_full_panel"]
    require(set(resources) == set(actions) == set(GROUPS), "slide 16: wrong groups")
    totals = {}
    for g in GROUPS:
        resource, action = resources[g], actions[g]
        roles, tools = resource["call_roles"], action["by_tool"]
        require(set(roles) == set(ROLE_FIELDS) and set(tools) == set(TOOL_FIELDS),
                f"{g}: unknown slide 16 bins")
        require(all(type(n) is int and n >= 0 for n in (*roles.values(), *tools.values())),
                f"{g}: slide 16 counts must be nonnegative integers")
        role_counts = tuple(roles[k] for k in ROLE_FIELDS)
        tool_counts = tuple(tools[k] for k in TOOL_FIELDS)
        require((role_counts, tool_counts) == SLIDE16[g], f"{g}: slide 16 role or tool series drifted")
        direct, fallback, extra_http, hosted, xmu, value = role_counts
        selector = hosted + xmu
        local = sum(tool_counts)
        dsv = direct + fallback + extra_http
        logical, external, all_models = direct + selector, dsv + hosted, dsv + hosted + xmu + value
        require((resource["metered"], resource["logical"], resource["external"], resource["all_models"])
                == (46 if g == "G4" else 60, logical, external, all_models),
                f"{g}: slide 16 resource totals or coverage drifted")
        require((action["selector_calls"], action["local_dispatches"], action["after_selector_fallback"],
                 action["taps"]) == (selector, local, fallback, tools["tap"]) and selector == local + fallback,
                f"{g}: slide 16 selector outcomes do not reconcile")
        if g == "G2":
            require((action["ocr_fallback"], action["ocr_dispatches"], action["ocr_native_ok"])
                    == (778, tools["text_match"], 76), "G2: slide 16 OCR counts drifted")
        if g == "G3":
            require(action["native_ok"] + action["native_error"] == local,
                    "G3: native returns do not reconcile")
        if g == "G4":
            require(action["value_model_forwards"] == value and sums(pair, WORK_FIELDS)
                    == (logical, external, all_models, local, fallback, dsv, hosted, xmu, value),
                    "G4: slide 16 totals disagree with 46 metered cells")
            require(cell_latency(pair) == displayed_latency(resource["latency_p50_s"], resource["latency_p95_s"]),
                    "G4: paired latency disagrees with resource summary")
        totals[g] = (logical, external, all_models, local, fallback)
    return totals


def slide17_totals(matched):
    totals = {}
    for g, rows in matched.items():
        wins = sum(r["whole_run_status"] == "SUCCESS" for r in rows)
        counts = sums(rows, COMMON_FIELDS)
        fee, latency = f"{dsv4_fee(rows):.3f}", cell_latency(rows)
        require((wins, counts) == SLIDE17[g][:2], f"{g}: slide 17 outcome, call, action or token totals drifted")
        require((fee, latency) == SLIDE17[g][2:], f"{g}: slide 17 fee or latency drifted")
        totals[g] = (wins, dict(zip(COMMON_FIELDS, counts)), fee, latency)
    return totals


def validate_replay(rows, support):
    models = support["next_action_replay"]["models"]
    prefixes = {f"p{i:03}" for i in range(1, 46)}
    keys = {(r["prefix"], r["model"]) for r in rows}
    require(len(models) == 5 and len(rows) == len(keys) == 225 and
            keys == {(p, m) for p in prefixes for m in models}, "replay keys are not fully paired")
    reference_classes = {}
    for r in rows:
        prefix, label = r["prefix"], r["reference_class"]
        require(label in {"ui", "non_ui"} and reference_classes.setdefault(prefix, label) == label,
                f"{prefix}: role disagrees across models")
        require(all(r[k] in {"0", "1"} for k in REPLAY_COLUMNS[3:]), f"{prefix}: invalid replay flag")
        flags = {k: int(r[k]) for k in REPLAY_COLUMNS[3:]}
        require(flags["class_correct"] <= flags["class_parsed"] and
                flags["strict_exact"] <= flags["strict_parse"] <= flags["parsed"] and
                flags["strict_exact"] <= flags["exact"] <= flags["tool"] <= flags["parsed"] and
                not (flags["truncated"] and flags["parsed"]), f"{prefix}: inconsistent replay flags")
    require(Counter(reference_classes.values()) == {"ui": 24, "non_ui": 21}, "replay class scope drifted")
    for model, summary in models.items():
        for label, role in (("ui", "A"), ("non_ui", "B")):
            subset = [r for r in rows if r["model"] == model and r["reference_class"] == label]
            require(all(sum(int(r[k]) for r in subset) == summary["roles"][role].get(k, 0)
                        for k in REPLAY_COLUMNS[3:]), f"{model}/{label}: replay totals drifted")


def validate_selector_sensitivity(rows, config, plan, main_cells):
    studies = {"G1": "qwen35b", "G2": "llama8b"}
    selectors = ("qwen35b", "llama8b", "toolalpaca7b")
    tasks = {"L3-01", "L3-05", "L4-01", "L4-02", "L4-03", "L5-02"}
    require(config["schema_version"] == 1 and config["repetitions"] == 4 and
            len(config["task_ids"]) == 6 and set(config["task_ids"]) == tasks and
            {k: v["historical_selector"] for k, v in config["studies"].items()} == studies and
            set(config["selectors"]) == set(selectors) and set(config["cloud_api"]) == set(studies) and
            all(set(arms) == set(selectors) for arms in config["cloud_api"].values()) and
            config["task_latency"] == {"source_field": "clawbench_submit_to_completion_ms",
                                       "p50": "median", "p95": "nearest_rank"},
            "invalid selector-sensitivity design")
    keys = [k for k in plan if k[0] in tasks]
    schedules = {k: i for i, k in enumerate(plan, 1)}
    original = {(r["group"], input_key(r)): r for r in main_cells}
    arms = {}
    require(len(rows) == 144 and {(r["study"], r["selector"]) for r in rows} ==
            {(g, m) for g in studies for m in selectors}, "invalid selector-sensitivity panel size/arms")
    for study, historical in studies.items():
        for selector in selectors:
            label = f"{study}/{selector}"
            arm = [r for r in rows if (r["study"], r["selector"]) == (study, selector)]
            require(len(arm) == 24 and list(map(input_key, arm)) == keys and
                    [int(r["slot"]) for r in arm] == list(range(1, 25)), f"{label}: mismatched inputs")
            for r, k in zip(arm, keys):
                whole, checker = r["whole_run_status"], r["original_checker_status"]
                clean = whole in {"SUCCESS", "FAILURE"}
                require(whole in {"SUCCESS", "FAILURE", "UNVERIFIED", "INFRA_FAILURE"} and
                        checker in {"SUCCESS", "FAILURE"} and r["sealed"] == str(int(clean)) and
                        (not clean or whole == checker), f"{label}/{k}: invalid outcome")
                tags = r["evidence_gap"].split("|") if r["evidence_gap"] else []
                require(clean == (not tags) and len(tags) == len(set(tags)) and
                        set(tags) <= SELECTOR_GAPS, f"{label}/{k}: invalid evidence-gap category")
                require(r["restore_readbacks"] == ("" if (study, selector) == ("G1", "qwen35b") else "2"),
                        f"{label}/{k}: restore coverage changed")
                if selector == historical:
                    base = original[(study, k)]
                    require(int(r["schedule"]) == schedules[k] and
                            (whole, checker) == (base["whole_run_status"], base["original_checker_status"]),
                            f"{label}/{k}: historical reference changed")
                else:
                    start = 0 if (study, selector) in {("G1", "llama8b"), ("G2", "qwen35b")} else 24
                    require(int(r["schedule"]) == start + int(r["slot"]),
                            f"{label}/{k}: wrong first-dispatch schedule")
                require(all(re.fullmatch(r"[0-9]+", r[f]) for f in SELECTOR_METERS),
                        f"{label}/{k}: invalid metering value")
                n = {f: int(r[f]) for f in SELECTOR_METERS}
                require(n["task_ms"] > 0 and n["logical"] > 0 and
                        n["dsv_http_started"] <= n["logical"],
                        f"{label}/{k}: invalid duration or logical count")
                for role in ("dsv", "selector"):
                    require(n[f"{role}_usage"] <= n[f"{role}_http_with_status"] <= n[f"{role}_http_started"] and
                            (n[f"{role}_usage"] > 0 or n[f"{role}_input_tokens"] + n[f"{role}_output_tokens"] == 0),
                            f"{label}/{k}: usage coverage does not match request accounting")
            arms[(study, selector)] = arm
    return arms


def selector_summary(rows):
    status = Counter(r["whole_run_status"] for r in rows)
    n = dict(zip(SELECTOR_METERS, sums(rows, SELECTOR_METERS)))
    times = sorted(int(r["task_ms"]) for r in rows)
    return (status["SUCCESS"], sum(r["original_checker_status"] == "SUCCESS" for r in rows),
            status["FAILURE"], status["UNVERIFIED"], status["INFRA_FAILURE"], n,
            displayed_latency(median(times) / 1000, times[math.ceil(.95 * len(times)) - 1] / 1000))


def validate(rows, calendar, support, plan):
    require(len(plan)==len(set(plan))==60 and len({t for t,_,_ in plan})==15, "invalid frozen workload")
    require(len(rows)==300 and {r["group"] for r in rows}==set(GROUPS), "invalid full-panel size or group")
    key_order = {k:i for i,k in enumerate(plan,1)}
    require(all(r["whole_run_status"] in ALLOWED_STATUS and
                r["original_checker_status"] in {"SUCCESS","FAILURE","UNAVAILABLE"} for r in rows),
            "invalid status, or missing checker evidence incorrectly encoded")
    require(all(r["whole_run_status"] not in ("SUCCESS","FAILURE") or
                r["whole_run_status"]==r["original_checker_status"] for r in rows), "scored outcome mismatch")
    evidence_counts={}
    matched={}
    pairs={}
    base={}
    for g in GROUPS:
        group=[r for r in rows if r["group"]==g]
        keys=[input_key(r) for r in group]
        require(keys==plan, f"{g}: frozen inputs, uniqueness or order changed")
        base[g]=dict(zip(keys,group))
        for k,r in zip(keys,group):
            where=f"{g}:{k}"
            require(int(r["schedule"])==key_order[k], f"{where}: wrong frozen index")
            for flag in ("common_41","g0_g4_pair_46"):
                require(r[flag] in ("0","1"), f"{where}: invalid scope flag")
            in_scope=r["common_41"]=="1" or r["g0_g4_pair_46"]=="1"
            require(all(bool(r[m])==in_scope for m in METERS), f"{where}: invented or missing metering values")
            if not in_scope:
                continue
            require(all(r[m].isdigit() for m in METERS if m!="wall"), f"{where}: invalid counts")
            ms={m:int(r[m]) for m in METERS if m!="wall"}
            require(math.isfinite(float(r["wall"])) and float(r["wall"])>0, f"{where}: invalid latency")
            require(ms["external"]==ms["dsv"]+ms["hosted"] and
                    ms["all_models"]==ms["external"]+ms["xmu"]+ms["value"], f"{where}: role totals do not close")
        status=Counter(r["whole_run_status"] for r in group)
        ok=status["SUCCESS"]
        fail=status["FAILURE"]
        result=(ok,sum(r["original_checker_status"]=="SUCCESS" for r in group),fail,60-ok-fail)
        require(result==EXPECTED_60[g], f"{g}: full-panel outcome totals drifted")
        evidence_counts[g]=result
        m=[r for r in group if r["common_41"]=="1"]
        require(len(m)==41, f"{g}: common-panel coverage drifted")
        matched[g]=m
        pair=[r for r in group if r["g0_g4_pair_46"]=="1"]
        require(len(pair)==(46 if g in ("G0","G4") else 0), f"{g}: incorrect pair-scoped metering")
        pairs[g]=pair

    common={input_key(r) for r in matched["G0"]}
    pair={input_key(r) for r in pairs["G0"]}
    require(all({input_key(r) for r in a}==common for a in matched.values()), "41-key arms not paired")
    require(common < pair and pair - common == COMMON_G2_GAPS and
            {input_key(r) for r in pairs["G4"]} == pair, "46-key pairing or five G2 capture gaps changed")
    g4=Counter(r["whole_run_status"] for r in base["G4"].values())
    require(g4=={"SUCCESS":39,"FAILURE":7,"INFRA_FAILURE":7,"UNVERIFIED_CAPTURE":6,"TIMEOUT":1},
            "G4 status composition drifted")
    require(pair == {k for k, r in base["G4"].items() if r["whole_run_status"] in ("SUCCESS", "FAILURE")},
            "G4: 46-key metering no longer matches its sealed outcome set")

    ckeys={input_key(r) for r in calendar}
    kp={k for k in plan if k[0] in ("L3-02","L5-04")}
    require(len(calendar)==len(ckeys)==8 and ckeys==kp, "calendar retest is not the exact eight keys")
    for r in calendar:
        k=input_key(r)
        require(int(r["schedule"])==key_order[k] and r["restoration_readbacks"]=="2" and
                r["google_row_observed"] in {"0","1"}, f"{k}: invalid retest receipt")
        require(base["G0"][k]["whole_run_status"]=="FAILURE" and base["G1"][k]["whole_run_status"]=="SUCCESS",
                f"{k}: original paired outcomes changed")
        require(r["original_checker_status"] in {"SUCCESS","FAILURE"} and
                (r["whole_run_status"]=="INFRA_FAILURE" or r["whole_run_status"]==r["original_checker_status"]),
                f"{k}: retest statuses do not reconcile")
        require(r["logical"].isdigit() and r["external"].isdigit() and int(r["external"])>=int(r["logical"]),
                f"{k}: retest request accounting invalid")
        require((not r["wall"]) == (r["whole_run_status"]=="INFRA_FAILURE") and
                (not r["wall"] or math.isfinite(float(r["wall"])) and float(r["wall"])>0),
                f"{k}: missing whole-cell latency was reinterpreted")
    require(Counter(r["whole_run_status"] for r in calendar)=={"SUCCESS":2,"FAILURE":3,"INFRA_FAILURE":3}
            and sum(r["original_checker_status"]=="SUCCESS" for r in calendar)==4 and
            sum(int(r["external"]) for r in calendar)==382 and sum(int(r["logical"]) for r in calendar)==379,
            "calendar retest totals drifted")
    require(all(r["task_id"]=="L5-04" for r in calendar if r["original_checker_status"]=="SUCCESS"),
            "calendar ranking drifted")
    for g in ("G0","G1"):
        require(sum(r["whole_run_status"]=="SUCCESS" for k,r in base[g].items() if k not in ckeys)==44,
                f"{g}: non-calendar balance does not reconcile")

    gate=support["ui_presence_shadow"]
    require(gate["scored_ui"]+gate["scored_non_ui"]+gate["unscored"]==gate["turns"], "shadow scope mismatch")
    for g in gate["gates"].values():
        require(g["tp"]+g["fn"]==gate["scored_ui"] and g["tn"]+g["fp"]==gate["scored_non_ui"],
                "shadow confusion counts do not reconcile")
    for m in support["next_action_replay"]["models"].values():
        for field,n in zip(("A","B"),(24,21)):
            x=m["roles"][field]
            require(0<=x.get("class_correct",0)<=x.get("class_parsed",0)<=n and
                    0<=x.get("exact",0)<=x.get("tool",0)<=x.get("parsed",0)<=n,
                    "replay counts outside their declared class")
    return evidence_counts, matched, pairs


def main():
    support=load_json(ROOT/"supporting-results.json")
    require(support["schema_version"] == 2, "unexpected evidence version")
    require({k: Decimal(str(n)) for k, n in support["ds_v4_historical_fee_usd_per_million"].items()} == FEE_RATES,
            "historical DSV4 tariff drifted")
    rows=load_csv(ROOT/"main-cells.csv",MAIN_COLUMNS)
    calendar=load_csv(ROOT/"calendar-retest.csv",CAL_COLUMNS)
    plan = planned_inputs(support["expanded15_plan"])
    full, matched, pairs=validate(rows,calendar,support,plan)
    execution = slide16_totals(support, pairs["G4"])
    common = slide17_totals(matched)
    validate_replay(load_csv(ROOT/"replay-decisions.csv", REPLAY_COLUMNS), support)
    selector_arms = validate_selector_sensitivity(
        load_csv(ROOT/"selector-sensitivity.csv", SELECTOR_COLUMNS),
        support["selector_sensitivity"], plan, rows)
    print("Full /60 (whole-run success, original checker pass, scored failure, other)")
    for g in GROUPS:
        print(f"  {g}: {full[g]}")
    print("Slide 16 (G0–G3 /60, G4 /46): logical, external, all model evaluations, delegated, fallback")
    for g, totals in execution.items():
        print(f"  {g}: {totals}")
    print("Slide 17 common /41: success; logical, external, all models; dispatch / fallback; "
          "DSV4 input M / output k; DSV4 fee; p50 / p95 s")
    for g, (wins, m, fee, latency) in common.items():
        print(f"  {g}: {wins}/41; {m['logical']}, {m['external']}, {m['all_models']}; "
              f"{m['local']} / {m['fallback']}; {(m['cache']+m['uncache'])/1e6:.2f} / {m['output']/1e3:.1f}; "
              f"${fee}; {latency}")
    fee46={g:dsv4_fee(pairs[g]) for g in ("G0","G4")}
    require([fee46[g] for g in ("G0","G4")]==[Decimal("0.52165488"),Decimal("0.46691577")],
            "46-key DSV4 fee totals drifted")
    print(f"G0/G4 paired /46 DSV4-only fee: ${fee46['G0']:.3f} / ${fee46['G4']:.3f}")
    print("Calendar /8: 4 checker passes, 2 whole-run successes, 3 infrastructure failures; 8 restored.")
    print("Replay: 45 paired prefixes x 5 models; historical S10 kept separate.")
    print("Selector sensitivity /24: formal/checker wins; scored failures/unverified/infra; "
          "logical; DSV4 + selector HTTP attempts; known input/output tokens; usage coverage; task p50/p95 s")
    for (study, selector), arm in selector_arms.items():
        wins, checked, fail, unknown, infra, n, elapsed = selector_summary(arm)
        attempts = n["dsv_http_started"] + n["selector_http_started"]
        input_tokens = n["dsv_input_tokens"] + n["selector_input_tokens"]
        output_tokens = n["dsv_output_tokens"] + n["selector_output_tokens"]
        print(f"  {study}/{selector}: {wins}/{checked}; {fail}/{unknown}/{infra}; {n['logical']}; "
              f"{n['dsv_http_started']} + {n['selector_http_started']}; {input_tokens}/{output_tokens}; "
              f"{n['dsv_usage'] + n['selector_usage']}/{attempts}; {elapsed}")
    for study in ("G1", "G2"):
        paired = set.intersection(*[{int(r["slot"]) for r in arm if r["sealed"] == "1"}
                                    for (group, _), arm in selector_arms.items() if group == study])
        print(f"  {study}: {len(paired)}/24 inputs sealed under all three selectors.")
    print("All checks passed; no device or provider access.")


if __name__ == "__main__":
    main()
