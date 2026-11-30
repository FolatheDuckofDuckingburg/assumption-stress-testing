from __future__ import annotations
from dataclasses import asdict, dataclass
from enum import Enum
import hashlib, json
from typing import Callable
from ast_ri_directions import ConjectureBrief, ConjectureCandidate, ConjectureGenerator, ResearchBrief, ResearchDirectionGenerator, ResearchProposal
from ast_ri_falsification import FalsificationResult, FalsificationTarget, SearchStatus, search_counterexamples

class OutcomeStatus(str, Enum):
    AWAITING_CONJECTURE_CONTEXT="awaiting_conjecture_context"
    AWAITING_FALSIFICATION_TARGET="awaiting_falsification_target"
    COUNTEREXAMPLE_FOUND="counterexample_found"
    FINITE_SEARCH_NO_COUNTEREXAMPLE="finite_search_no_counterexample"
    SEARCH_INCOMPLETE="search_incomplete"
    NO_VALID_SAMPLES="no_valid_samples"

class RunStatus(str, Enum):
    AWAITING_HUMAN_INPUT="awaiting_human_input"
    COUNTEREXAMPLE_FOUND="counterexample_found"
    FINITE_SEARCH_NO_COUNTEREXAMPLE="finite_search_no_counterexample"
    SEARCH_INCOMPLETE="search_incomplete"
    NO_VALID_SAMPLES="no_valid_samples"

@dataclass(frozen=True, slots=True)
class ConjectureOutcome:
    conjecture: ConjectureCandidate
    status: OutcomeStatus
    falsification_result: FalsificationResult | None
    note: str

@dataclass(frozen=True, slots=True)
class ProposalOutcome:
    proposal: ResearchProposal
    status: OutcomeStatus
    conjectures: tuple[ConjectureOutcome, ...]
    note: str

@dataclass(frozen=True, slots=True)
class DiscoveryRunResult:
    problem_id: str
    status: RunStatus
    proposals: tuple[ProposalOutcome, ...]
    max_candidates: int
    max_conjectures: int
    max_assignments: int
    run_sha256: str
    limitations: tuple[str, ...]
    def to_dict(self): return _jsonable(asdict(self))
    def canonical_json(self): return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))

ConjectureContextFactory=Callable[[ResearchProposal], ConjectureBrief | None]
FalsificationTargetFactory=Callable[[ConjectureCandidate], FalsificationTarget | None]

class DiscoveryPipeline:
    """Coordinate generated candidates with explicit researcher input gates."""
    def __init__(self, research_direction_generator: ResearchDirectionGenerator, conjecture_generator: ConjectureGenerator):
        self.research_direction_generator=research_direction_generator
        self.conjecture_generator=conjecture_generator

    def run(self, brief: ResearchBrief, *, conjecture_context_factory: ConjectureContextFactory,
            falsification_target_factory: FalsificationTargetFactory, max_candidates=3,
            max_conjectures=2, max_assignments=4096):
        _limit(max_candidates,1,5,"max_candidates")
        _limit(max_conjectures,1,5,"max_conjectures")
        _limit(max_assignments,1,100000,"max_assignments")
        proposals=self.research_direction_generator.generate(brief,max_candidates=max_candidates)
        outcomes=[]
        for proposal in proposals:
            context=conjecture_context_factory(proposal)
            if context is None:
                outcomes.append(ProposalOutcome(proposal,OutcomeStatus.AWAITING_CONJECTURE_CONTEXT,(),
                    "Researcher input required: mathematical context, definitions, and reviewed premises."))
                continue
            if not isinstance(context,ConjectureBrief): raise TypeError("conjecture_context_factory must return ConjectureBrief or None.")
            if context.proposal != proposal: raise ValueError("Conjecture brief must preserve the exact generated proposal record.")
            candidates=self.conjecture_generator.generate(context,max_candidates=max_conjectures)
            child=[]
            for candidate in candidates:
                target=falsification_target_factory(candidate)
                if target is None:
                    child.append(ConjectureOutcome(candidate,OutcomeStatus.AWAITING_FALSIFICATION_TARGET,None,
                        "Researcher input required: transcribe the conjecture and select admissible rational samples."))
                    continue
                if not isinstance(target,FalsificationTarget): raise TypeError("falsification_target_factory must return FalsificationTarget or None.")
                _validate_target(target,candidate)
                result=search_counterexamples(target,max_assignments=max_assignments)
                child.append(ConjectureOutcome(candidate,_map_status(result.status),result,_status_note(result.status)))
            outcomes.append(ProposalOutcome(proposal,_aggregate_proposal(child),tuple(child),
                "All generated statements remain conjectural; no proof or discovery is asserted."))
        status=_aggregate_run(outcomes)
        input_data={"problem_id":brief.problem_id,"theory_area":brief.theory_area,
            "problem_statement":brief.problem_statement,"open_questions":list(brief.open_questions),
            "evidence":[asdict(x) for x in brief.evidence],"assumptions":[asdict(x) for x in brief.assumptions]}
        payload={"input":input_data,"status":status.value,"proposals":[_jsonable(asdict(x)) for x in outcomes],
            "max_candidates":max_candidates,"max_conjectures":max_conjectures,"max_assignments":max_assignments}
        digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        limits=("Proposal/conjecture generation is not proof or physical discovery.",
            "A finite rational search can find counterexamples but cannot prove a conjecture.",
            "Researchers must supply mathematical context, definitions, and admissible sample domains.",
            "Novelty, source authenticity, physical consistency, and empirical relevance require separate review.",
            "A counterexample is decisive only if its sample assignment satisfies the actual mathematical domain.")
        return DiscoveryRunResult(brief.problem_id,status,tuple(outcomes),max_candidates,max_conjectures,max_assignments,digest,limits)

