import unittest
from ast_ri_directions import AssumptionInput,ConjectureBrief,ConjectureCandidate,EvidenceExcerpt,ResearchBrief,ResearchProposal
from ast_ri_falsification import FalsificationTarget,SampleDomain
from ast_ri_discovery import DiscoveryPipeline,OutcomeStatus,RunStatus

class FakeResearch:
    def __init__(self,items):self.items=items
    def generate(self,brief,*,max_candidates):return tuple(self.items[:max_candidates])
class FakeConjecture:
    def __init__(self,items):self.items=items
    def generate(self,brief,*,max_candidates):return tuple(self.items[:max_candidates])

def brief():
    return ResearchBrief("AST-CST-001","causal_set_theory","Inspect a finite-order invariant.",
        ("Does the invariant obey the candidate bound?",),
        (EvidenceExcerpt("ev1","src1","Section 2","Reviewed definition."),),
        (AssumptionInput("asm1","The order is finite.","explicit"),))
def proposal():
    return ResearchProposal("p1","AST-CST-001","causal_set_theory","A possible finite-order bound.",
        "Does the invariant obey the candidate bound?","Derive a combinatorial inequality.",
        ("A finite bound may follow.",),("Check order-isomorphism invariance.",),
        ("Enumerate finite orders.",),("Recover chain and antichain limits.",),
        "No direct empirical implication is identified.",("ev1",),("asm1",),("Unverified.",))
def conjecture():
    return ConjectureCandidate("c1","p1","AST-CST-001","causal_set_theory",
        "For all real x, x**2 >= x.",r"x^2 \\geq x","The real line.",
        ("x is real.",),("x is a real variable.",),("Factor the difference.",),
        ("Search rational points.",),("Check x=0 and x=1.",),("Recover equality at 0 and 1.",),
        ("ev1",),("asm1",),("Unproved.",))
def context(p):
    return ConjectureBrief(p,"Finite rational test.","The real line.",("x is real.",),
        (EvidenceExcerpt("ev1","src1","Section 2","Reviewed definition."),),
        (AssumptionInput("asm1","The order is finite.","explicit"),))
def target(c,**kw):
    return FalsificationTarget(kw.get("conjecture_id",c.conjecture_id),kw.get("statement",c.statement),
        kw.get("domain",c.mathematical_domain),"These rational points are admissible.",
        kw.get("left","x**2"),kw.get("relation",">="),kw.get("right","x"),
        (SampleDomain("x",kw.get("values",("0","1/2","1"))),),
        kw.get("evidence",("ev1",)),kw.get("assumptions",("asm1",)))

class PipelineTests(unittest.TestCase):
    def pipeline(self):return DiscoveryPipeline(FakeResearch([proposal()]),FakeConjecture([conjecture()]))
    def test_full_pipeline_finds_counterexample(self):
        r=self.pipeline().run(brief(),conjecture_context_factory=context,falsification_target_factory=target)
        self.assertIs(r.status,RunStatus.COUNTEREXAMPLE_FOUND)
        self.assertEqual(r.proposals[0].conjectures[0].falsification_result.counterexample,(("x","1/2"),))
    def test_missing_context_waits_for_human(self):
        r=self.pipeline().run(brief(),conjecture_context_factory=lambda _:None,falsification_target_factory=target)
        self.assertIs(r.status,RunStatus.AWAITING_HUMAN_INPUT)
        self.assertIs(r.proposals[0].status,OutcomeStatus.AWAITING_CONJECTURE_CONTEXT)
    def test_missing_target_waits_for_human(self):
        r=self.pipeline().run(brief(),conjecture_context_factory=context,falsification_target_factory=lambda _:None)
        self.assertIs(r.status,RunStatus.AWAITING_HUMAN_INPUT)
        self.assertIs(r.proposals[0].conjectures[0].status,OutcomeStatus.AWAITING_FALSIFICATION_TARGET)
    def test_finite_grid_without_counterexample_is_not_proof(self):
        r=self.pipeline().run(brief(),conjecture_context_factory=context,
            falsification_target_factory=lambda c:target(c,left="x**2",relation=">=",right="0",values=("-1","0","1")))
        self.assertIs(r.status,RunStatus.FINITE_SEARCH_NO_COUNTEREXAMPLE)
        self.assertTrue(any("cannot prove" in x.lower() for x in r.limitations))
    def test_incomplete_search_propagates(self):
        r=self.pipeline().run(brief(),conjecture_context_factory=context,
            falsification_target_factory=lambda c:target(c,left="x**2",relation=">=",right="0",values=("-2","-1","0","1","2")),
            max_assignments=2)
        self.assertIs(r.status,RunStatus.SEARCH_INCOMPLETE)
    def test_invalid_sample_grid_propagates(self):
        r=self.pipeline().run(brief(),conjecture_context_factory=context,
            falsification_target_factory=lambda c:target(c,left="1/x",relation=">",right="0",values=("0",)))
        self.assertIs(r.status,RunStatus.NO_VALID_SAMPLES)
    def test_mismatched_target_identity_rejected(self):
        with self.assertRaisesRegex(ValueError,"conjecture_id"):
            self.pipeline().run(brief(),conjecture_context_factory=context,
                falsification_target_factory=lambda c:target(c,conjecture_id="wrong"))
    def test_mismatched_statement_rejected(self):
        with self.assertRaisesRegex(ValueError,"statement"):
            self.pipeline().run(brief(),conjecture_context_factory=context,
                falsification_target_factory=lambda c:target(c,statement="wrong"))
    def test_mismatched_domain_rejected(self):
        with self.assertRaisesRegex(ValueError,"mathematical_domain"):
            self.pipeline().run(brief(),conjecture_context_factory=context,
                falsification_target_factory=lambda c:target(c,domain="wrong"))
    def test_unlinked_evidence_and_assumptions_rejected(self):
        with self.assertRaisesRegex(ValueError,"evidence references"):
            self.pipeline().run(brief(),conjecture_context_factory=context,
                falsification_target_factory=lambda c:target(c,evidence=("fake",)))
        with self.assertRaisesRegex(ValueError,"assumption references"):
            self.pipeline().run(brief(),conjecture_context_factory=context,
                falsification_target_factory=lambda c:target(c,assumptions=("fake",)))
    def test_run_hash_is_deterministic(self):
        kw=dict(conjecture_context_factory=context,falsification_target_factory=target)
        a=self.pipeline().run(brief(),**kw);b=self.pipeline().run(brief(),**kw)
        self.assertEqual(a.run_sha256,b.run_sha256)
        self.assertEqual(len(a.run_sha256),64)
    def test_limits_are_checked_before_any_context(self):
        with self.assertRaises(ValueError):
            self.pipeline().run(brief(),conjecture_context_factory=lambda _:None,
                falsification_target_factory=target,max_assignments=True)

if __name__=="__main__":unittest.main()
