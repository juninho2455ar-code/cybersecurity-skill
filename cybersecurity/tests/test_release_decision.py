"""Offline fixture tests: no network, deployment, real identity or secrets."""
import unittest
from dataclasses import replace
from examples.release_decision import (
    Actor, Decision, ExceptionRecord, Finding, MAX_EVIDENCE_AGE, Release,
    ReleaseLab, Review, Rollback, TestEvidence, artifact_digest,
)


class ReleaseDecisionTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000
        self.digest = artifact_digest(b'synthetic-release-v1')
        self.lab = ReleaseLab()
        self.lab.actors = {
            'author': Actor('author', frozenset({'author', 'reviewer'})),
            'reviewer': Actor('reviewer', frozenset({'reviewer'})),
            'risk': Actor('risk', frozenset({'risk-owner'})),
        }
        self.lab.tests = {name: TestEvidence(name, self.digest, name, 'passed', True,
                                            950, 'test-report:' + name)
                          for name in ('authorization', 'security-regression', 'rollback')}
        self.lab.rollbacks['rb'] = Rollback('rb', self.digest,
            artifact_digest(b'previous-synthetic-version'), True, 'passed', 950, 'rollback-report')
        self.release = Release('release-1', self.digest, 'author', 1, 'commit-1', 900,
                               tuple(self.lab.tests), 'rb')
        self.approve()

    def approve(self, **changes):
        self.lab.reviews['review-1'] = Review('review-1', self.lab.review_binding(self.release),
                                             'reviewer', 1, 980, **changes)

    def result(self):
        return self.lab.evaluate(self.release, self.now)

    def denied(self, reason=None):
        result = self.result()
        self.assertFalse(result.eligible, result)
        if reason:
            self.assertTrue(any(reason in item for item in result.reasons), result)

    def add_finding(self, severity='medium', status='open'):
        self.lab.findings['f1'] = Finding('f1', self.digest, severity, status, 'finding-report')
        self.release = replace(self.release, findings=('f1',))

    def add_exception(self):
        self.lab.exceptions['e1'] = ExceptionRecord('e1', 'f1', self.digest,
            'risk', 1, 960, 1200, 'Synthetic limited acceptance', 'compensating-check')
        self.release = replace(self.release, exceptions=('e1',))
        self.approve()

    def test_valid_observed_fixture_is_eligible_not_deployed(self):
        result = self.result()
        self.assertTrue(result.eligible)
        self.assertIn('not a deployment', result.meaning)
        self.assertEqual(result.reasons, ())

    def test_evaluation_has_no_side_effects(self):
        before = repr(self.lab)
        self.result()
        self.assertEqual(before, repr(self.lab))

    def test_artifact_change_invalidates_review_and_tests(self):
        self.release = replace(self.release, digest=artifact_digest(b'changed'))
        self.denied('independent-current-review')

    def test_manifest_revision_change_invalidates_review(self):
        self.release = replace(self.release, revision='commit-2')
        self.denied('independent-current-review')

    def test_self_review_rejected_even_with_role(self):
        self.lab.reviews['review-1'] = replace(self.lab.reviews['review-1'], reviewer='author')
        self.denied('independent-current-review')

    def test_revocation_invalidates_old_positive_result(self):
        self.assertTrue(self.result().eligible)
        self.lab.reviews['review-1'] = replace(self.lab.reviews['review-1'], revoked=True)
        self.denied('independent-current-review')

    def test_reviewer_disabled(self):
        self.lab.actors['reviewer'] = replace(self.lab.actors['reviewer'], active=False)
        self.denied('independent-current-review')

    def test_reviewer_role_removed(self):
        self.lab.actors['reviewer'] = replace(self.lab.actors['reviewer'], roles=frozenset())
        self.denied('independent-current-review')

    def test_reviewer_epoch_changed(self):
        self.lab.actors['reviewer'] = replace(self.lab.actors['reviewer'], epoch=2)
        self.denied('independent-current-review')

    def test_author_epoch_changed(self):
        self.lab.actors['author'] = replace(self.lab.actors['author'], epoch=2)
        self.denied('author-not-current')

    def test_review_expiry_and_future(self):
        for at in (self.now - 3601, self.now + 1):
            with self.subTest(at=at):
                self.lab.reviews['review-1'] = replace(self.lab.reviews['review-1'], at=at)
                self.denied('independent-current-review')

    def test_all_required_checks_mandatory(self):
        for check in tuple(self.lab.tests):
            with self.subTest(check=check):
                original = self.release
                self.release = replace(original, tests=tuple(t for t in original.tests if t != check))
                self.approve()
                self.denied('test-missing:' + check)
                self.release = original

    def test_declared_extra_check_required(self):
        self.release = replace(self.release, extra_checks=('migration',))
        self.approve()
        self.denied('test-missing:migration')

    def test_test_negative_cases(self):
        original = self.lab.tests['authorization']
        variants = ({'outcome': 'failed'}, {'outcome': 'skipped'}, {'observed': False},
                    {'observed': 1}, {'digest': artifact_digest(b'other')},
                    {'reference': ''}, {'at': 1001}, {'at': 899}, {'id': 'different'},
                    {'at': True})
        for fields in variants:
            with self.subTest(fields=fields):
                self.lab.tests['authorization'] = replace(original, **fields)
                self.approve()
                self.denied('test-invalid:authorization')
        self.lab.tests['authorization'] = original

    def test_evidence_replacement_under_same_ref_invalidates_review(self):
        self.lab.tests['authorization'] = replace(self.lab.tests['authorization'], reference='other-report')
        self.denied('independent-current-review')

    def test_test_cannot_be_observed_after_review(self):
        self.lab.tests['authorization'] = replace(self.lab.tests['authorization'], at=990)
        self.approve()
        self.denied('independent-current-review')

    def test_missing_test_registry_record(self):
        del self.lab.tests['authorization']
        self.denied('test-invalid')

    def test_rollback_required_and_observed(self):
        original = self.lab.rollbacks['rb']
        for fields in ({'observed': False}, {'outcome': 'failed'}, {'reference': ''},
                       {'target_digest': self.digest}, {'release_digest': 'bad'},
                       {'at': 1001}, {'at': 899}):
            with self.subTest(fields=fields):
                self.lab.rollbacks['rb'] = replace(original, **fields)
                self.approve()
                self.denied('rollback-not-verified')

    def test_missing_rollback(self):
        del self.lab.rollbacks['rb']
        self.denied('rollback-not-verified')

    def test_known_finding_cannot_be_omitted(self):
        self.lab.findings['hidden'] = Finding('hidden', self.digest, 'critical', 'open', 'evidence')
        self.denied('findings-inventory-mismatch')

    def test_missing_finding_record(self):
        self.release = replace(self.release, findings=('not-found',))
        self.approve()
        self.denied('finding-invalid')

    def test_open_low_and_medium_need_exception(self):
        for severity in ('low', 'medium'):
            with self.subTest(severity=severity):
                self.add_finding(severity)
                self.approve()
                self.denied('finding-blocks-release')

    def test_high_critical_cannot_be_excepted(self):
        for severity in ('high', 'critical'):
            with self.subTest(severity=severity):
                self.add_finding(severity)
                self.add_exception()
                self.denied('finding-blocks-release')

    def test_verified_fixed_finding_allowed(self):
        self.add_finding('critical', 'verified-fixed')
        self.approve()
        self.assertTrue(self.result().eligible)

    def test_claimed_correction_not_verification(self):
        self.add_finding('medium', 'corrected')
        self.approve()
        self.denied('finding-invalid')

    def test_valid_limited_exception_allowed(self):
        self.add_finding()
        self.add_exception()
        self.assertTrue(self.result().eligible)

    def test_expiry_boundary_revokes_exception_without_edit(self):
        self.add_finding()
        self.add_exception()
        self.now = 1199
        self.assertTrue(self.result().eligible)
        self.now = 1200
        self.denied('exception-invalid')

    def test_exception_negative_cases(self):
        self.add_finding()
        self.add_exception()
        original = self.lab.exceptions['e1']
        for fields in ({'revoked': True}, {'owner': 'author'}, {'owner_epoch': 2},
                       {'granted_at': 1001}, {'expires_at': 1000}, {'rationale': ''},
                       {'compensating_control_ref': ''}, {'digest': 'bad'},
                       {'finding_id': 'absent'}):
            with self.subTest(fields=fields):
                self.lab.exceptions['e1'] = replace(original, **fields)
                self.approve()
                self.denied('exception-invalid')

    def test_exception_owner_revocation(self):
        self.add_finding()
        self.add_exception()
        self.lab.actors['risk'] = replace(self.lab.actors['risk'], active=False)
        self.denied('exception-invalid')

    def test_metadata_missing_malformed_rejected(self):
        original = self.release
        for fields in ({'digest': ''}, {'author': ''}, {'revision': ''}, {'rollback': ''},
                       {'tests': []}, {'tests': ('authorization', 'authorization')},
                       {'created_at': True}, {'created_at': 1001}, {'id': None}):
            with self.subTest(fields=fields):
                self.release = replace(original, **fields)
                self.denied('missing-or-invalid')

    def test_bad_top_level_clock_or_record(self):
        self.assertFalse(self.lab.evaluate(None, self.now).eligible)
        for now in (True, -1, '1000'):
            with self.assertRaises(ValueError):
                self.lab.evaluate(self.release, now)

    def test_expired_evidence_despite_fresh_review(self):
        self.now = 950 + MAX_EVIDENCE_AGE + 1
        self.lab.reviews['review-1'] = replace(self.lab.reviews['review-1'], at=self.now)
        self.denied('test-invalid')

    def test_bad_types_fail_closed(self):
        self.lab.tests['authorization'] = replace(self.lab.tests['authorization'], at={'invalid': True})
        self.denied('test-invalid')

    def test_invalid_review_identity_fails_closed(self):
        self.lab.reviews['review-1'] = replace(self.lab.reviews['review-1'], reviewer=[])
        self.denied('independent-current-review')

    def test_invalid_finding_metadata_fails_closed(self):
        self.add_finding()
        self.lab.findings['f1'] = replace(self.lab.findings['f1'], severity=[])
        self.approve()
        self.denied('finding-invalid')

    def test_unknown_corrupt_inventory_is_not_silently_ignored(self):
        self.lab.findings['corrupt'] = None
        self.denied('findings-registry-invalid')

    def test_each_evidence_failure_is_a_monotone_blocker(self):
        # Property sweep: with the rest of a valid snapshot unchanged, failure
        # of any required test blocks release even with a fresh valid review.
        for name in self.lab.tests:
            for outcome in ('failed', 'skipped', 'pending', 'unknown', ''):
                with self.subTest(name=name, outcome=outcome):
                    old = self.lab.tests[name]
                    self.lab.tests[name] = replace(old, outcome=outcome)
                    self.approve()
                    self.denied('test-invalid:' + name)
                    self.lab.tests[name] = old

    def test_digest_is_bytes_identity_not_authentication(self):
        self.assertEqual(artifact_digest(b'x'), artifact_digest(b'x'))
        self.assertNotEqual(artifact_digest(b'x'), artifact_digest(b'y'))
        with self.assertRaises(ValueError):
            artifact_digest('x')


    def test_newer_failed_evidence_cannot_be_omitted(self):
        self.lab.tests['new-fail']=TestEvidence('new-fail',self.digest,'authorization','failed',True,990,'new-report')
        self.denied('test-canonical-inventory-mismatch')

    def test_newest_success_requires_updated_review(self):
        self.lab.tests['new-pass']=TestEvidence('new-pass',self.digest,'authorization','passed',True,990,'new-report')
        self.denied('test-canonical-inventory-mismatch')
        self.release=replace(self.release,tests=('new-pass','security-regression','rollback'))
        self.denied('independent-current-review')
        self.lab.reviews['review-1']=Review('review-1',self.lab.review_binding(self.release),'reviewer',1,995)
        self.assertTrue(self.result().eligible)

    def test_same_timestamp_ambiguous_evidence_denied(self):
        self.lab.tests['other']=TestEvidence('other',self.digest,'authorization','failed',True,950,'new-report')
        self.denied('test-canonical-ambiguous')

    def test_newer_failed_rollback_cannot_be_omitted(self):
        old=self.lab.rollbacks["rb"]
        self.lab.rollbacks["new-fail"]=replace(old,id="new-fail",at=990,outcome="failed")
        self.denied("rollback-selection-not-canonical")

    def test_equal_timestamp_rollback_ambiguous(self):
        old=self.lab.rollbacks["rb"]
        self.lab.rollbacks["same-time"]=replace(old,id="same-time")
        self.denied("rollback-canonical-ambiguous")

    def test_new_verified_rollback_requires_new_review(self):
        old=self.lab.rollbacks["rb"]
        self.lab.rollbacks["new-pass"]=replace(old,id="new-pass",at=990)
        self.release=replace(self.release,rollback="new-pass")
        self.denied("independent-current-review")
        self.lab.reviews["review-1"]=Review("review-1",self.lab.review_binding(self.release),"reviewer",1,995)
        self.assertTrue(self.result().eligible)


if __name__ == '__main__':
    unittest.main()
