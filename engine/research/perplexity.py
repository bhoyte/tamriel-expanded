"""Citation-backed Perplexity research helper -> cities/<slug>/claims.jsonl.

Reads PERPLEXITY_API_KEY from gate-study/local_keys.py (Windows DPAPI store).
Never prints, logs, or commits keys. Requires explicit invocation for live API calls.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gate-study"))
sys.path.insert(0, str(ROOT))

from engine.schema import VALID_CLAIM_TIERS, load_claims, validate_claims  # noqa: E402
import local_keys  # noqa: E402

ENDPOINT = "https://api.perplexity.ai/chat/completions"


def query_perplexity(question: str, model: str = "sonar-pro") -> tuple[str, list[str]]:
    key = local_keys.get_key("PERPLEXITY_API_KEY")
    if not key:
        raise RuntimeError(
            "PERPLEXITY_API_KEY is not saved yet. Run Setup-API-Keys.cmd (or python gate-study/local_keys.py) to add it locally."
        )
    resp = requests.post(
        ENDPOINT,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a factual historical & Elder Scrolls lore researcher. "
                        "Answer concisely in 2-4 factual sentences with exact numbers/dates only when supported by sources. "
                        "Flag uncertainty explicitly."
                    ),
                },
                {"role": "user", "content": question},
            ],
            "temperature": 0.1,
        },
        timeout=45,
    )
    resp.raise_for_status()
    data = resp.json()
    text = data["choices"][0]["message"]["content"].strip()
    citations = data.get("citations", [])
    return text, citations


def append_claim(
    claims_path: Path,
    claim_id: str,
    tier: str,
    topic: str,
    statement: str,
    sources: list[str],
    verified: bool,
    notes: str = "",
) -> None:
    if tier not in VALID_CLAIM_TIERS:
        raise ValueError(f"Invalid tier {tier}; expected one of {VALID_CLAIM_TIERS}")
    claims_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "id": claim_id,
        "tier": tier,
        "topic": topic,
        "statement": statement,
        "sources": sources,
        "verified": verified,
        "date_added": dt.date.today().isoformat(),
        "notes": notes,
    }
    with claims_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="Perplexity research -> claims.jsonl ledger")
    ap.add_argument("city", help="City slug under cities/ (e.g. riverwood)")
    ap.add_argument("--validate", action="store_true", help="Offline audit of claims.jsonl (no API call)")
    ap.add_argument("--ask", help="Question to send to Perplexity (spends API credit)")
    ap.add_argument("--id", dest="claim_id", help="Unique claim ID (e.g. RW-LORE-004)")
    ap.add_argument("--tier", choices=VALID_CLAIM_TIERS, default="tier2_lore_source")
    ap.add_argument("--topic", default="general")
    ap.add_argument("--model", default="sonar-pro")
    args = ap.parse_args()

    claims_path = ROOT / "cities" / args.city / "claims.jsonl"

    if args.validate or not args.ask:
        errs, counts = validate_claims(claims_path)
        print(f"Claims ledger: {claims_path}")
        print(f"Counts by tier: {counts}")
        if errs:
            print("ERRORS:")
            for e in errs:
                print("  -", e)
            return 1
        print("OK: 0 citation/schema errors.")
        return 0

    if not args.claim_id:
        ap.error("--id is required when using --ask")

    existing_ids = {c.get("id") for c in load_claims(claims_path)}
    if args.claim_id in existing_ids:
        print(f"ERROR: claim id '{args.claim_id}' already exists in {claims_path}")
        return 1

    text, citations = query_perplexity(args.ask, model=args.model)
    # A citation is a lead until someone checks the source against the claim.
    verified = False
    append_claim(
        claims_path,
        claim_id=args.claim_id,
        tier=args.tier,
        topic=args.topic,
        statement=text,
        sources=citations,
        verified=verified,
        notes=f"Perplexity {args.model} query: {args.ask}",
    )
    print(f"Saved {args.claim_id} ({len(citations)} citations, verified={verified}) -> {claims_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
