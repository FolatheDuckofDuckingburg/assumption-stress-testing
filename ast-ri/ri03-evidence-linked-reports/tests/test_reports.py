import unittest

from ast_ri_reports import (
    AssumptionReference,
    CheckRecord,
    CheckStatus,
    Conclusion,
    CounterexampleRecord,
    EvidenceRecord,
    ReportValidationError,
    ReviewStatus,
    StressTestReport,
    manifest_digest,
    validate_report,
)


KNOWN = dict(
    known_source_ids={"src_primary", "src_review"},
    known_claim_ids={"clm_target"},
    known_equation_ids={"eq_field"},
    known_assumption_ids={"asm_boundary"},
)
DIGEST = manifest_digest(
    source_digests=["a" * 64, "b" * 64],
    record_ids=["clm_target", "eq_field", "asm_boundary"],
)


def evidence(status=ReviewStatus.REVIEWED):
    return EvidenceRecord(
        evidence_id="ev_1",
        source_id="src_primary",
        locator="Section 2, equation 4",
        quotation="The exact source quotation is recorded here.",
        linked_claim_id="clm_target",
        review_status=status,
    )


def check(status=CheckStatus.PASSED, review=ReviewStatus.REVIEWED):
    return CheckRecord(
        check_id="chk_1",
        method="Independent symbolic substitution into the stated equation",
        status=status,
        result_summary="The tested identity holds under the recorded assumptions.",
        evidence_ids=("ev_1",),
        limitations="This checks algebraic consistency only.",
        tool_name="SymPy",
        tool_version="recorded-by-caller",
        reproducibility_ref="artifact:calculation-001",
        review_status=review,
    )


def report(
    conclusion=Conclusion.SUPPORTED_WITHIN_SCOPE,
    *,
    evidence_records=None,
    checks=None,
    counterexamples=(),
):
    return StressTestReport(
        report_id="rpt_001",
        target_claim_id="clm_target",
        target_source_id="src_primary",
        target_statement="A bounded theoretical-physics claim.",
        assumptions=(
            AssumptionReference(
                assumption_id="asm_boundary",
                kind="explicit",
            ),
        ),
        evidence=tuple(evidence_records if evidence_records is not None else [evidence()]),
        checks=tuple(checks if checks is not None else [check()]),
        counterexamples=tuple(counterexamples),
        conclusion=conclusion,
        conclusion_rationale="The conclusion is limited to the stated assumptions and checks.",
        input_manifest_sha256=DIGEST,
        limitations=("No claim about empirical confirmation is made.",),
    )


class ReportValidationTests(unittest.TestCase):
    def test_supported_report_passes_only_with_reviewed_evidence_and_checks(self):
        validate_report(report(), **KNOWN)

    def test_unreviewed_evidence_cannot_support_claim(self):
        with self.assertRaises(ReportValidationError):
            validate_report(
                report(evidence_records=[evidence(ReviewStatus.UNREVIEWED)]),
                **KNOWN,
            )

    def test_inconclusive_check_cannot_support_claim(self):
        with self.assertRaises(ReportValidationError):
            validate_report(report(checks=[check(CheckStatus.INCONCLUSIVE)]), **KNOWN)

    def test_failed_check_cannot_support_claim(self):
        with self.assertRaises(ReportValidationError):
            validate_report(report(checks=[check(CheckStatus.FAILED)]), **KNOWN)

    def test_insufficient_evidence_is_valid_abstention(self):
        candidate = report(
            Conclusion.INSUFFICIENT_EVIDENCE,
            evidence_records=[],
            checks=[],
        )
        validate_report(candidate, **KNOWN)

    def test_contradicted_requires_reviewed_counterexample_or_failed_check(self):
        with self.assertRaises(ReportValidationError):
            validate_report(
                report(Conclusion.CONTRADICTED, checks=[]),
                **KNOWN,
            )
        counterexample = CounterexampleRecord(
            counterexample_id="ce_1",
            source_id="src_review",
            locator="Section 5, paragraph 3",
            evidence_quote="A source passage that conflicts with the target claim.",
            relevance_argument="It applies under the same stated domain and assumptions.",
            review_status=ReviewStatus.REVIEWED,
        )
        validate_report(
            report(Conclusion.CONTRADICTED, counterexamples=[counterexample]),
            **KNOWN,
        )

    def test_unknown_references_are_rejected(self):
        bad = report()
        object.__setattr__(bad.evidence[0], "source_id", "src_missing")
        with self.assertRaises(ReportValidationError):
            validate_report(bad, **KNOWN)

    def test_inferred_assumption_requires_rationale(self):
        with self.assertRaises(ValueError):
            AssumptionReference("asm_boundary", "inferred")

    def test_serialization_is_deterministic_and_enum_safe(self):
        first = report().canonical_json()
        second = report().canonical_json()
        self.assertEqual(first, second)
        self.assertIn('"supported_within_scope"', first)

    def test_manifest_digest_is_order_independent(self):
        one = manifest_digest(source_digests=["a", "b"], record_ids=["x", "y"])
        two = manifest_digest(source_digests=["b", "a"], record_ids=["y", "x"])
        self.assertEqual(one, two)


if __name__ == "__main__":
    unittest.main()
