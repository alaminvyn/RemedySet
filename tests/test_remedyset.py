"""Local mocked tests. These do not execute GenVM or real validator consensus."""

import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path


class FakeUserError(Exception):
    pass


class FakeReturn:
    def __init__(self, calldata):
        self.calldata = calldata


def _identity_decorator(fn):
    return fn


def _load_contract():
    genlayer = types.ModuleType("genlayer")
    genlayer.contract = types.SimpleNamespace(Contract=object)
    genlayer.public = types.SimpleNamespace(
        write=_identity_decorator, view=_identity_decorator
    )
    genlayer.vm = types.SimpleNamespace(
        UserError=FakeUserError,
        Return=FakeReturn,
    )

    def run_nondet(leader_fn, validator_fn):
        result = FakeReturn(leader_fn())
        if not validator_fn(result):
            raise FakeUserError("validator disagreement")
        # GenVM v0.4 returns the consensus calldata directly, not a Return wrapper.
        return result.calldata

    genlayer.vm.run_nondet = run_nondet
    genlayer.nondet = types.SimpleNamespace(exec_prompt=lambda *a, **k: None)
    storage = types.ModuleType("genlayer.storage")
    storage.DynArray = list
    storage.TreeMap = dict
    with unittest.mock.patch.dict(
        sys.modules, {"genlayer": genlayer, "genlayer.storage": storage}
    ):
        path = Path(__file__).resolve().parents[1] / "remedyset.py"
        spec = importlib.util.spec_from_file_location("remedyset_under_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    module.gl = genlayer
    return module


import unittest.mock

rs = _load_contract()


def inputs(defect_ids, remedy_specs):
    defects = [
        {"id": defect_id, "description": "Documented technical defect " + defect_id}
        for defect_id in defect_ids
    ]
    remedies = [
        {
            "id": remedy_id,
            "description": "Proposed technical remedy " + remedy_id,
            "cost": cost,
        }
        for remedy_id, cost in remedy_specs
    ]
    return json.dumps(defects), json.dumps(remedies)


def matrix(defect_ids, remedy_ids, covered_pairs, other_status="not_covered"):
    return {
        "coverage": [
            {
                "defect_id": defect_id,
                "remedy_id": remedy_id,
                "status": (
                    "covered"
                    if (defect_id, remedy_id) in covered_pairs
                    else other_status
                ),
            }
            for defect_id in defect_ids
            for remedy_id in remedy_ids
        ]
    }


class RemedySetTests(unittest.TestCase):
    def test_global_minimum_beats_locally_attractive_partial_fix(self):
        defects = [{"id": x} for x in ("D1", "D2", "D3")]
        remedies = [
            {"id": "A", "cost": 4},
            {"id": "B", "cost": 4},
            {"id": "C", "cost": 5},
            {"id": "D", "cost": 5},
        ]
        cover = {
            (defect["id"], remedy["id"]): "not_covered"
            for defect in defects
            for remedy in remedies
        }
        cover.update({
            ("D1", "A"): "covered",
            ("D2", "A"): "covered",
            ("D3", "B"): "covered",
            ("D1", "C"): "covered",
            ("D2", "D"): "covered",
            ("D3", "D"): "covered",
        })
        result = rs._solve(defects, remedies, cover)
        self.assertEqual(result["selected_remedy_ids"], ["A", "B"])
        self.assertEqual(result["total_cost"], 8)

    def test_lexicographic_tie_break_is_order_independent(self):
        defects = [{"id": "D1"}]
        remedies = [{"id": "Z", "cost": 3}, {"id": "A", "cost": 3}]
        cover = {("D1", "Z"): "covered", ("D1", "A"): "covered"}
        self.assertEqual(rs._solve(defects, remedies, cover)["selected_remedy_ids"], ["A"])
        self.assertEqual(
            rs._solve(defects, list(reversed(remedies)), cover)["selected_remedy_ids"],
            ["A"],
        )

    def test_ambiguous_and_unsupported_cells_never_cover(self):
        defects = [{"id": "D1"}, {"id": "D2"}]
        remedies = [{"id": "R1", "cost": 1}, {"id": "R2", "cost": 1}]
        cover = {
            ("D1", "R1"): "covered",
            ("D2", "R1"): "ambiguous",
            ("D1", "R2"): "unsupported",
            ("D2", "R2"): "not_covered",
        }
        result = rs._solve(defects, remedies, cover)
        self.assertEqual(result["status"], "NO_PLAN")
        self.assertEqual(result["uncovered_defect_ids"], ["D2"])

    def test_solver_checks_at_most_256_subsets_at_bound(self):
        defects = [{"id": "D1"}]
        remedies = [{"id": "R%02d" % i, "cost": i + 1} for i in range(8)]
        cover = {("D1", r["id"]): "covered" for r in remedies}
        result = rs._solve(defects, remedies, cover)
        self.assertEqual(result["candidate_subsets_checked"], 256)

    def test_malformed_matrix_missing_pairs_and_untrusted_ids_fail_closed(self):
        defects = [{"id": "D1"}]
        remedies = [{"id": "R1"}]
        self.assertIsNone(rs._normalize_assessment({}, defects, remedies))
        bad_id = {"coverage": [{"defect_id": [], "remedy_id": "R1", "status": "covered"}]}
        self.assertIsNone(rs._normalize_assessment(bad_id, defects, remedies))

    def test_input_rejects_duplicate_ids_invalid_cost_and_oversize(self):
        duplicate_defects = json.dumps(
            [
                {"id": "D1", "description": "one"},
                {"id": "D1", "description": "two"},
            ]
        )
        remedies = json.dumps([{"id": "R1", "description": "fix", "cost": 1}])
        with self.assertRaises(FakeUserError):
            rs._parse_inputs("case1", duplicate_defects, remedies)
        for invalid_cost in (0, -1, 1000001, True, 1.5):
            bad_remedy = json.dumps(
                [{"id": "R1", "description": "fix", "cost": invalid_cost}]
            )
            with self.assertRaises(FakeUserError):
                rs._parse_inputs("case1", json.dumps([{"id": "D1", "description": "bug"}]), bad_remedy)
        with self.assertRaises(FakeUserError):
            rs._parse_inputs("case1", " " * (rs.MAX_CASE_JSON_CHARS + 1), remedies)

    def test_create_case_records_immutable_result_and_readback(self):
        defects_json, remedies_json = inputs(["D1"], [("R1", 2)])
        llm_result = matrix(["D1"], ["R1"], {("D1", "R1")})
        calls = []
        rs.gl.nondet.exec_prompt = lambda *a, **k: calls.append(a[0]) or llm_result
        contract = rs.RemedySet()
        contract.case_ids = []
        contract.case_results = {}
        encoded = contract.create_case("case1", defects_json, remedies_json)
        result = json.loads(encoded)
        self.assertEqual(result["status"], "PLAN")
        self.assertEqual(result["selected_remedy_ids"], ["R1"])
        self.assertEqual(len(calls), 2, "leader and validator must assess independently")
        self.assertEqual(contract.get_case("case1"), encoded)
        self.assertEqual(contract.get_case_count(), 1)
        self.assertEqual(contract.get_case_id(0), "case1")
        with self.assertRaises(FakeUserError):
            contract.create_case("case1", defects_json, remedies_json)
        self.assertEqual(contract.get_case_count(), 1)

    def test_independent_semantic_disagreement_prevents_state_write(self):
        defects_json, remedies_json = inputs(["D1"], [("R1", 2)])
        leader_matrix = matrix(["D1"], ["R1"], {("D1", "R1")})
        validator_matrix = matrix(["D1"], ["R1"], set())
        assessments = iter([leader_matrix, validator_matrix])
        rs.gl.nondet.exec_prompt = lambda *a, **k: next(assessments)
        contract = rs.RemedySet()
        contract.case_ids = []
        contract.case_results = {}
        with self.assertRaises(FakeUserError):
            contract.create_case("case3", defects_json, remedies_json)
        self.assertEqual(contract.get_case_count(), 0)
        self.assertNotIn("case3", contract.case_results)

    def test_ambiguous_contract_case_persists_no_plan(self):
        defects_json, remedies_json = inputs(["D1"], [("R1", 2)])
        llm_result = matrix(["D1"], ["R1"], set(), other_status="ambiguous")
        rs.gl.nondet.exec_prompt = lambda *a, **k: llm_result
        contract = rs.RemedySet()
        contract.case_ids = []
        contract.case_results = {}
        result = json.loads(contract.create_case("case2", defects_json, remedies_json))
        self.assertEqual(result["status"], "NO_PLAN")
        self.assertEqual(result["selected_remedy_ids"], [])
        self.assertEqual(result["uncovered_defect_ids"], ["D1"])


if __name__ == "__main__":
    unittest.main()
