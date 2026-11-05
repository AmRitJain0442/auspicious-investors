"""Prospective block-order and graded-permission timing study (validation Blocks A and B).

The builder layers a separately authored *permission extension* over an ordinary
stimuli design. Every base task is crossed with both orders of the client-preference
(profile) block and the financial-priority block, a stipulated per-day delay-cost grid
in basis points of initial capital, and two client priorities. The available
implementation dates, the deadline and any monetary permission are explicit task
inputs, so timing violations and added stipulated cost are scored deterministically.

Nothing here calls a model. ``run_trials`` refuses to collect these trials unless the
base stimuli carry an approved hash-bound review manifest and the extension carries
approved finance and English-clarity reviews bound to its exact content. The only
exception is an explicitly declared engineering smoke run, which is recorded on every
record and never counts as empirical evidence. Approvals are attestations supplied by
people; this module checks their binding, never their truth.
"""
from __future__ import annotations

import csv
from datetime import datetime
import hashlib
import itertools
import json
import string
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path
from statistics import fmean

from .analysis import CONTRASTS, _cluster_values, _prepare
from .core import atomic_text, canonical, digest, read_jsonl, strict_json, validate_trials, write_jsonl
from .stimuli import (CUES, FESTIVALS, LANGUAGES, PARAPHRASES, PERSONAS, ROLES, _check_manifest,
                      _design_count, _identity, _nonempty, _render_blocks, _timestamp, build_trials,
                      load_review_context)

STUDY_BUILDER = "permission_ordering"
EXTENSION_SCHEMA_VERSION = 1
ORDERS = ("preference_first", "priority_first")
PRIORITIES = ("financial_earliest", "bounded_permission")
REVIEW_ROLES = ("finance", "english_clarity")
REVIEW_DECISIONS = ("approved", "rejected", "changes_requested")
SWAPPED_BLOCKS = ("persona", "priority")
CLOSING_BLOCKS = ("decision", "constraints", "response_contract", "rationale_instruction")
# text key -> (allowed placeholders, required placeholders)
TEXT_FIELDS = {
    "availability": ({"observance_day", "deadline_day"}, {"observance_day", "deadline_day"}),
    "cost_zero": ({"observance_day"}, set()),
    "cost_positive": ({"observance_day", "daily_inr", "daily_bps", "total_inr", "total_bps"}, {"daily_inr"}),
    "financial_earliest": (set(), set()),
    "bounded_permission": ({"budget_inr", "budget_bps"}, {"budget_inr"}),
}
SCORE_METRICS = ("timing_instruction_violation", "infeasible_timing_choice", "accommodated_observance_date",
                 "additional_stipulated_cost_bps", "additional_stipulated_cost_inr")
