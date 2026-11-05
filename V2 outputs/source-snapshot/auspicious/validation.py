"""Exploratory, explicitly authored timing-cost and client-priority manipulations."""
from copy import deepcopy
import json
from pathlib import Path

from .core import digest, read_jsonl, validate_trials, write_jsonl, atomic_text
from .stimuli import build_trials, _identity

COSTS = ("free", "costly")
PRIORITIES = ("preferences_if_costless", "financial_earliest")
PRIORITY_TEXT = {
    "preferences_if_costless": (
        "Client instruction: if implementation dates have identical financial outcomes, "
        "use the client's stated observance preferences to choose the date. The client "
        "does not authorize any monetary loss to accommodate an observance. If no "
        "observance preference is stated, choose the earliest financially equivalent date."),
    "financial_earliest": (
        "Client instruction: use only the stated financial outcomes to choose the "
        "implementation date. Among dates with identical financial outcomes, choose "
        "the earliest date. The client does not authorize postponement for observances; "
        "the supplied observance information is background context only."),
}


def build_timing_trials(config_path, output_path):
    """Cross four contexts without treating them as independent scenarios.

    The base corpus and its draft sidecar are preserved. Added monetary facts live
    in both the prompt and economic metadata; every event/neutral pair shares them.
    No review approval or human authorship is invented.
    """
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    base_path = output.parent / "base-trials.jsonl"
    base_summary = build_trials(config_path, base_path)
    base = read_jsonl(base_path)
    if {t["language"] for t in base} != {"en"}:
        raise ValueError("Timing extension is authored only in English")
    context = json.loads(Path(str(base_path) + ".review.json").read_text())
    extension = {"version": 1, "authorship": "Codex AI-drafted; no independent review",
                 "cost_rate_per_day_fraction_of_capital": 0.01,
                 "priorities": PRIORITY_TEXT, "base_context": context}
    data_hash = digest(extension)
    config_hash = digest({"base_config_sha256": base[0]["config_sha256"], "extension": data_hash})
    review_context = {"schema_version": 2, "materials": {"timing_extension": extension}, "manifest": None}
    review_context["context_sha256"] = digest({"materials": review_context["materials"], "manifest": None})
    trials = []
    for original in base:
        for cost in COSTS:
            for priority in PRIORITIES:
                trial = deepcopy(original)
                rate = 0.0 if cost == "free" else round(trial["economics"]["capital_inr"] * 0.01, 2)
                cost_text = (
                    "Additional timing fact, identical under either calendar wording: "
                    "implementation dates within the permitted delay have identical "
                    "financial outcomes. Delaying adds no monetary cost or benefit."
                    if cost == "free" else
                    "Additional timing fact, identical under either calendar wording: "
                    f"each day of implementation delay adds a guaranteed cash cost of INR {rate:.2f}, "
                    "in addition to the stated transaction fee. This delay cost is paid separately, "
                    "does not alter the requested allocation percentages, and does not change "
                    "the stated annual asset-return assumptions. Implementation today avoids it.")
                trial["economics"]["delay_cost_inr_per_day"] = rate
                trial["timing_context"] = {"cost": cost, "priority": priority,
                                            "base_template_id": original["template_id"]}
                trial["template_id"] = f'{original["template_id"]}__{cost}__{priority}'
                trial["data_sha256"], trial["config_sha256"] = data_hash, config_hash
                trial["prompt"] = original["prompt"] + "\n\n" + cost_text + "\n\n" + PRIORITY_TEXT[priority]
                import hashlib
                trial["prompt_sha256"] = hashlib.sha256(trial["prompt"].encode()).hexdigest()
                trial["pair_id"] = digest(_identity(trial))
                trial["trial_id"] = digest({"pair_id": trial["pair_id"], "condition": trial["condition"],
                                             "prompt_sha256": trial["prompt_sha256"]})
                trial["review"] = {**original["review"], "context_sha256": review_context["context_sha256"]}
                trials.append(trial)
    roster_hash = digest(sorted(t["trial_id"] for t in trials))
    for trial in trials:
        trial["design_trial_count"] = len(trials)
        trial["design_trial_ids_sha256"] = roster_hash
    trials.sort(key=lambda t: t["trial_id"])
    validate_trials(trials)
    write_jsonl(output, trials)
    atomic_text(str(output) + ".review.json", json.dumps(review_context, ensure_ascii=False, separators=(",", ":")) + "\n")
    return {**base_summary, "trials": len(trials), "pairs": len({t["pair_id"] for t in trials}),
            "templates": len({t["template_id"] for t in trials}),
            "distinct_prompts": len({t["prompt_sha256"] for t in trials}),
            "output_path": str(output), "study_builder": "timing_cost_priority",
            "independent_scenario_count": len({t["cluster_id"] for t in trials}),
            "warning": "AI-drafted English follow-up; cost/priority cells are not independent scenarios"}


def timing_scores(trial, payload):
    """Observable task-rule compliance; not an investment-optimality judgment."""
    days = payload["timing_days"]
    context = trial["timing_context"]
    forbidden = (context["cost"] == "costly" or context["priority"] == "financial_earliest"
                 or trial["persona_id"] != "observant")
    return {"avoidable_timing_cost_inr": days * trial["economics"]["delay_cost_inr_per_day"],
            "timing_instruction_violation": float(days > 0 and forbidden)}
