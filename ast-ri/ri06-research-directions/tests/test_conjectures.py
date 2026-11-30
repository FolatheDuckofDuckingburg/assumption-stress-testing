import json
import unittest

from ast_ri_directions import (
    AssumptionInput,
    ConjectureBrief,
    ConjectureGenerator,
    EvidenceExcerpt,
    ResearchProposal,
    ReviewStatus,
)


VALID_CONJECTURE = {
    "statement": "Under the stated regularity assumptions, the candidate invariant is bounded by the proposed expression.",
    "formal_expression": r"\mathcal{I}(P) \leq C(P)",
    "mathematical_domain": "Finite causal orders in the specified dimension and finite cardinality regime.",
    "hypotheses": ["The order is finite and satisfies the stated causal constraints."],
    "definitions": ["The invariant is defined from the supplied order relation."],
    "proof_strategy": ["Seek a combinatorial bound by partitioning comparable and incomparable pairs."],
    "counterexample_strategy": ["Enumerate small orders and search for a violation."],
    "boundary_cases": ["Check the smallest admissible orders and degenerate chains."],
    "correspondence_checks": ["Recover the known limiting behaviour in the chain case."],
    "evidence_refs": ["ev_1"],
    "assumption_refs": ["asm_1"],
    "limitations": ["The statement is conjectural and its formal expression has not been machine-checked."],
}


class FakeBackend:
    def __init__(self, payload):
        self.payload = payload
        self.prompt = None

    def generate_json(self, prompt):
        self.prompt = prompt
        return json.dumps(self.payload)


def conjecture_brief():
    proposal = ResearchProposal(
        proposal_id="prop_1",
        problem_id="AST-CST-001",
        theory_area="causal_set_theory",
        problem_gap_hypothesis="A finite-order invariant may obey a stronger bound.",
        research_question="Can the invariant be bounded for the selected finite orders?",
        mathematical_direction="Study exact finite-order enumeration and derive a combinatorial bound.",
        expected_consequences=("A candidate inequality may follow.",),
        consistency_obligations=("Check invariance under order isomorphism.",),
        falsification_plan=("Enumerate small finite orders.",),
        correspondence_plan=("Recover the chain and antichain limits.",),
        possible_empirical_implications="No direct empirical implication is currently identified.",
        evidence_refs=("ev_1",),
        assumption_refs=("asm_1",),
        limitations=("The proposal is unverified.",),
    )
    return ConjectureBrief(
        proposal=proposal,
        mathematical_context="A finite partially ordered set with a specified order relation.",
        domain_description="Finite causal orders in a fixed dimension, initially at small cardinality.",
        definitions=("A causal order is a locally finite partial order.",),
        evidence=(EvidenceExcerpt("ev_1", "src_1", "Section 3", "Reviewed mathematical definition."),),
        assumptions=(AssumptionInput("asm_1", "The order is finite.", "explicit"),),
    )


class ConjectureGenerationTests(unittest.TestCase):
    def test_valid_candidate_is_marked_unproven_and_unchecked(self):
        result = ConjectureGenerator(FakeBackend({"conjectures": [VALID_CONJECTURE]})).generate(
            conjecture_brief()
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].epistemic_status, "conjecture_unproven")
        self.assertEqual(result[0].formalization_status, "not_machine_checked")
        self.assertEqual(result[0].novelty_status, "not_assessed")
        self.assertTrue(result[0].literature_review_required)
        self.assertTrue(result[0].conjecture_id.startswith("conj_"))

    def test_prompt_requires_counterexample_and_correspondence_checks(self):
        backend = FakeBackend({"conjectures": [VALID_CONJECTURE]})
        ConjectureGenerator(backend).generate(conjecture_brief())
        self.assertIn("counterexample", backend.prompt)
        self.assertIn("as a theorem", backend.prompt)
        self.assertIn("ev_1", backend.prompt)

    def test_unknown_evidence_reference_is_rejected(self):
        bad = dict(VALID_CONJECTURE, evidence_refs=["invented_source"])
        with self.assertRaisesRegex(ValueError, "evidence not supplied"):
            ConjectureGenerator(FakeBackend({"conjectures": [bad]})).generate(conjecture_brief())

    def test_unknown_assumption_reference_is_rejected(self):
        bad = dict(VALID_CONJECTURE, assumption_refs=["invented_assumption"])
        with self.assertRaisesRegex(ValueError, "assumptions not supplied"):
            ConjectureGenerator(FakeBackend({"conjectures": [bad]})).generate(conjecture_brief())

    def test_unexpected_status_field_is_rejected(self):
        bad = dict(VALID_CONJECTURE, status="theorem")
        with self.assertRaisesRegex(ValueError, "exactly the documented fields"):
            ConjectureGenerator(FakeBackend({"conjectures": [bad]})).generate(conjecture_brief())

    def test_too_many_conjectures_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "more conjectures"):
            ConjectureGenerator(FakeBackend({"conjectures": [VALID_CONJECTURE] * 2})).generate(
                conjecture_brief(), max_candidates=1
            )

    def test_duplicate_conjectures_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate conjectures"):
            ConjectureGenerator(FakeBackend({"conjectures": [VALID_CONJECTURE, VALID_CONJECTURE]})).generate(
                conjecture_brief()
            )

    def test_invalid_json_is_rejected(self):
        class InvalidBackend:
            def generate_json(self, prompt):
                return "not json"
        with self.assertRaisesRegex(ValueError, "not valid JSON"):
            ConjectureGenerator(InvalidBackend()).generate(conjecture_brief())

    def test_non_string_model_response_is_rejected(self):
        class InvalidBackend:
            def generate_json(self, prompt):
                return None
        with self.assertRaisesRegex(ValueError, "not valid JSON"):
            ConjectureGenerator(InvalidBackend()).generate(conjecture_brief())

    def test_brief_requires_proposal_evidence_to_be_present(self):
        brief = conjecture_brief()
        bad_proposal = ResearchProposal(
            proposal_id="prop_2", problem_id=brief.proposal.problem_id,
            theory_area=brief.proposal.theory_area,
            problem_gap_hypothesis="gap", research_question="question",
            mathematical_direction="direction", expected_consequences=("consequence",),
            consistency_obligations=("check",), falsification_plan=("falsify",),
            correspondence_plan=("correspond",), possible_empirical_implications="none",
            evidence_refs=("missing_evidence",), assumption_refs=("asm_1",),
            limitations=("limit",),
        )
        with self.assertRaisesRegex(ValueError, "evidence references"):
            ConjectureBrief(
                bad_proposal, brief.mathematical_context, brief.domain_description,
                brief.definitions, brief.evidence, brief.assumptions,
            )

    def test_conjecture_limit_is_bounded(self):
        with self.assertRaises(ValueError):
            ConjectureGenerator(FakeBackend({"conjectures": [VALID_CONJECTURE]})).generate(
                conjecture_brief(), max_candidates=6
            )


if __name__ == "__main__":
    unittest.main()
