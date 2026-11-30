import json
import unittest
from unittest.mock import patch

from ast_ri_directions import (
    AssumptionInput,
    EvidenceExcerpt,
    ModelBackendError,
    OllamaChatModel,
    ResearchBrief,
    ResearchDirectionGenerator,
    ReviewStatus,
)


VALID_PROPOSAL = {
    "problem_gap_hypothesis": "A possible gap in how the selected assumptions constrain the result.",
    "research_question": "Does the identity remain valid under the stated boundary condition?",
    "mathematical_direction": "Derive the expression under the modified boundary condition.",
    "expected_consequences": ["A changed boundary term may appear."],
    "consistency_obligations": ["Check covariance and the original limiting case."],
    "falsification_plan": ["Search for a counterexample within the declared domain."],
    "correspondence_plan": ["Recover the established result when the modification is removed."],
    "possible_empirical_implications": "No direct empirical implication is identified at this stage.",
    "evidence_refs": ["ev_1"],
    "assumption_refs": ["asm_1"],
    "limitations": ["The proposal has not been derived or compared with the full literature."],
}


class FakeBackend:
    def __init__(self, payload):
        self.payload = payload
        self.prompt = None

    def generate_json(self, prompt):
        self.prompt = prompt
        return json.dumps(self.payload)


def brief():
    return ResearchBrief(
        problem_id="AST-GR-001",
        theory_area="general_relativity",
        problem_statement="Inspect a bounded mathematical property of Schwarzschild spacetime.",
        open_questions=("Which assumptions are essential to the selected identity?",),
        evidence=(EvidenceExcerpt(
            evidence_id="ev_1",
            source_id="src_1",
            locator="Section 2, equation 4",
            quotation="A reviewer-checked passage from the supplied source.",
            review_status=ReviewStatus.REVIEWED,
        ),),
        assumptions=(AssumptionInput(
            assumption_id="asm_1",
            statement="The metric is static and spherically symmetric.",
            kind="explicit",
        ),),
    )


class ResearchDirectionTests(unittest.TestCase):
    def test_valid_proposal_is_explicitly_unverified(self):
        backend = FakeBackend({"proposals": [VALID_PROPOSAL]})
        result = ResearchDirectionGenerator(backend).generate(brief())
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].epistemic_status, "unverified_proposal")
        self.assertEqual(result[0].novelty_status, "not_assessed")
        self.assertTrue(result[0].literature_review_required)
        self.assertTrue(result[0].proposal_id.startswith("prop_"))

    def test_prompt_limits_domain_and_warns_against_instruction_injection(self):
        backend = FakeBackend({"proposals": [VALID_PROPOSAL]})
        ResearchDirectionGenerator(backend).generate(brief())
        self.assertIn("theoretical-physics area", backend.prompt)
        self.assertIn("untrusted", backend.prompt)
        self.assertIn("ev_1", backend.prompt)

    def test_unknown_evidence_reference_is_rejected(self):
        bad = dict(VALID_PROPOSAL, evidence_refs=["fabricated_source"])
        with self.assertRaisesRegex(ValueError, "not supplied"):
            ResearchDirectionGenerator(FakeBackend({"proposals": [bad]})).generate(brief())

    def test_unknown_assumption_reference_is_rejected(self):
        bad = dict(VALID_PROPOSAL, assumption_refs=["made_up_assumption"])
        with self.assertRaisesRegex(ValueError, "not supplied"):
            ResearchDirectionGenerator(FakeBackend({"proposals": [bad]})).generate(brief())

    def test_unexpected_fields_are_rejected(self):
        bad = dict(VALID_PROPOSAL, claimed_novelty=True)
        with self.assertRaisesRegex(ValueError, "exactly the documented fields"):
            ResearchDirectionGenerator(FakeBackend({"proposals": [bad]})).generate(brief())

    def test_model_cannot_promote_status_to_discovery(self):
        bad = dict(VALID_PROPOSAL, epistemic_status="discovery")
        with self.assertRaisesRegex(ValueError, "exactly the documented fields"):
            ResearchDirectionGenerator(FakeBackend({"proposals": [bad]})).generate(brief())

    def test_too_many_proposals_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "more proposals"):
            ResearchDirectionGenerator(FakeBackend({"proposals": [VALID_PROPOSAL] * 2})).generate(
                brief(), max_candidates=1
            )

    def test_duplicate_questions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate research questions"):
            ResearchDirectionGenerator(FakeBackend({"proposals": [VALID_PROPOSAL, VALID_PROPOSAL]})).generate(brief())

    def test_invalid_json_is_rejected(self):
        class InvalidBackend:
            def generate_json(self, prompt):
                return "not json"
        with self.assertRaisesRegex(ValueError, "not valid JSON"):
            ResearchDirectionGenerator(InvalidBackend()).generate(brief())

    def test_unreviewed_evidence_cannot_enter_brief(self):
        with self.assertRaisesRegex(ValueError, "only reviewed evidence"):
            EvidenceExcerpt("ev", "src", "p. 1", "quote", ReviewStatus.UNREVIEWED)

    def test_non_physics_area_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "approved theoretical-physics"):
            ResearchBrief("p", "neuroscience", "problem", ("question",), (brief().evidence[0],))

    def test_inferred_assumption_requires_rationale(self):
        with self.assertRaisesRegex(ValueError, "rationale"):
            AssumptionInput("asm", "An inferred assumption.", "inferred")

    def test_boolean_candidate_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            ResearchDirectionGenerator(FakeBackend({"proposals": [VALID_PROPOSAL]})).generate(
                brief(), max_candidates=True
            )

    def test_candidate_limit_is_bounded(self):
        with self.assertRaises(ValueError):
            ResearchDirectionGenerator(FakeBackend({"proposals": [VALID_PROPOSAL]})).generate(
                brief(), max_candidates=6
            )


class OllamaAdapterTests(unittest.TestCase):
    def test_only_loopback_http_is_allowed(self):
        OllamaChatModel("local-model")
        OllamaChatModel("local-model", base_url="http://localhost:11434")
        with self.assertRaisesRegex(ValueError, "loopback"):
            OllamaChatModel("model", base_url="https://example.com")
        with self.assertRaisesRegex(ValueError, "loopback"):
            OllamaChatModel("model", base_url="http://192.0.2.1:11434")
        with self.assertRaisesRegex(ValueError, "loopback"):
            OllamaChatModel("model", base_url="http://user@localhost:11434")
        with self.assertRaisesRegex(ValueError, "loopback"):
            OllamaChatModel("model", base_url="http://localhost:11434/path")

    def test_local_request_uses_json_mode_and_returns_content(self):
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                return json.dumps({"message": {"content": "{\"proposals\": []}"}}).encode()

        model = OllamaChatModel("local-model")
        with patch("ast_ri_directions.generator.request.urlopen", return_value=Response()) as mocked:
            result = model.generate_json("make a proposal")
        self.assertIn("proposals", result)
        request_obj = mocked.call_args.args[0]
        payload = json.loads(request_obj.data.decode())
        self.assertEqual(payload["format"], "json")
        self.assertEqual(payload["model"], "local-model")
        self.assertTrue(request_obj.full_url.startswith("http://127.0.0.1:11434/"))

    def test_bad_ollama_response_raises_backend_error(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b"{}"
        with patch("ast_ri_directions.generator.request.urlopen", return_value=Response()):
            with self.assertRaises(ModelBackendError):
                OllamaChatModel("local-model").generate_json("prompt")


if __name__ == "__main__":
    unittest.main()
