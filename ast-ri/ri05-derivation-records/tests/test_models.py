import unittest

from ast_ri_derivations import (
    DerivationRecord,
    DerivationStatus,
    DerivationStep,
    DerivationValidationError,
    EpistemicKind,
    PremiseRecord,
    ReviewStatus,
    StepStatus,
    manifest_digest,
    validate_derivation,
)


KNOWN = dict(known_source_ids={"src_1"}, known_claim_ids={"clm_1"}, known_equation_ids={"eq_1"})
DIGEST = manifest_digest(source_digests=["a" * 64], record_ids=["premise_1", "step_1"])


def premise(review=ReviewStatus.REVIEWED):
    return PremiseRecord(
        premise_id="premise_1",
        statement="A cited baseline equation.",
        kind=EpistemicKind.ESTABLISHED_RESULT,
        source_id="src_1",
        locator="Section 1, equation 1",
        linked_equation_id="eq_1",
        review_status=review,
    )


def step(status=StepStatus.PASSED, step_id="step_1", inputs=("premise_1",)):
    return DerivationStep(
        step_id=step_id,
        statement="Apply an algebraic transformation.",
        operation="algebraic_rewrite",
        input_refs=inputs,
        output="x + 0 = x",
        justification="The additive identity is applied.",
        status=status,
        verification_method="independent symbolic check" if status in {StepStatus.PASSED, StepStatus.FAILED} else "",
    )


def record(status=DerivationStatus.IN_PROGRESS, premises=None, steps=None, conclusion="step_1", limitations=("No physical interpretation tested.",)):
    return DerivationRecord(
        derivation_id="drv_1",
        target_statement="A bounded algebraic result.",
        premises=tuple(premises if premises is not None else [premise()]),
        steps=tuple(steps if steps is not None else [step()]),
        conclusion_step_id=conclusion,
        status=status,
        limitations=tuple(limitations),
        input_manifest_sha256=DIGEST,
    )


class DerivationRecordTests(unittest.TestCase):
    def test_valid_in_progress_record(self):
        validate_derivation(record(), **KNOWN)

    def test_complete_requires_reviewed_premises_and_passed_steps(self):
        validate_derivation(record(DerivationStatus.COMPLETE), **KNOWN)
        with self.assertRaises(DerivationValidationError):
            validate_derivation(
                record(DerivationStatus.COMPLETE, premises=[premise(ReviewStatus.UNREVIEWED)]),
                **KNOWN,
            )
        with self.assertRaises(DerivationValidationError):
            validate_derivation(
                record(DerivationStatus.COMPLETE, steps=[step(StepStatus.INCONCLUSIVE)]),
                **KNOWN,
            )

    def test_complete_requires_limitations(self):
        with self.assertRaises(DerivationValidationError):
            validate_derivation(record(DerivationStatus.COMPLETE, limitations=()), **KNOWN)

    def test_rejected_requires_failed_step(self):
        with self.assertRaises(DerivationValidationError):
            validate_derivation(record(DerivationStatus.REJECTED), **KNOWN)
        failed = step(StepStatus.FAILED)
        validate_derivation(record(DerivationStatus.REJECTED, steps=[failed]), **KNOWN)

    def test_unknown_source_claim_and_equation_are_rejected(self):
        bad = PremiseRecord(
            premise_id="premise_1",
            statement="Unknown references.",
            kind=EpistemicKind.ESTABLISHED_RESULT,
            source_id="missing_source",
            locator="p. 1",
            linked_claim_id="missing_claim",
        )
        with self.assertRaises(DerivationValidationError):
            validate_derivation(record(premises=[bad]), **KNOWN)

    def test_unknown_equation_reference_is_rejected(self):
        bad = PremiseRecord(
            premise_id="premise_1",
            statement="Unknown equation.",
            kind=EpistemicKind.DEFINITION,
            linked_equation_id="missing_equation",
        )
        with self.assertRaises(DerivationValidationError):
            validate_derivation(record(premises=[bad]), **KNOWN)

    def test_future_step_reference_is_rejected(self):
        first = step(step_id="step_1", inputs=("step_2",))
        second = step(step_id="step_2")
        with self.assertRaises(DerivationValidationError):
            validate_derivation(record(steps=[first, second]), **KNOWN)

    def test_unknown_input_and_assumption_are_rejected(self):
        bad = DerivationStep(
            step_id="step_1",
            statement="Bad references.",
            operation="rewrite",
            input_refs=("missing",),
            output="x",
            justification="test",
            assumptions=("missing_assumption",),
        )
        with self.assertRaises(DerivationValidationError):
            validate_derivation(record(steps=[bad]), **KNOWN)

    def test_step_assumptions_must_reference_assumption_premises(self):
        bad = DerivationStep(
            step_id="step_1", statement="Use a premise as an assumption.",
            operation="rewrite", input_refs=("premise_1",), output="x",
            justification="test", assumptions=("premise_1",),
        )
        with self.assertRaises(DerivationValidationError):
            validate_derivation(record(steps=[bad]), **KNOWN)

    def test_identifiers_must_be_unique_across_record(self):
        duplicate = step(step_id="premise_1")
        with self.assertRaises(DerivationValidationError):
            validate_derivation(record(steps=[duplicate]), **KNOWN)

    def test_conclusion_step_must_exist(self):
        with self.assertRaises(DerivationValidationError):
            validate_derivation(record(conclusion="missing_step"), **KNOWN)

    def test_sourced_premise_requires_locator(self):
        with self.assertRaises(ValueError):
            PremiseRecord(
                premise_id="p",
                statement="A source-backed premise.",
                kind=EpistemicKind.ESTABLISHED_RESULT,
                source_id="src_1",
            )

    def test_passed_step_requires_verification_method(self):
        with self.assertRaises(ValueError):
            DerivationStep(
                step_id="s",
                statement="A step.",
                operation="rewrite",
                input_refs=("p",),
                output="x",
                justification="reason",
                status=StepStatus.PASSED,
            )

    def test_deterministic_serialization(self):
        candidate = record()
        self.assertEqual(candidate.canonical_json(), candidate.canonical_json())
        self.assertIn('"in_progress"', candidate.canonical_json())

    def test_manifest_digest_is_order_independent(self):
        one = manifest_digest(source_digests=["a", "b"], record_ids=["x", "y"])
        two = manifest_digest(source_digests=["b", "a"], record_ids=["y", "x"])
        self.assertEqual(one, two)


if __name__ == "__main__":
    unittest.main()