def _validate_target(target,conjecture):
    if target.conjecture_id != conjecture.conjecture_id: raise ValueError("Falsification target conjecture_id does not match the candidate.")
    if target.statement != conjecture.statement: raise ValueError("Falsification target statement does not match the conjecture candidate.")
    if target.mathematical_domain != conjecture.mathematical_domain: raise ValueError("Falsification target mathematical_domain does not match the conjecture candidate.")
    if not set(target.evidence_refs).issubset(conjecture.evidence_refs): raise ValueError("Falsification target contains evidence references absent from the conjecture.")
    if not set(target.assumption_refs).issubset(conjecture.assumption_refs): raise ValueError("Falsification target contains assumption references absent from the conjecture.")

def _map_status(status):
    return {SearchStatus.COUNTEREXAMPLE_FOUND:OutcomeStatus.COUNTEREXAMPLE_FOUND,
        SearchStatus.NO_COUNTEREXAMPLE_FOUND:OutcomeStatus.FINITE_SEARCH_NO_COUNTEREXAMPLE,
        SearchStatus.SEARCH_INCOMPLETE:OutcomeStatus.SEARCH_INCOMPLETE,
        SearchStatus.NO_VALID_SAMPLES:OutcomeStatus.NO_VALID_SAMPLES}[status]

def _status_note(status):
    return {SearchStatus.COUNTEREXAMPLE_FOUND:"Exact rational counterexample found; check domain admissibility.",
        SearchStatus.NO_COUNTEREXAMPLE_FOUND:"Finite grid found no counterexample; this is not proof.",
        SearchStatus.SEARCH_INCOMPLETE:"Search budget ended before the grid was exhausted.",
        SearchStatus.NO_VALID_SAMPLES:"No tested assignment produced defined expressions."}[status]

def _aggregate_proposal(children):
    states=[x.status for x in children]
    if OutcomeStatus.COUNTEREXAMPLE_FOUND in states:return OutcomeStatus.COUNTEREXAMPLE_FOUND
    if OutcomeStatus.AWAITING_FALSIFICATION_TARGET in states:return OutcomeStatus.AWAITING_FALSIFICATION_TARGET
    if OutcomeStatus.SEARCH_INCOMPLETE in states:return OutcomeStatus.SEARCH_INCOMPLETE
    if states and all(x is OutcomeStatus.NO_VALID_SAMPLES for x in states):return OutcomeStatus.NO_VALID_SAMPLES
    return OutcomeStatus.FINITE_SEARCH_NO_COUNTEREXAMPLE

def _aggregate_run(outcomes):
    states=[x.status for x in outcomes]
    if not states:return RunStatus.AWAITING_HUMAN_INPUT
    if OutcomeStatus.COUNTEREXAMPLE_FOUND in states:return RunStatus.COUNTEREXAMPLE_FOUND
    if any(x in {OutcomeStatus.AWAITING_CONJECTURE_CONTEXT,OutcomeStatus.AWAITING_FALSIFICATION_TARGET} for x in states):return RunStatus.AWAITING_HUMAN_INPUT
    if OutcomeStatus.SEARCH_INCOMPLETE in states:return RunStatus.SEARCH_INCOMPLETE
    if states and all(x is OutcomeStatus.NO_VALID_SAMPLES for x in states):return RunStatus.NO_VALID_SAMPLES
    return RunStatus.FINITE_SEARCH_NO_COUNTEREXAMPLE

def _limit(value,low,high,name):
    if isinstance(value,bool) or not isinstance(value,int) or not low<=value<=high:raise ValueError(f"{name} must be an integer between {low} and {high}.")

def _jsonable(value):
    if isinstance(value,Enum):return value.value
    if isinstance(value,dict):return {k:_jsonable(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [_jsonable(v) for v in value]
    return value
