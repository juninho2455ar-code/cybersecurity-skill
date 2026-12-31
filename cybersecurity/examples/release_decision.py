"""Synthetic, offline release-policy lab. Never deploys or authenticates anyone.

Python 3.11+ / stdlib. All records must come from a trusted internal adapter,
not browser JSON. Hashes bind bytes/metadata; they do NOT prove provenance.
"""
from dataclasses import asdict, dataclass, field
import hashlib
import json
import re

REQUIRED_TESTS = frozenset({'authorization', 'security-regression', 'rollback'})
MAX_EVIDENCE_AGE = 86400
MAX_REVIEW_AGE = 3600
ID = re.compile(r'[a-zA-Z0-9_.:-]{1,120}\Z')
DIGEST = re.compile(r'[a-f0-9]{64}\Z')


def artifact_digest(content: bytes) -> str:
    if type(content) is not bytes:
        raise ValueError('artifact must be bytes')
    return hashlib.sha256(content).hexdigest()


@dataclass(frozen=True)
class Actor:
    id: str
    roles: frozenset[str]
    epoch: int = 1
    active: bool = True


@dataclass(frozen=True)
class TestEvidence:
    id: str
    digest: str
    check: str
    outcome: str
    observed: bool
    at: int
    reference: str


@dataclass(frozen=True)
class Rollback:
    id: str
    release_digest: str
    target_digest: str
    observed: bool
    outcome: str
    at: int
    reference: str


@dataclass(frozen=True)
class Finding:
    id: str
    digest: str
    severity: str
    status: str  # open or verified-fixed; corrected alone is NOT sufficient
    evidence_ref: str


@dataclass(frozen=True)
class ExceptionRecord:
    id: str
    finding_id: str
    digest: str
    owner: str
    owner_epoch: int
    granted_at: int
    expires_at: int
    rationale: str
    compensating_control_ref: str
    revoked: bool = False


@dataclass(frozen=True)
class Release:
    id: str
    digest: str
    author: str
    author_epoch: int
    revision: str
    created_at: int
    tests: tuple[str, ...]
    rollback: str
    findings: tuple[str, ...] = ()
    exceptions: tuple[str, ...] = ()
    extra_checks: tuple[str, ...] = ()



@dataclass(frozen=True)
class Review:
    id: str
    manifest: str
    reviewer: str
    reviewer_epoch: int
    at: int
    revoked: bool = False


@dataclass(frozen=True)
class Decision:
    eligible: bool
    reasons: tuple[str, ...]
    manifest: str | None
    evaluated_at: int
    meaning: str = 'local policy result only; not a deployment authorization token'


def _id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def _digest(value):
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def _time(value):
    return type(value) is int and value >= 0


def _fresh(at, now, max_age):
    return _time(at) and 0 <= now - at <= max_age


def _refs(values):
    return type(values) is tuple and all(_id(x) for x in values) and len(set(values)) == len(values)


