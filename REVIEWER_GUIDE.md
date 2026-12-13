# Reviewer Guide

## What to review

RemedySet resolves a specific multi-party audit question: which proposed remedies clearly cover the defects recorded in an agreed audit, and what is the cheapest complete selection? Validators independently assess all defect–remedy pairs. Deterministic code—not an LLM—enumerates subsets and chooses the minimum-cost plan.

The result is a coverage judgment over descriptions only. It is not proof of implementation, engineering soundness, or future effectiveness.

## Reproduce local checks

1. Use Python 3.12 or newer and install the pinned tools in `requirements-dev.txt`.
2. Run `genvm-lint check remedyset.py` and `python3 -m unittest discover -s tests -v`.
3. A schema-only dry-run verified that Studio v0.123.9 can load the source under its pinned runner. It checks loading and ABI only.
4. Runtime and validator consensus were exercised through Studio's UI on Studionet (chain ID 61999). See `VERIFICATION_EVIDENCE.md` for transaction receipts, consensus results, and finalized readbacks.

The mocked suite and schema dry-run are not substitutes for runtime consensus. The official linter and direct-test suite were not run; real consensus evidence is limited to the three documented verification cases and their tested descriptions.

## Contract flow

1. `create_case` validates and normalizes bounded JSON inputs. Invalid costs, duplicate IDs, malformed fields, and oversized descriptions revert before state changes.
2. The leader produces a four-state coverage matrix. A validator independently assesses the original text and the contract compares every normalized pair status.
3. The deterministic solver checks all subsets and uses `(total_cost, sorted_remedy_ids)` as its ordering key.
4. The full result is stored under a globally unique case ID. The contract exposes read-only lookup methods; there is no edit or delete path.

## Limits to the security claims

User descriptions remain adversarial input. JSON delimiting and explicit prompt instructions help, but do not eliminate prompt injection. Consensus reduces reliance on one assessment; it does not prove the descriptions truthful. Non-`covered` statuses do not count, and malformed or incomplete matrices do not produce a plan.
