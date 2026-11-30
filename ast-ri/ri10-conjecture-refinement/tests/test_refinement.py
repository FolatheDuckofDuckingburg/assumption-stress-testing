import json,unittest
from dataclasses import replace
from ast_ri_directions import ConjectureCandidate
from ast_ri_falsification import FalsificationTarget,SampleDomain,search_counterexamples
from ast_ri_refinement import ConjectureRefinementGenerator,ConjectureRevisionBrief

VALID={
"revision_hypothesis":"The original inequality is too broad over the full real line.",
"revised_statement":"For x outside (0,1), x**2 >= x.",
"revised_formal_expression":r"x\\notin(0,1)\\Rightarrow x^2\\geq x",
"proposed_domain_change":"Restrict the claim to x <= 0 or x >= 1.",
"domain_change_justification":"The factorization x(x-1) changes sign on (0,1); the restriction needs independent physical justification.",
"modified_hypotheses":["The variable is restricted to x <= 0 or x >= 1."],
"next_proof_strategy":["Factor x**2-x and analyze its sign."],
"next_falsification_strategy":["Test points near the interval boundaries."],
"remaining_obligations":["Establish that the restricted domain follows from the physical model."],
"evidence_refs":["ev1"],"assumption_refs":["asm1"],
"limitations":["This is an unverified revision suggestion, not a theorem."]}

class FakeBackend:
    def __init__(self,payload):self.payload=payload;self.prompt=""
    def generate_json(self,prompt):self.prompt=prompt;return json.dumps(self.payload)

def brief():
    c=ConjectureCandidate("c1","p1","AST-CST-001","causal_set_theory",
        "For every real x, x**2 >= x.",r"x^2\\geq x","The real line.",
        ("x is real.",),("x is a real variable.",),("Factor the difference.",),
        ("Search rational points.",),("Check x=0 and x=1.",),("Recover equality at 0 and 1.",),
        ("ev1",),("asm1",),("Unproved.",))
    t=FalsificationTarget("c1",c.statement,c.mathematical_domain,
        "Rational sample values are admissible in the real line.","x**2",">=","x",
        (SampleDomain("x",("0","1/2","1")),),("ev1",),("asm1",))
    return ConjectureRevisionBrief(c,t,search_counterexamples(t),"The variable is real-valued.")

class RefinementTests(unittest.TestCase):
    def test_valid_revision_is_pending_and_unverified(self):
        r=ConjectureRefinementGenerator(FakeBackend({"revisions":[VALID]})).generate(brief())[0]
        self.assertEqual(r.epistemic_status,"revision_suggestion_unverified")
        self.assertEqual(r.review_status,"pending_human_review")
        self.assertEqual(r.formalization_status,"not_machine_checked")
        self.assertEqual(r.novelty_status,"not_assessed")
        self.assertIn("x=1/2",r.counterexample_summary)
    def test_prompt_preserves_counterexample(self):
        b=FakeBackend({"revisions":[VALID]});ConjectureRefinementGenerator(b).generate(brief())
        self.assertIn("do not discard",b.prompt.lower());self.assertIn("1/2",b.prompt)
    def test_requires_counterexample(self):
        from ast_ri_falsification import FalsificationResult,SearchStatus
        x=brief()
        fake=FalsificationResult("c1","a"*64,SearchStatus.NO_COUNTEREXAMPLE_FOUND,">=",2,2,2,0,True,(), "","", "0.1.0",("finite search",))
        with self.assertRaisesRegex(ValueError,"counterexample_found"):ConjectureRevisionBrief(x.conjecture,x.target,fake,"context")
    def test_rejects_mismatched_result_identity(self):
        x=brief()
        with self.assertRaisesRegex(ValueError,"does not belong"):ConjectureRevisionBrief(x.conjecture,x.target,replace(x.result,conjecture_id="other"),"context")
    def test_rejects_tampered_counterexample_result(self):
        x=brief()
        with self.assertRaisesRegex(ValueError,"does not reproduce"):ConjectureRevisionBrief(x.conjecture,x.target,replace(x.result,evaluated_left="999"),x.additional_context)
    def test_rejects_unlinked_evidence(self):
        with self.assertRaisesRegex(ValueError,"not attached"):ConjectureRefinementGenerator(FakeBackend({"revisions":[dict(VALID,evidence_refs=["fake"])]})).generate(brief())
    def test_rejects_unlinked_assumption(self):
        with self.assertRaisesRegex(ValueError,"not attached"):ConjectureRefinementGenerator(FakeBackend({"revisions":[dict(VALID,assumption_refs=["fake"])]})).generate(brief())
    def test_rejects_extra_status_field(self):
        with self.assertRaisesRegex(ValueError,"exactly the documented"):ConjectureRefinementGenerator(FakeBackend({"revisions":[dict(VALID,status="proved")]})).generate(brief())
    def test_rejects_too_many_suggestions(self):
        with self.assertRaisesRegex(ValueError,"more revision"):ConjectureRefinementGenerator(FakeBackend({"revisions":[VALID,VALID]})).generate(brief(),max_suggestions=1)
    def test_rejects_duplicate_revisions(self):
        with self.assertRaisesRegex(ValueError,"duplicate revision"):ConjectureRefinementGenerator(FakeBackend({"revisions":[VALID,VALID]})).generate(brief())
    def test_rejects_invalid_json(self):
        class Bad:
            def generate_json(self,prompt):return "not json"
        with self.assertRaisesRegex(ValueError,"not valid JSON"):ConjectureRefinementGenerator(Bad()).generate(brief())
    def test_rejects_invalid_limit(self):
        with self.assertRaises(ValueError):ConjectureRefinementGenerator(FakeBackend({"revisions":[VALID]})).generate(brief(),max_suggestions=4)

if __name__=="__main__":unittest.main()