@dataclass
class ReleaseLab:
    """Trusted in-memory fixture registry, NOT an authorization API or database.

    Evaluate a fresh snapshot every time. A previous eligible Decision becomes
    stale on any update. Real promotion must atomically bind this revalidation
    to artifact selection, current IAM/revocation, evidence and deployment.
    """
    actors: dict[str, Actor] = field(default_factory=dict)
    tests: dict[str, TestEvidence] = field(default_factory=dict)
    rollbacks: dict[str, Rollback] = field(default_factory=dict)
    findings: dict[str, Finding] = field(default_factory=dict)
    exceptions: dict[str, ExceptionRecord] = field(default_factory=dict)
    reviews: dict[str, Review] = field(default_factory=dict)

    def actor_current(self, actor_id, epoch, role):
        if not _id(actor_id):
            return False
        actor = self.actors.get(actor_id)
        return (isinstance(actor, Actor) and actor.id == actor_id and
                type(epoch) is int and epoch > 0 and type(actor.epoch) is int and
                actor.epoch == epoch and actor.active is True and
                type(actor.roles) is frozenset and role in actor.roles)

    def review_binding(self, release: Release) -> str:
        """Digest of manifest, policy and exact trusted evidence snapshots.

        An integration must record this only after a human/independent reviewer
        actually reviewed these bytes. This method does not issue approval.
        """
        payload = {'release': asdict(release), 'policy': 'cybersecurity-release-v1',
                   'required_checks': sorted(REQUIRED_TESTS)}
        for name, refs, expected in (
            ('tests', release.tests, TestEvidence),
            ('rollbacks', (release.rollback,), Rollback),
            ('findings', release.findings, Finding),
            ('exceptions', release.exceptions, ExceptionRecord),
        ):
            registry = getattr(self, name)
            payload[name] = {r: asdict(registry[r]) if isinstance(registry.get(r), expected)
                             else None for r in refs}
        return artifact_digest(json.dumps(payload, sort_keys=True,
                                          separators=(',', ':')).encode())

    def evaluate(self, release: Release, now: int) -> Decision:
        if not _time(now):
            raise ValueError('now must be an internal nonnegative integer clock')
        errors = []
        if (not isinstance(release, Release) or not _id(release.id) or
                not _digest(release.digest) or not _id(release.author) or
                not _id(release.revision) or not _id(release.rollback) or
                not _time(release.created_at) or release.created_at > now or
                not all(_refs(x) for x in (release.tests, release.findings,
                                           release.exceptions, release.extra_checks))):
            return Decision(False, ('missing-or-invalid-release-metadata',), None, now)
        try:
            manifest = self.review_binding(release)
        except (TypeError, ValueError):
            return Decision(False, ('invalid-evidence-metadata',), None, now)
        if not self.actor_current(release.author, release.author_epoch, 'author'):
            errors.append('author-not-current')
        # Canonical newest evidence for each artifact/check, including failures.
        # A caller cannot select old passing evidence to hide a later result.
        required = REQUIRED_TESTS | set(release.extra_checks)
        newest = {}
        for key, candidate in self.tests.items():
            if not isinstance(candidate, TestEvidence) or candidate.id != key or not _id(key):
                errors.append('tests-registry-invalid')
                continue
            if candidate.digest != release.digest:
                continue
            if not _id(candidate.check):
                errors.append('tests-registry-invalid')
                continue
            if candidate.check not in required:
                continue
            if not _time(candidate.at) or candidate.at > now:
                errors.append('test-time-invalid')
                continue
            current = newest.get(candidate.check)
            if current is None or candidate.at > current[0]:
                newest[candidate.check] = (candidate.at, {key})
            elif candidate.at == current[0]:
                current[1].add(key)
        canonical = set()
        for check, (_at, refs) in newest.items():
            if len(refs) != 1:
                errors.append('test-canonical-ambiguous:' + check)
            else:
                canonical.update(refs)
        if not canonical <= set(release.tests):
            errors.append('test-canonical-inventory-mismatch')
        checks = set()
        for ref in release.tests:
            test = self.tests.get(ref)
            if (not isinstance(test, TestEvidence) or test.id != ref or
                    test.digest != release.digest or not _id(test.check) or
                    test.outcome != 'passed' or test.observed is not True or
                    not _id(test.reference) or
                    not _fresh(test.at, now, MAX_EVIDENCE_AGE) or
                    test.at < release.created_at):
                errors.append('test-invalid:' + ref)
            else:
                checks.add(test.check)
        if canonical != set(release.tests):
            errors.append('test-selection-not-canonical')
        for check in sorted(required - checks):
            errors.append('test-missing:' + check)
        rollback = self.rollbacks.get(release.rollback)
        if (not isinstance(rollback, Rollback) or rollback.id != release.rollback or
                rollback.release_digest != release.digest or
                not _digest(rollback.target_digest) or rollback.target_digest == release.digest or
                rollback.observed is not True or rollback.outcome != 'passed' or
                not _id(rollback.reference) or
                not _fresh(rollback.at, now, MAX_EVIDENCE_AGE) or
                rollback.at < release.created_at):
            errors.append('rollback-not-verified')
        # For the selected recovery target, newest evidence is authoritative;
        # a newer failure or tied result cannot be omitted by choosing an old ID.
        if isinstance(rollback, Rollback) and _digest(rollback.target_digest):
            candidates=[]
            for key, candidate in self.rollbacks.items():
                if not isinstance(candidate, Rollback) or candidate.id != key or not _id(key):
                    errors.append('rollback-registry-invalid')
                    continue
                if candidate.release_digest != release.digest or candidate.target_digest != rollback.target_digest:
                    continue
                if not _time(candidate.at) or candidate.at > now:
                    errors.append('rollback-time-invalid')
                    continue
                candidates.append((candidate.at,key))
            if candidates:
                newest_at=max(at for at,_ in candidates)
                latest={key for at,key in candidates if at==newest_at}
                if len(latest)!=1:
                    errors.append('rollback-canonical-ambiguous')
                elif latest!={release.rollback}:
                    errors.append('rollback-selection-not-canonical')
        # Registry is the canonical findings inventory for these bytes. An author
        # cannot omit known findings from a manifest to make the gate pass.
        if any(not isinstance(f, Finding) or f.id != key
               for key, f in self.findings.items()):
            errors.append('findings-registry-invalid')
        known = {key for key, finding in self.findings.items()
                 if isinstance(finding, Finding) and finding.digest == release.digest}
        if known != set(release.findings):
            errors.append('findings-inventory-mismatch')
        exceptions = {}
        for ref in release.exceptions:
            exc = self.exceptions.get(ref)
            if (not isinstance(exc, ExceptionRecord) or exc.id != ref or
                    exc.digest != release.digest or exc.finding_id not in release.findings or
                    exc.revoked is not False or exc.owner == release.author or
                    not self.actor_current(exc.owner, exc.owner_epoch, 'risk-owner') or
                    not _time(exc.granted_at) or not _time(exc.expires_at) or
                    not release.created_at <= exc.granted_at <= now < exc.expires_at or
                    not isinstance(exc.rationale, str) or not exc.rationale.strip() or
                    not _id(exc.compensating_control_ref)):
                errors.append('exception-invalid:' + ref)
            elif exc.finding_id in exceptions:
                errors.append('exception-duplicate-finding:' + ref)
            else:
                exceptions[exc.finding_id] = exc
        for ref in release.findings:
            finding = self.findings.get(ref)
            if (not isinstance(finding, Finding) or finding.id != ref or
                    finding.digest != release.digest or
                    not isinstance(finding.severity, str) or
                    finding.severity not in {'low', 'medium', 'high', 'critical'} or
                    not isinstance(finding.status, str) or
                    finding.status not in {'open', 'verified-fixed'} or
                    not _id(finding.evidence_ref)):
                errors.append('finding-invalid:' + ref)
            elif finding.status == 'open' and (finding.severity in {'high', 'critical'}
                                               or ref not in exceptions):
                errors.append('finding-blocks-release:' + ref)
        # Reviews are evaluated against current role AND identity epoch. Removing
        # a role or revoking a review invalidates a previously positive decision.
        valid_review = False
        for key, review in self.reviews.items():
            if (isinstance(review, Review) and _id(review.id) and key == review.id and
                    review.manifest == manifest and review.revoked is False and
                    review.reviewer != release.author and
                    self.actor_current(review.reviewer, review.reviewer_epoch, 'reviewer') and
                    _fresh(review.at, now, MAX_REVIEW_AGE) and review.at >= release.created_at):
                # Evidence must exist before review; no silent approval of future
                # results attached under already-reviewed reference IDs.
                times = [self.tests[r].at for r in release.tests
                         if isinstance(self.tests.get(r), TestEvidence)]
                if isinstance(rollback, Rollback):
                    times.append(rollback.at)
                times.extend(self.exceptions[r].granted_at for r in release.exceptions
                             if isinstance(self.exceptions.get(r), ExceptionRecord))
                if all(_time(t) and t <= review.at for t in times):
                    valid_review = True
        if not valid_review:
            errors.append('independent-current-review-missing')
        return Decision(not errors, tuple(errors), manifest, now)
