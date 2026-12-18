# Release candidate monitor repair

Status: planned; no implementation or new validation results yet.

## Problem

The [December 15 scheduled workflow](https://github.com/JustBob81/dotfiles/actions/runs/49530508026) reported 16 candidates and 10 failed GitHub release lookups (HTTP 403 rate limiting). Configuration CI on main passed separately; do not confuse release-monitor failure with a provisioning regression.

## Scope and acceptance

- [ ] Review the GitHub release lookup path in `tooling/release_candidates.py`, its fixtures and the scheduled workflow.
- [ ] Pass the workflow's read-only GitHub token explicitly to the checker; optionally support authenticated local requests without requiring a token for public lookups. Send credentials only to the intended GitHub API origin, avoid leaking tokens in logs or redirects, and preserve public-only behavior.
- [ ] Use bounded retries/backoff for transient rate limits and retryable network failures; respect server retry guidance within a bounded runtime. Do not retry permanent errors indefinitely.
- [ ] Preserve the distinction between candidates, current versions, skipped private sources and unknown lookup status. Failed lookups must still yield a failing check instead of implying everything is current.
- [ ] Add mocked offline tests for authentication, token absence, rate limits, definitive errors, bounded retry/exhaustion and redaction. Run repository configuration tests, workflow checks and a public-only manual workflow run; report exact evidence and any untested cases.
- [ ] Keep version pin updates, Autoinstall and recovery-documentation cleanup out of this PR. No secrets or manifest updates are needed for the monitor repair.

See [update management](update-management.md) for the existing maintenance policy. Fold enduring behavior into that guide and remove this temporary plan when the work is complete.
