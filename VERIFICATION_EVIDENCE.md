# Verification Evidence

## Corrected Studionet deployment

- Studio: GenLayer Studio v0.123.9, execution mode Normal (Full Consensus).
- Network: GenLayer Studionet, chain ID 61999.
- Signer: persistent MetaMask Account 2, `0xf6dBF59cCaA56D044c3e7Bb72a136B96C277d52B`.
- Corrected contract: `0x822dbf6c4FAE68e0D01CB3932F8d23b94820566E`.
- Deployment tx: `0x50045124cd356078473621272997e54e4de8e329d3e413afd9365db9ad5fd9b0`; finalized, result SUCCESS.
- The earlier deployment at `0x1Bf77020EAb8A08cA4Fe3DE7dB2e926Ba475D07C` used the pre-correction code. Its first verification write failed because v0.4 `run_nondet` returned a dictionary while the contract accessed `.calldata`. That failed tx was `0x006392ad128e7d34209de5ddcdad0297e5fb743a1a367b7e89bfe36c7db9344f`; it finalized ERROR after three rotations and `get_case_count()` remained 0. The corrected source consumes the dictionary directly.

## Three planned verification writes

| Scenario | Transaction | Finalized result | Consensus / result evidence | Read-only state verification |
|---|---|---|---|---|
| Unique minimum, `audit-unique-01` | `0x53463d80f5fd01cb0785770db3333de74b6db9fac9db46d7a13b2b4f201e5569` | FINALIZED / SUCCESS; fee 0.000095 GEN | Normal Full Consensus; Studio receipt listed 5 validators, 0 rotations. `get_case` returned 8 checked subsets and all six matrix cells: D1 is covered by R1 and R3; D2 by R2 and R3. With input costs R1=3, R2=4, R3=9, the unique least-cost complete set is R1+R2 at total cost 7. The UI truncated the long serialized readback before its selected-ID field; selected set and cost are derived from the visible finalized matrix, costs, and deterministic solver. | `get_case("audit-unique-01")` response accepted; `get_case_count()` returned 1 immediately after this write (3 after all scenarios). |
| Equal-cost tie, `audit-tie-01` | `0x9861b6010230cf650da2fdae8bc3ef2f047d8bddd2f71a6bb4b86159a7e5b100` | FINALIZED / SUCCESS; fee 0.000095 GEN | Normal Full Consensus; Studio receipt listed 5 validators, 0 rotations. Consensus history reached ACCEPTED. Transaction execution output contained both pairs as `covered` and selected only `R_A` from equal-cost alternatives `R_A` and `R_B` (cost 5 each). `get_case` readback returned both coverage cells. | `get_case("audit-tie-01")` response accepted; case count advanced to 2. |
| Infeasible, `audit-noplan-01` | `0x4c88e38ec39ecf2ead332ac648efdc4d6baf37296658516f03a89bdbff39d3d7` | FINALIZED / SUCCESS; fee 0.000094 GEN | Normal Full Consensus; Studio receipt listed 5 validators, 0 rotations. One defect about customer email addresses in application logs was paired with an unrelated logo-resizing fix. | Accepted `get_case("audit-noplan-01")` returned `candidate_subsets_checked: 2`, D1/R1 `not_covered`, `selected_remedy_ids: []`, and `status: "NO_PLAN"`. Final `get_case_count()` returned 3. |

The verification limit was six transactions total: the original deployment, its failed first write, the corrected deployment, and these three scenario writes. No duplicate scenario write was sent. All three new writes finalized successfully; the only failed transaction is the documented pre-correction incident.

## Local checks and limits

| Check | Result | Evidence / limit |
|---|---|---|
| Python syntax compilation | PASS | `PYTHONPYCACHEPREFIX=.pycache python3 -m py_compile remedyset.py tests/test_remedyset.py` |
| Mocked local test suite before correction | PASS | 9 mocked tests passed, but the mock used the wrong `run_nondet` return shape. |
| Focused return-shape regression checks | PASS (mocked) | Three targeted tests passed after aligning the mock with the v0.4 dictionary return. |
| Solver, tie-break, invalid-input and bounded-search tests | PASS (mocked) | Host-only tests; they do not run real consensus. |
| GenVM linter / official direct-test suite | NOT RUN | Host Python was 3.9.6; the official pinned tools require Python 3.12+. |
| Studio schema/load check | PASS | Read-only schema dry-run loaded the pre-correction source and returned the expected ABI. It does not prove execution. |

The consensus results establish agreement over the submitted descriptions, not the real-world truth or technical efficacy of those descriptions. Ambiguous and unsupported statuses were covered by focused mocked tests; the real NO_PLAN scenario used a clearly unrelated remedy.

## Preflight evidence reused

- Brave browser control worked for the Studio workflow.
- MetaMask Account 2 was connected to Studionet and showed 704.997 GEN at preflight. The Studio header continued to show that balance during the verification workflow.
- Studio v0.123.9 and Studionet RPC connectivity were previously confirmed.
- Public GitHub lookup for `alaminvyn/RemedySet` returned 404 during preflight. No repository was published or pushed during this work.
