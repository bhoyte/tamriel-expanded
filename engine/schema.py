"""Schema validation and 3-part Layer Gate helpers for city specs."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

VALID_GATE_STATUSES = ("proposed", "checked", "approved_by_user")
VALID_CLAIM_TIERS = (
    "tier1_game_data",
    "tier2_lore_source",
    "tier3_historical_parallel",
    "tier4_reconstruction",
)

REQUIRED_CITY_SECTIONS = (
    "meta",
    "enlargement",
    "architecture",
    "infrastructure",
    "terrain",
    "assets",
    "gates",
)


def load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in {path}")
    if found := yes_no_keys(data):
        raise ValueError(f"YAML reads on, off, yes and no as true or false. Rename these keys in {path}: {found}")
    return data


def yes_no_keys(data: Any, where: str = "") -> list[str]:
    """Settings whose name YAML turned into true or false."""
    if isinstance(data, dict):
        here = [f"{where}/{k}" for k in data if isinstance(k, bool)]
        return here + [f for k, v in data.items() for f in yes_no_keys(v, f"{where}/{k}")]
    return [f for n, v in enumerate(data) for f in yes_no_keys(v, f"{where}[{n}]")] if isinstance(data, list) else []


def validate_city_spec(city_yaml: Path) -> list[str]:
    """Return list of schema errors (empty list = valid)."""
    spec = load_yaml(city_yaml)
    errors: list[str] = []

    for sec in REQUIRED_CITY_SECTIONS:
        if sec not in spec:
            errors.append(f"Missing required section: {sec}")

    enl = spec.get("enlargement", {})
    if enl.get("uniform_xyz_scale") is not True:
        errors.append("enlargement.uniform_xyz_scale must be true (1:1:1 proportionality rule)")
    anti = enl.get("human_scale_caps_m", {})
    for key in ("door_height_m", "gate_arch_width_m", "bridge_deck_width_m"):
        if key not in anti:
            errors.append(f"Missing enlargement.human_scale_caps_m.{key} (Anti-Ant-Man rule)")

    arch = spec.get("architecture", {})
    if arch.get("allow_non_uniform_mesh_stretch") is not False:
        errors.append("architecture.allow_non_uniform_mesh_stretch must be false")

    gates = spec.get("gates", {})
    for layer_name, gate in gates.items():
        if not isinstance(gate, dict):
            errors.append(f"gates.{layer_name} must be a mapping")
            continue
        st = gate.get("status")
        if st not in VALID_GATE_STATUSES:
            errors.append(f"gates.{layer_name}.status='{st}' not in {VALID_GATE_STATUSES}")
        if st == "approved_by_user" and not (
            gate.get("data_ok") and gate.get("check_ok") and gate.get("look_frame")
        ):
            errors.append(
                f"gates.{layer_name} cannot be approved_by_user without data_ok, check_ok, and look_frame"
            )

    return errors


def load_claims(claims_jsonl: Path) -> list[dict[str, Any]]:
    claims: list[dict[str, Any]] = []
    if not claims_jsonl.exists():
        return claims
    for idx, line in enumerate(claims_jsonl.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{claims_jsonl}:{idx}: invalid JSON ({exc})") from exc
        claims.append(obj)
    return claims


def validate_claims(claims_jsonl: Path) -> tuple[list[str], dict[str, int]]:
    """Audit claims ledger. Tier 1-3 marked verified MUST carry at least one source."""
    errors: list[str] = []
    counts: dict[str, int] = {t: 0 for t in VALID_CLAIM_TIERS}
    seen_ids: set[str] = set()

    for idx, c in enumerate(load_claims(claims_jsonl), start=1):
        cid = c.get("id", f"line-{idx}")
        if cid in seen_ids:
            errors.append(f"Duplicate claim id: {cid}")
        seen_ids.add(cid)

        tier = c.get("tier")
        if tier not in VALID_CLAIM_TIERS:
            errors.append(f"{cid}: invalid tier '{tier}'")
        else:
            counts[tier] += 1

        if not c.get("statement"):
            errors.append(f"{cid}: missing statement")

        sources = c.get("sources", [])
        if c.get("verified") is True and tier in VALID_CLAIM_TIERS[:3] and not sources:
            errors.append(f"{cid}: verified {tier} claim has NO citation/source!")

    return errors, counts