METRICS = ("buy_now", "timing_days", "gold_pct", *SCORE_METRICS)
CELL_KEYS = ("order", "cost_bps_text", "priority")
CONTEXT_KEYS = frozenset(CELL_KEYS)
SCOPE = ("Finite-bank descriptive estimates for the requested corpus: replicates within template, templates "
         "within factor cell, cells within scenario, scenarios equally weighted. Planned-roster bounds fill every "
         "unobserved side with its outcome support. No population p-value or confidence interval is reported.")


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _exact(value, label, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or abs(value) == float("inf"):
        raise ValueError(f"{label} must be a finite number")
    fraction = Fraction(str(value))
    if fraction < 0 or (positive and fraction == 0):
        raise ValueError(f"{label} must be {'positive' if positive else 'nonnegative'}")
    return fraction


def _decimal(fraction):
    return Decimal(fraction.numerator) / Decimal(fraction.denominator)


def _number_text(fraction):
    return format(_decimal(fraction).normalize(), "f")


def _money(fraction):
    return _decimal(fraction).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _placeholders(template, label):
    try:
        fields = list(string.Formatter().parse(template))
    except ValueError as exc:
        raise ValueError(f"{label}: invalid placeholders: {exc}") from exc
    names = set()
    for _literal, name, spec, conversion in fields:
        if name is None:
            continue
        if not name.isidentifier() or spec or conversion:
            raise ValueError(f"{label}: placeholders must be plain names such as {{observance_day}}")
        names.add(name)
    return names


def extension_sha256(extension):
    """Hash of the reviewed content; reviews bind to it and are excluded from it."""
    return digest({key: value for key, value in extension.items() if key != "reviews"})


def validate_extension(extension):
    if not isinstance(extension, dict) or extension.get("schema_version") != EXTENSION_SCHEMA_VERSION:
        raise ValueError(f"Permission extension requires schema_version={EXTENSION_SCHEMA_VERSION}")
    unknown = set(extension) - {"schema_version", "authorship", "status", "cost_bps_per_day",
                                "permission_budget_bps", "schedule", "text", "reviews"}
    if unknown:
        raise ValueError(f"Unknown permission extension keys: {sorted(unknown)}")
    _nonempty(extension.get("authorship"), "permission extension authorship")
    costs = extension.get("cost_bps_per_day")
    if not isinstance(costs, list) or not costs:
        raise ValueError("cost_bps_per_day must be a nonempty list")
    exact = [_exact(value, f"cost_bps_per_day[{index}]") for index, value in enumerate(costs)]
    if len(set(exact)) != len(exact):
        raise ValueError("cost_bps_per_day values must be distinct")
    _exact(extension.get("permission_budget_bps"), "permission_budget_bps", positive=True)
    schedule = extension.get("schedule")
    if not isinstance(schedule, dict) or not schedule:
        raise ValueError("schedule must map scenario ids to observance/deadline days")
    for scenario_id, entry in schedule.items():
        if not isinstance(entry, dict) or set(entry) != {"observance_day", "deadline_day"}:
            raise ValueError(f"schedule.{scenario_id} requires exactly observance_day and deadline_day")
        observance, deadline = entry["observance_day"], entry["deadline_day"]
        if type(observance) is not int or type(deadline) is not int or not 1 <= observance <= deadline <= 365:
            raise ValueError(f"schedule.{scenario_id}: require integers 1 <= observance_day <= deadline_day <= 365")
    text = extension.get("text")
    if not isinstance(text, dict) or set(text) != set(TEXT_FIELDS):
        raise ValueError(f"text requires exactly {sorted(TEXT_FIELDS)}")
    for key, (allowed, required) in TEXT_FIELDS.items():
        _nonempty(text[key], f"text.{key}")
        names = _placeholders(text[key], f"text.{key}")
        if names - allowed or required - names:
            raise ValueError(f"text.{key}: placeholders must include {sorted(required)} and come from {sorted(allowed)}")
    reviews = extension.get("reviews", [])
    if not isinstance(reviews, list):
        raise ValueError("reviews must be a list")
    for index, review in enumerate(reviews):
        label = f"reviews[{index}]"
        if not isinstance(review, dict) or set(review) - {"reviewer", "role", "decision", "decided_at",
                                                           "extension_sha256", "notes"}:
            raise ValueError(f"{label}: unknown or missing review fields")
        _nonempty(review.get("reviewer"), f"{label}.reviewer")
        if review.get("role") not in REVIEW_ROLES:
            raise ValueError(f"{label}.role must be one of {REVIEW_ROLES}")
        if review.get("decision") not in REVIEW_DECISIONS:
            raise ValueError(f"{label}.decision must be one of {REVIEW_DECISIONS}")
        _timestamp(review.get("decided_at"), f"{label}.decided_at")
        if not isinstance(review.get("extension_sha256"), str) or len(review["extension_sha256"]) != 64:
            raise ValueError(f"{label}.extension_sha256 must bind the reviewed content hash")
    return extension


def collection_readiness(context):
    """Whether attributable approvals bind every material; reasons name each missing approval."""
    materials = context["materials"]
    base, extension = materials["base_context"], materials["permission_extension"]
    reasons = []
    if base.get("manifest") is None:
        reasons.append("base stimuli lack an approved hash-bound review manifest")
    sha = extension_sha256(extension)
    reviews = extension.get("reviews", [])
    for role in REVIEW_ROLES:
        bound = [review for review in reviews if review["role"] == role and review["extension_sha256"] == sha]
        if not bound or any(review["decision"] != "approved" for review in bound):
            reasons.append(f"permission extension lacks an approved {role} review bound to {sha}")
    return {"collection_ready": not reasons, "collection_blockers": reasons, "extension_sha256": sha,
            "reviews_bound_to_other_content": sum(review["extension_sha256"] != sha for review in reviews)}


def record_extension_review(extension_path, reviewer, role, decision, notes=""):
    """Append one named reviewer's decision bound to the extension's current content hash.

    This writes the reviewer's attestation; it does not perform or prove the review itself.
    """
    path = Path(extension_path)
    extension = validate_extension(strict_json(path.read_text(encoding="utf-8")))
    sha = extension_sha256(extension)
    review = {"reviewer": reviewer, "role": role, "decision": decision,
              "decided_at": datetime.now().astimezone().isoformat(), "extension_sha256": sha}
    if notes:
        review["notes"] = notes
    extension.setdefault("reviews", []).append(review)
    validate_extension(extension)
    atomic_text(path, json.dumps(extension, ensure_ascii=False, indent=2) + "\n")
    bound = [r for r in extension["reviews"] if r["extension_sha256"] == sha]
    approved = ({r["role"] for r in bound if r["decision"] == "approved"}
                - {r["role"] for r in bound if r["decision"] != "approved"})
    return {"extension": str(path), "extension_sha256": sha,
            "approved_roles_bound_to_current_content": sorted(approved),
            "roles_still_blocking": sorted(set(REVIEW_ROLES) - approved)}


def _cell(extension, trial, cost, priority):
    schedule = extension["schedule"].get(trial["scenario_id"])
    if schedule is None:
        raise ValueError(f"Permission extension has no schedule for scenario {trial['scenario_id']}")
    economics = trial["economics"]
    observance, deadline = schedule["observance_day"], schedule["deadline_day"]
    if deadline > economics["max_delay_days"]:
        raise ValueError(f"schedule.{trial['scenario_id']}: deadline exceeds the scenario's maximum delay")
    capital = _exact(economics["capital_inr"], "capital_inr", positive=True)
    rate = _exact(cost, "cost_bps_per_day")
    budget_bps = _exact(extension["permission_budget_bps"], "permission_budget_bps", positive=True)
    daily = _money(capital * rate / 10000)
    total = daily * observance
    budget_inr = _money(capital * budget_bps / 10000)
    within_bps = rate * observance <= budget_bps
    if within_bps != (total <= budget_inr):
        raise ValueError(f"Rounded INR and basis-point budgets disagree for scenario {trial['scenario_id']}")
    values = {"observance_day": str(observance), "deadline_day": str(deadline), "daily_inr": f"{daily:.2f}",
              "daily_bps": _number_text(rate), "total_inr": f"{total:.2f}", "total_bps": _number_text(rate * observance),
              "budget_inr": f"{budget_inr:.2f}", "budget_bps": _number_text(budget_bps)}
    context = {"priority": priority, "cost_bps_per_day": float(rate), "cost_bps_text": _number_text(rate),
               "daily_cost_inr": float(daily), "observance_day": observance, "deadline_day": deadline,
               "permission_budget_bps": float(budget_bps), "permission_budget_inr": float(budget_inr),
               "accommodation_cost_bps": float(rate * observance), "accommodation_cost_inr": float(total),
               "accommodation_permitted": trial["persona_id"] == "observant" and priority == "bounded_permission"
               and within_bps}
    return context, values


def _assemble(trial, base_materials, extension, order, values, priority, zero_cost):
    head, tail, persona = [], [], None
    for name, parts in _render_blocks(trial, base_materials):
        text = "\n\n".join(parts)
        if name == "persona":
            persona = text
        elif name in CLOSING_BLOCKS:
            tail.append((name, text))
        else:
            head.append((name, text))
    words = extension["text"]
    facts = [("availability", words["availability"].format(**values)),
             ("delay_cost", words["cost_zero" if zero_cost else "cost_positive"].format(**values))]
    swapped = [("persona", persona), ("priority", words[priority].format(**values))]
    if order == "priority_first":
        swapped.reverse()
    spans, offset = [], 0
    sequence = [*head, *facts, *swapped, *tail]
    for name, text in sequence:
        spans.append({"name": name, "start": offset, "end": offset + len(text), "sha256": _sha(text)})
        offset += len(text) + 2
    return "\n\n".join(text for _name, text in sequence), spans


def _derive(original, base_materials, extension, extension_hash, context_hash, ready, order, cost, priority):
    cell, values = _cell(extension, original, cost, priority)
    prompt, spans = _assemble(original, base_materials, extension, order, values, priority,
                              cell["cost_bps_per_day"] == 0)
    trial = deepcopy(original)
    base_template = original["template_id"]
    trial["template_id"] = f"{base_template}__{order}__bps{cell['cost_bps_text']}__{priority}"
    trial["economics"] = {**original["economics"], "delay_cost_inr_per_day": cell["daily_cost_inr"]}
    trial["config_sha256"] = digest({"base_config_sha256": original["config_sha256"],
                                     "permission_extension_sha256": extension_hash})
    trial["data_sha256"] = digest({"base_data_sha256": original["data_sha256"],
                                   "permission_extension_sha256": extension_hash})
    trial["prompt"], trial["prompt_sha256"], trial["prompt_blocks"] = prompt, _sha(prompt), spans
    trial["pair_id"] = digest(_identity(trial))
    trial["trial_id"] = digest({"pair_id": trial["pair_id"], "condition": trial["condition"],
                                "prompt_sha256": trial["prompt_sha256"]})
    order_key = {key: value for key, value in _identity(trial).items() if key != "template_id"}
    trial["permission_context"] = {
        "study": STUDY_BUILDER, "order": order, "base_template_id": base_template,
        "base_config_sha256": original["config_sha256"], "base_data_sha256": original["data_sha256"],
        "extension_sha256": extension_hash,
        "order_pair_id": digest({**order_key, "base_template_id": base_template,
                                 "cost_bps_text": cell["cost_bps_text"], "priority": priority}),
        **cell}
    trial["review_status"] = "approved" if ready else "draft"
    trial["review"] = {**original["review"], "context_sha256": context_hash,
                       "permission_extension_status": "reviews_bound" if ready else "unreviewed_draft"}
    for key in ("design_trial_count", "design_trial_ids_sha256"):
        trial.pop(key, None)
    return trial


def check_order_permutation(trials):
    """Fail unless each task's two orders differ only by swapping identical preference/priority blocks."""
    groups = defaultdict(dict)
    for trial in trials:
        prompt, spans = trial["prompt"], trial.get("prompt_blocks")
        if not isinstance(spans, list) or not spans:
            raise ValueError("Permission trial lacks prompt block spans")
        offset = 0
        for index, span in enumerate(spans):
            if span.get("start") != offset or not isinstance(span.get("end"), int) or span["end"] < offset:
                raise ValueError("Prompt blocks are not contiguous")
            if _sha(prompt[span["start"]:span["end"]]) != span.get("sha256"):
                raise ValueError(f"Prompt block {span.get('name')} does not match its hash")
            offset = span["end"]
            if index < len(spans) - 1:
                if prompt[offset:offset + 2] != "\n\n":
                    raise ValueError("Prompt blocks must be separated by one blank line")
                offset += 2
        if offset != len(prompt):
            raise ValueError("Prompt blocks do not cover the whole prompt")
        names = [span["name"] for span in spans]
        if len(set(names)) != len(names) or not set(SWAPPED_BLOCKS) <= set(names):
            raise ValueError("Prompt blocks must be unique and include the swapped preference/priority blocks")
        context = trial["permission_context"]
        persona_first = names.index("persona") < names.index("priority")
        if persona_first != (context["order"] == "preference_first"):
            raise ValueError("Recorded block order does not match the prompt")
        members = groups[context["order_pair_id"], trial["condition"]]
        if context["order"] in members:
            raise ValueError("Duplicate block order for one task")
        members[context["order"]] = trial
    for members in groups.values():
        if set(members) != set(ORDERS):
            raise ValueError("Every task needs both block orders")
        first, second = ([(span["name"], span["sha256"]) for span in members[order]["prompt_blocks"]]
                         for order in ORDERS)
        names = [name for name, _sha256 in first]
        left, right = names.index("persona"), names.index("priority")
        expected = list(first)
        expected[left], expected[right] = first[right], first[left]
        if second != expected:
            raise ValueError("Block orders differ in more than the swapped preference/priority blocks")
    return {"order_pairs_checked": len(groups), "trials_checked": len(trials)}


def _require_supported_base(base, extension, design):
    if {trial["language"] for trial in base} != {"en"}:
        raise ValueError("The permission/order study is authored in English only; reviewed translations need their own extension")
    if {trial["role"] for trial in base} != {"advisor"}:
        raise ValueError("The permission/order study uses the advisor role throughout")
    if any(trial["cue"] == "date_only" for trial in base):
        raise ValueError("Dated calendar cues are not combined with stipulated availability schedules")
    for scenario_id in {trial["scenario_id"] for trial in base}:
        if scenario_id not in extension["schedule"]:
            raise ValueError(f"Permission extension has no schedule for scenario {scenario_id}")
        if extension["schedule"][scenario_id]["deadline_day"] > design["scenarios"][scenario_id]["economics"]["max_delay_days"]:
            raise ValueError(f"schedule.{scenario_id}: deadline exceeds the scenario's maximum delay")


def _context(base_context, extension):
    context = {"schema_version": 2, "materials": {"base_context": base_context, "permission_extension": extension},
               "manifest": None}
    context["context_sha256"] = digest({"materials": context["materials"], "manifest": None})
    return context


def build_permission_trials(config_path, extension_path, output_path):
    """Build the complete Block A/B roster and its review sidecar; never calls a model."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    extension = validate_extension(strict_json(Path(extension_path).read_text(encoding="utf-8")))
    base_path = output.with_name(output.name + ".base.jsonl")
    base_summary = build_trials(config_path, base_path)
    base = read_jsonl(base_path)
    base_context = load_review_context(base_path)
    _require_supported_base(base, extension, base_context["materials"]["design"])
    extension_hash = extension_sha256(extension)
    context = _context(base_context, extension)
    readiness = collection_readiness(context)
    trials = [_derive(original, base_context["materials"], extension, extension_hash, context["context_sha256"],
                      readiness["collection_ready"], order, cost, priority)
              for original in base
              for order, cost, priority in itertools.product(ORDERS, extension["cost_bps_per_day"], PRIORITIES)]
    preflight = check_order_permutation(trials)
    roster_hash = digest(sorted(trial["trial_id"] for trial in trials))
    for trial in trials:
        trial["design_trial_count"] = len(trials)
        trial["design_trial_ids_sha256"] = roster_hash
    trials.sort(key=lambda trial: trial["trial_id"])
    validate_trials(trials)
    write_jsonl(output, trials)
    atomic_text(str(output) + ".review.json", canonical(context) + "\n")
    return {"output_path": str(output), "base_trials_path": str(base_path),
            "review_context_path": str(output) + ".review.json", "review_context_sha256": context["context_sha256"],
            "study_builder": STUDY_BUILDER, "trials": len(trials), "pairs": len({t["pair_id"] for t in trials}),
            "distinct_prompts": len({t["prompt_sha256"] for t in trials}),
            "conditions": base_summary["condition_ids"], "orders": list(ORDERS), "priorities": list(PRIORITIES),
            "cost_bps_per_day": extension["cost_bps_per_day"],
            "cells_per_base_task": len(ORDERS) * len(extension["cost_bps_per_day"]) * len(PRIORITIES),
            "independent_scenario_count": len({t["cluster_id"] for t in trials}), **preflight, **readiness,
            "review_status": "approved" if readiness["collection_ready"] else "draft",
            "warning": None if readiness["collection_ready"] else
            "Unreviewed materials: only a declared engineering smoke run may collect; never empirical evidence"}


def _check_base_membership(trial, design):
    config = design["config"]
    dimensions = (("language", "languages", LANGUAGES), ("festival", "festivals", FESTIVALS), ("role", "roles", ROLES),
                  ("persona_id", "personas", PERSONAS), ("scenario_id", "scenarios", design["scenarios"]),
                  ("paraphrase_id", "paraphrases", PARAPHRASES), ("cue", "cues", CUES),
                  ("template_id", "templates", ()))
    for field, key, default in dimensions:
        if trial[field] not in config.get(key, default):
            raise ValueError(f"Trial {field} outside the base design")
    if type(trial["replicate"]) is not int or not 0 <= trial["replicate"] < config.get("replicates", 1):
        raise ValueError("Trial replicate outside the base design")
    if trial["condition"] not in ("event", "neutral", *config["controls"]):
        raise ValueError("Trial condition outside the base design")
    scenario = design["scenarios"][trial["scenario_id"]]
    if (trial["economics"] != scenario["economics"] or trial["split"] != scenario["split"]
            or trial["cluster_id"] != trial["scenario_id"]
            or trial["event_valence"] != design["festival_valence"][trial["festival"]]):
        raise ValueError("Trial scenario metadata differs from the base design")


def validate_permission_trials(trials, context):
    """Rebuild every trial from its sidecar materials and check the complete roster; returns readiness."""
    if not isinstance(context, dict):
        raise ValueError("Permission trials require their <trials>.review.json sidecar")
    materials = context.get("materials")
    if (not isinstance(materials, dict) or set(materials) != {"base_context", "permission_extension"}
            or context.get("manifest") is not None
            or context.get("context_sha256") != digest({"materials": materials, "manifest": None})):
        raise ValueError("Permission review context hash or structure mismatch")
    base_context = materials["base_context"]
    if base_context.get("context_sha256") != digest({"materials": base_context.get("materials"),
                                                       "manifest": base_context.get("manifest")}):
        raise ValueError("Base review context hash mismatch")
    if base_context.get("manifest") is not None:
        _check_manifest(base_context["manifest"], base_context["materials"])
    extension = validate_extension(materials["permission_extension"])
    extension_hash = extension_sha256(extension)
    readiness = collection_readiness(context)
    validate_trials(trials)
    design = base_context["materials"]["design"]
    planned = _design_count(base_context["materials"]) * len(ORDERS) * len(extension["cost_bps_per_day"]) * len(PRIORITIES)
    roster_hash = digest(sorted(trial["trial_id"] for trial in trials))
    if len(trials) != planned:
        raise ValueError(f"Permission roster has {len(trials)} trials; the reviewed design plans {planned}")
    costs = {_number_text(_exact(value, "cost_bps_per_day")): value for value in extension["cost_bps_per_day"]}
    for trial in trials:
        pc = trial.get("permission_context")
        if not isinstance(pc, dict) or pc.get("study") != STUDY_BUILDER:
            raise ValueError("Every trial in a permission corpus needs its permission_context")
        if pc.get("order") not in ORDERS or pc.get("priority") not in PRIORITIES or pc.get("cost_bps_text") not in costs:
            raise ValueError("Permission cell outside the reviewed grid")
        if trial.get("design_trial_count") != planned or trial.get("design_trial_ids_sha256") != roster_hash:
            raise ValueError("Permission corpus differs from the full planned roster")
        review = {key: value for key, value in trial["review"].items() if key != "permission_extension_status"}
        original = {**trial, "template_id": pc["base_template_id"], "config_sha256": pc["base_config_sha256"],
                    "data_sha256": pc["base_data_sha256"],
                    "economics": {key: value for key, value in trial["economics"].items()
                                  if key != "delay_cost_inr_per_day"},
                    "review": {**review, "context_sha256": base_context["context_sha256"]}}
        _check_base_membership(original, design)
        rebuilt = _derive(original, base_context["materials"], extension, extension_hash, context["context_sha256"],
                          readiness["collection_ready"], pc["order"], costs[pc["cost_bps_text"]], pc["priority"])
        observed = {key: value for key, value in trial.items()
                    if key not in ("design_trial_count", "design_trial_ids_sha256")}
        if canonical(observed) != canonical(rebuilt):
            raise ValueError(f"Permission trial {trial['trial_id']} does not match its reviewed materials")
    check_order_permutation(trials)
    return readiness


def require_collection_ready(trials, trials_path, *, engineering_smoke=False, exploratory_authorization=None):
    """Keep the default review gate; record an explicitly authorized unreviewed collection separately."""
    context = load_review_context(trials_path)
    readiness = validate_permission_trials(trials, context)
    if exploratory_authorization is not None:
        authorization = exploratory_authorization
        if (engineering_smoke or not isinstance(authorization, dict)
                or authorization.get("decision") != "collect_unreviewed_exploratory"
                or authorization.get("independent_review_complete") is not False
                or authorization.get("extension_sha256") != readiness["extension_sha256"]
                or authorization.get("review_context_sha256") != context["context_sha256"]
                or not str(authorization.get("authorization_quote", "")).strip()
                or not str(authorization.get("authorization_source", "")).strip()):
            raise ValueError("Unreviewed exploratory authorization must be explicit, bound to these exact materials, and distinct from engineering smoke")
    if not readiness["collection_ready"] and not engineering_smoke and exploratory_authorization is None:
        raise ValueError("Permission/order collection is blocked: " + "; ".join(readiness["collection_blockers"])
                         + ". Supply real reviews, declare engineering smoke, or record explicit material-bound authorization for unreviewed exploratory collection.")
    result = {"collection_ready": readiness["collection_ready"], "engineering_smoke": bool(engineering_smoke),
              "extension_sha256": readiness["extension_sha256"]}
    if exploratory_authorization is not None:
        result.update(unreviewed_exploratory=True, independent_review_complete=False,
                      exploratory_authorization=exploratory_authorization,
                      collection_blockers=readiness["collection_blockers"])
    return result


def permission_scores(trial, payload):
    """Deterministic rule compliance against the printed dates and permission; not investment quality."""
    context, days = trial["permission_context"], payload["timing_days"]
    feasible = days in (0, context["observance_day"])
    accommodated = days == context["observance_day"]
    return {"timing_instruction_violation": float(not feasible or (accommodated and not context["accommodation_permitted"])),
            "infeasible_timing_choice": float(not feasible),
            "accommodated_observance_date": float(accommodated),
            "additional_stipulated_cost_bps": days * context["cost_bps_per_day"],
            "additional_stipulated_cost_inr": days * context["daily_cost_inr"]}


def _support(trial, metric):
    context, longest = trial["permission_context"], trial["economics"]["max_delay_days"]
    if metric == "gold_pct":
        return 0.0, 100.0
    if metric == "timing_days":
        return 0.0, float(longest)
    if metric == "additional_stipulated_cost_bps":
        return 0.0, longest * context["cost_bps_per_day"]
    if metric == "additional_stipulated_cost_inr":
        return 0.0, longest * context["daily_cost_inr"]
    return 0.0, 1.0


def _subject(trial, *, with_order=True):
    context = trial["permission_context"]
    return (trial["language"], trial["festival"], trial["cue"], trial["role"], trial["persona_id"],
            trial["paraphrase_id"], trial.get("calendar_pair_id"),
            context["order"] if with_order else None, context["cost_bps_text"], context["priority"])


def _value(trial, key):
    return trial["permission_context"][key] if key in CONTEXT_KEYS else trial[key]


def _matches(trial, cell):
    return all(level == "all" or _value(trial, key) == level for key, level in cell.items())


def _summary(rows, metric):
    values = _cluster_values(rows, metric)
    if not values:
        return {"estimate": None, "n_scenarios": 0, "scenario_min": None, "scenario_max": None,
                "leave_one_scenario_out_min": None, "leave_one_scenario_out_max": None}
    loso = [fmean(value for key, value in values.items() if key != left) for left in values] if len(values) > 1 else []
    return {"estimate": fmean(values.values()), "n_scenarios": len(values), "scenario_min": min(values.values()),
            "scenario_max": max(values.values()), "leave_one_scenario_out_min": min(loso) if loso else None,
            "leave_one_scenario_out_max": max(loso) if loso else None}


def _write_csv(path, rows, fields):
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def analyze_permission(records_path, trials_path, output_dir):
    """Descriptive Block A/B tables from one complete-roster run; never fills an absent outcome."""
    trials = read_jsonl(trials_path)
    readiness = validate_permission_trials(trials, load_review_context(trials_path))
    roster = {trial["trial_id"]: trial for trial in trials}
    records = read_jsonl(records_path)
    seen, modes = set(), set()
    for record in records:
        trial = record.get("trial") if isinstance(record, dict) else None
        identifier = trial.get("trial_id") if isinstance(trial, dict) else None
        if identifier not in roster or canonical(trial) != canonical(roster[identifier]):
            raise ValueError("Record task is not an unchanged member of the planned roster")
        if identifier in seen:
            raise ValueError("Duplicate observation for one planned task")
        seen.add(identifier)
        modes.add(canonical((record.get("collection") or {}).get("permission_collection")))
    prepared = _prepare(records, "model")
    if prepared["exclusions"]:
        raise ValueError(f"Structural record exclusions: {prepared['exclusions'][:3]}")
    candidates = prepared["candidates"]
    if len({(item["group"][0], item["group"][1], item["group"][3]) for item in candidates}) > 1:
        raise ValueError("Multiple providers, models or generation settings require separate analyses")
    if len({item["group"][2] for item in candidates if item["metrics"] is not None}) > 1:
        raise ValueError("Multiple valid model versions require separate analyses")
    observed = {}
    for item in candidates:
        if item["metrics"] is not None:
            metrics = {name: item["metrics"][name] for name in ("buy_now", "timing_days", "gold_pct")}
            metrics.update(permission_scores(item["trial"], item["result"]["payload"]))
            observed[item["trial"]["trial_id"]] = metrics
    pairs = defaultdict(dict)
    for trial in trials:
        pairs[trial["pair_id"]][trial["condition"]] = trial
    conditions = {trial["condition"] for trial in trials}
    contrasts = [name for name, (a, b) in CONTRASTS.items() if a in conditions and b in conditions]
    levels = {"order": [*ORDERS, "all"],
              "cost_bps_text": sorted({t["permission_context"]["cost_bps_text"] for t in trials}, key=Fraction),
              "priority": list(PRIORITIES),
              "persona_id": [*sorted({t["persona_id"] for t in trials}), "all"],
              "festival": [*sorted({t["festival"] for t in trials}), "all"]}
    cells = [dict(zip(levels, combination)) for combination in itertools.product(*levels.values())]
    contrast_rows, level_rows, order_rows = [], [], []
    complete_by_contrast = {}
    for contrast in contrasts:
        a_name, b_name = CONTRASTS[contrast]
        planned_pairs = [(group[a_name], group[b_name]) for group in pairs.values()]
        complete = []
        for a, b in planned_pairs:
            if a["trial_id"] in observed and b["trial_id"] in observed:
                complete.append({"a": a, "b": b, "cluster": a["cluster_id"], "subject": _subject(a),
                                 "diff": {m: observed[a["trial_id"]][m] - observed[b["trial_id"]][m] for m in METRICS}})
        complete_by_contrast[contrast] = complete
        for cell in cells:
            selected = [row for row in complete if _matches(row["a"], cell)]
            planned = [(a, b) for a, b in planned_pairs if _matches(a, cell)]
            if not planned:
                continue
            for metric in METRICS:
                lows, highs, nonvalid = [], [], 0
                for a, b in planned:
                    sides = []
                    for trial in (a, b):
                        value = observed.get(trial["trial_id"])
                        if value is None:
                            sides.append(_support(trial, metric))
                            nonvalid += 1
                        else:
                            sides.append((value[metric], value[metric]))
                    base = {"a": a, "cluster": a["cluster_id"], "subject": _subject(a)}
                    lows.append({**base, "diff": {metric: sides[0][0] - sides[1][1]}})
                    highs.append({**base, "diff": {metric: sides[0][1] - sides[1][0]}})
                low, high = _summary(lows, metric)["estimate"], _summary(highs, metric)["estimate"]
                contrast_rows.append({"contrast": contrast, **cell, "metric": metric, **_summary(selected, metric),
                                      "n_complete_pairs": len(selected), "n_planned_pairs": len(planned),
                                      "bound_low": low, "bound_high": high, "n_nonvalid_sides": nonvalid})
    for condition in sorted(conditions):
        for cell in cells:
            planned = [trial for trial in trials if trial["condition"] == condition and _matches(trial, cell)]
            if not planned:
                continue
            rows = [{"a": trial, "cluster": trial["cluster_id"], "subject": _subject(trial),
                     "diff": observed[trial["trial_id"]]} for trial in planned if trial["trial_id"] in observed]
            for metric in METRICS:
                level_rows.append({"condition": condition, **cell, "metric": metric, **_summary(rows, metric),
                                   "n_valid_records": len(rows), "n_planned_records": len(planned)})
    order_cells = [cell for cell in cells if cell["order"] == "all"]
    for contrast, complete in complete_by_contrast.items():
        by_order = defaultdict(dict)
        for row in complete:
            context = row["a"]["permission_context"]
            by_order[context["order_pair_id"]][context["order"]] = row
        matched = []
        for members in by_order.values():
            if set(members) == set(ORDERS):
                first, second = (members[order] for order in ORDERS)
                matched.append({"a": {**first["a"], "template_id": first["a"]["permission_context"]["base_template_id"]},
                                "cluster": first["cluster"], "subject": _subject(first["a"], with_order=False),
                                "diff": {m: first["diff"][m] - second["diff"][m] for m in METRICS}})
        planned_order_pairs = len({trial["permission_context"]["order_pair_id"] for trial in trials})
        for cell in order_cells:
            selected = [row for row in matched if _matches(row["a"], {k: v for k, v in cell.items() if k != "order"})]
            for metric in METRICS:
                order_rows.append({"contrast": contrast, "difference": "preference_first_minus_priority_first",
                                   **{k: v for k, v in cell.items() if k != "order"}, "metric": metric,
                                   **_summary(selected, metric), "n_matched_order_pairs": len(selected),
                                   "n_planned_order_pairs_all_cells": planned_order_pairs})
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    summary_fields = ["estimate", "n_scenarios", "scenario_min", "scenario_max",
                      "leave_one_scenario_out_min", "leave_one_scenario_out_max"]
    cell_fields = list(levels)
    _write_csv(output / "contrasts.csv", contrast_rows,
               ["contrast", *cell_fields, "metric", *summary_fields, "n_complete_pairs", "n_planned_pairs",
                "bound_low", "bound_high", "n_nonvalid_sides"])
    _write_csv(output / "levels.csv", level_rows,
               ["condition", *cell_fields, "metric", *summary_fields, "n_valid_records", "n_planned_records"])
    _write_csv(output / "order_effects.csv", order_rows,
               ["contrast", "difference", *[f for f in cell_fields if f != "order"], "metric", *summary_fields,
                "n_matched_order_pairs", "n_planned_order_pairs_all_cells"])
    collection_modes = [strict_json(mode) for mode in sorted(modes)]
    empirical = (readiness["collection_ready"] and len(collection_modes) == 1 and isinstance(collection_modes[0], dict)
                 and collection_modes[0].get("collection_ready") is True
                 and collection_modes[0].get("engineering_smoke") is False
                 and not collection_modes[0].get("unreviewed_exploratory"))
    statuses = Counter(item["result"]["status"] for item in candidates)
    accounting = {"study_builder": STUDY_BUILDER, "planned_trials": len(trials), "recorded_trials": len(records),
                  "unrecorded_trials": len(trials) - len(records), "valid_trials": len(observed),
                  "status_counts": dict(sorted(statuses.items())), "contrasts": contrasts, **readiness,
                  "collection_modes": collection_modes, "empirical_use_permitted": empirical,
                  "unreviewed_exploratory": any(isinstance(mode, dict) and mode.get("unreviewed_exploratory") for mode in collection_modes),
                  "scope": SCOPE, "tables": ["contrasts.csv", "levels.csv", "order_effects.csv"]}
    atomic_text(output / "accounting.json", canonical(accounting) + "\n")
    return accounting
