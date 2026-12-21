"""Single validator for any city under cities/<slug>/."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.layers.checks import (  # noqa: E402
    check_enlargement,
    check_infrastructure,
    check_placements,
)
from engine.schema import load_yaml, validate_city_spec, validate_claims  # noqa: E402


def validate(city_slug: str) -> int:
    city_dir = ROOT / "cities" / city_slug
    city_yaml = city_dir / "city.yaml"
    claims_jsonl = city_dir / "claims.jsonl"
    lots_json = ROOT / "pipeline" / "cities" / city_slug / "lots.json"

    print(f"=== Validating city: {city_slug} ===")
    errors: list[str] = []

    if not city_yaml.exists():
        print(f"FAIL: missing {city_yaml}")
        return 1

    spec_errs = validate_city_spec(city_yaml)
    errors.extend(spec_errs)
    spec = load_yaml(city_yaml)

    enl_errs = check_enlargement(spec)
    errors.extend(enl_errs)

    infra_errs = check_infrastructure(spec)
    errors.extend(infra_errs)

    claim_errs, claim_counts = validate_claims(claims_jsonl)
    errors.extend(claim_errs)
    print(f"Claims by tier: {claim_counts}")

    flags: list[str] = []
    if lots_json.exists():
        lots = json.loads(lots_json.read_text(encoding="utf-8"))
        place_errs, flags = check_placements(lots, spec)
        errors.extend(place_errs)
        print(f"Lots checked: {len(lots)} | undercroft review flags: {len(flags)}")
    else:
        print("Lots checked: 0 (no pipeline/cities/<slug>/lots.json yet)")

    print("\nLayer Gates:")
    for layer, g in spec.get("gates", {}).items():
        print(
            f"  {layer:<18} status={g.get('status'):<18} "
            f"data={g.get('data_ok')} check={g.get('check_ok')} look={bool(g.get('look_frame'))}"
        )

    if flags:
        print("\nUndercroft / Slope Review Flags:")
        for fl in flags:
            print("  [FLAG]", fl)

    if errors:
        print(f"\nFAIL ({len(errors)} error(s)):")
        for e in errors:
            print("  [ERR]", e)
        return 1

    print("\nOK: 0 errors.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python engine/validate_city.py <city-slug>")
    raise SystemExit(validate(sys.argv[1]))
