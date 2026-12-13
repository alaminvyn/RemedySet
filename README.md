# RemedySet

RemedySet is a standalone GenLayer Intelligent Contract for shared technical-audit remediation planning. Independent validators assess whether each described remedy clearly addresses each described defect. A deterministic solver then selects the minimum-cost complete remedy set or records `NO_PLAN`.

RemedySet assesses descriptions. It does not verify that work was implemented, that a proposed fix is technically correct in the real system, or that it will remain effective in production.

## Limits and rules

- 1–8 defects and 1–8 candidate remedies per case.
- IDs are unique within their type and limited to 24 ASCII letters, digits, `_`, `-`, or `.` characters.
- Descriptions are trimmed and limited to 240 characters each.
- Costs are positive integers from 1 through 1,000,000.
- Total input JSON is limited to 12,000 characters.
- Each of at most 64 defect–remedy pairs receives one of four semantic statuses: `covered`, `not_covered`, `ambiguous`, or `unsupported`.
- Only `covered` contributes to set coverage. Ambiguous, unsupported, and missing cells never count.
- All 2ⁿ subsets are checked, including the empty subset. At eight remedies the bound is 256.
- The winning set minimizes total cost; ties use the lexicographically smallest tuple of sorted remedy IDs.
- A case ID can be finalized once. Final results have no update or delete method.

## Contract interface

`create_case(case_id, defects_json, remedies_json)` accepts JSON text so the public ABI stays compact and bounded.

Example `defects_json`:

```json
[{"id":"D1","description":"The upload endpoint accepts files larger than the documented limit."}]
```

Example `remedies_json`:

```json
[{"id":"R1","description":"Reject uploads above the configured byte limit before storage.","cost":3}]
```

The write returns the finalized result JSON and stores it. Read methods are `get_case(case_id)`, `get_case_count()`, and `get_case_id(index)`. A feasible result has `status: "PLAN"`, selected remedy IDs, total integer cost, the full semantic matrix, and the number of checked subsets. Otherwise it has `status: "NO_PLAN"`, no selected remedies, and uncovered defect IDs.

## Consensus design

The leader requests one status for every pair. Each validator reruns the same bounded semantic assessment against the original defect and remedy descriptions and accepts only if the complete normalized status matrices match. Schema validation is performed in addition to this semantic comparison; it is not the consensus criterion by itself. Any missing, malformed, extra, or unsupported matrix entry fails closed.

Descriptions are JSON-quoted and identified as untrusted data in the prompt. The prompt tells the model to ignore embedded instructions and count coverage only when a remedy directly and clearly addresses a defect as written. This reduces prompt-injection risk but cannot prove a model immune to adversarial text. Validators compare their independent assessments, and any non-`covered` category is excluded from optimization.

Consensus is over the relationship stated in the submitted descriptions. RemedySet has no independent technical evidence source, so a persuasive but false description may still be judged covered by validators. Submitters remain responsible for the truth of their descriptions.

## Development and verification

Contract runner: GenVM v0.4, pinned in `remedyset.py` for Studio v0.123+ / chain ID 61999.

Run the host-only test suite with:

```sh
python3 -m unittest discover -s tests -v
```

These tests use mocked GenLayer bindings and verify deterministic logic and state behavior. They do **not** execute full consensus. The available host Python is 3.9.6; current GenLayer testing/lint packages require Python 3.12+, so `genlayer-test` and `genvm-linter` were not run. Studio v0.123.9 deployed the corrected source to Studionet (chain ID 61999) at `0x822dbf6c4FAE68e0D01CB3932F8d23b94820566E`. Three full-consensus writes finalized successfully; their transaction IDs, readbacks, and limitations are recorded in `VERIFICATION_EVIDENCE.md`. The initial deployment and failed write against the pre-correction source are retained there as incident history.

## Project files

- `remedyset.py` — single-file Intelligent Contract.
- `tests/test_remedyset.py` — deterministic mocked tests.
- `requirements-dev.txt` — pinned official GenLayer lint/test tools for Python 3.12+.
- `REVIEWER_GUIDE.md` — review and reproduction steps.
- `VERIFICATION_EVIDENCE.md` — verification status and evidence.
- `SUBMISSION.md` — concise project description.
- `CHECKPOINT.md` — continuation checkpoint.

## License

MIT. See [LICENSE](LICENSE).
