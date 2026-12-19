# Unified software update workflow

Run these commands from the dotfiles checkout:

```sh
./update-check
./upgrade
```

`update-check` refreshes APT metadata, previews APT package upgrades, lists Snap
updates, previews per-user Flatpak updates, queries registered upstream release
feeds, checks global pnpm packages, and audits the declared tool installations.
It makes no package or manifest changes. A failed or partial source/network
check is reported as incomplete; resolve that rather than treating cached or
missing metadata as evidence that everything is current.

`upgrade` is the explicit apply step. It refreshes APT metadata and runs the
ordinary `apt-get upgrade` transaction, refreshes installed Snaps, applies
per-user Flatpak updates, then runs the Python, Node, Ruby, R, and Emacs-tool
reconcilers against their existing manifests. APT and Snap may request sudo.
APT repository errors prevent the APT upgrade, while independent package
managers still run; the command exits nonzero if any section fails. A tool
reconciler may stop on a conflicting user-managed version and ask for review.

## What “upgrade” means here

The unified command upgrades applications whose managers publish update
channels, and restores user-managed runtimes to the versions already reviewed
and pinned in `config/`. It deliberately does not rewrite those pins to whatever
is newest. For a pinned tool candidate, review the release, compatibility, and
source/checksum first; update the manifest and documentation, validate it, then
run `./upgrade` to converge to the new declaration.

## Updating the declarative policy

The source registry in `config/update-sources.json` connects each automatically
checked release to the manifest field that owns its pin. `tooling/release_candidates.py`
supports PyPI, npm's `latest` dist-tag, GitHub's latest non-prerelease release,
the Node.js LTS index, and CRAN metadata. It reports versions only; it does not
write manifests, download release assets, change checksums, or open pull
requests. Entries under `manual_review` need a person to inspect their vendor
release information. The Codex ACP version is read from the separate private
`~/.emacs.d` manifest during a local check. Scheduled CI uses `--public-only` to
skip that private checkout and does not need its credentials. A lookup failure
is shown as unknown and makes the local check exit nonzero.

The `Pinned release candidate monitor` GitHub Actions workflow runs weekly and
can also be started manually with `workflow_dispatch`. It records the report in
the workflow summary and raises a warning annotation when a candidate is found.
Failed source lookups fail the workflow, so they cannot be mistaken for a clean
“up to date” result. The workflow has read-only repository permission; it does
not create branches, edit manifests, or open PRs.

The monitor supplies its read-only workflow token only to the checker step
as `RELEASE_MONITOR_GITHUB_TOKEN`. The checker sends it as a Bearer header
only to HTTPS requests to `api.github.com` (default port); it never forwards
the header on redirects or sends it to other release providers. Local checks
remain anonymous unless a read-only token is already supplied in that
environment variable. Prefer a minimally scoped token from a secure local
credential store; do not put it in command arguments, files, Git, or logs.

Each lookup makes at most three attempts, with a 12-second socket timeout
per request. Transient network errors, HTTP 408/429 and selected 5xx errors
are retried with exponential backoff. GitHub 403 responses are retried
only when rate-limit evidence is present; ordinary authorization failures
and other permanent HTTP errors are not retried. Retry-After (seconds or
HTTP date) and exhausted GitHub quota reset times take precedence over
backoff. A secondary limit without guidance waits 60 seconds. A requested
wait over 60 seconds stops the lookup instead of retrying prematurely.
The workflow has a 15-minute job timeout. Unresolved lookups remain unknown
and fail the check; error diagnostics omit raw HTTP bodies and headers.

To validate changes without network access, run
`python tooling/test_release_candidates.py` and
`python tooling/release_candidates.py --public-only --validate-only`.
The tests also run through `hatch run test`. To validate actual upstream
access, manually dispatch the monitor on the branch and inspect the job
summary for zero failed lookups. Candidates alone do not fail the workflow.

Use this review sequence when candidates appear:

1. Start from an up-to-date `main` and create a focused branch. Run
   `./update-check` and record the candidate plus the upstream release notes.
2. Update the owning manifest's version and every versioned URL, filename,
   checksum, signature, fingerprint, repository series, or runtime compatibility
   declaration that depends on it. Keep the release source explicit in
   `config/update-sources.json`. Never calculate a new checksum from an
   unverified download and treat that alone as proof of publisher authenticity.
3. Update the relevant setup/recovery documentation. Review the full diff for
   stale versions, URLs, hashes, and statements about support or compatibility.
4. Run the repository CI and the relevant offline validation. For provisioning
   changes, run syntax and check mode, then a first and repeat apply on a fresh
   matching Resolute VM. Keep the VM evidence outside Git. A zero-change repeat
   is the convergence gate; test user-visible behavior where applicable.
5. Open a PR with the candidate source, verification evidence, compatibility
   decision, and any skipped checks. Merge only after review. Pull `main`, then
   use `./upgrade` to apply the accepted policy to the laptop.

Routine APT, Snap, and Flatpak updates do not require manifest PRs because the
repository declares their source and channel, while those managers own the
installed package revisions. Versioned archive, binary, and direct-DEB installs
do require a policy change to move forward. When a provider offers no stable,
machine-readable feed or independently verifiable artifact metadata, keep that
release in manual review rather than guessing a URL or checksum.

The release checker automates candidate discovery, not compatibility approval
or policy mutation. This is deliberate: changing a major runtime, publisher key,
APT series, vendored binary checksum, or app behavior can affect recovery and
needs a reviewed PR. An agent can gather release notes or prepare a proposed
diff, but the same source verification, CI, VM replay, and human approval gates
still apply. Automatic PR creation can be added later for source types with
reliable artifact hashes and manifest update rules; it should not auto-merge or
apply changes to the laptop.

The flow does not run `apt full-upgrade`, `apt autoremove`, an Ubuntu release
upgrade, database migrations, project dependency updates, Git pulls, credential
refreshes, or Emacs package.el/MELPA updates. It does not automatically bump
the standalone version-pinned Zoom, Bruno, Calibre, Audacity, Minikube, Rig,
Codex, ACP, or other tools; those move only after their reviewed manifest pins
change. Update Emacs packages from Emacs after reviewing their changes. Update
each project's dependencies with that project's manager and lockfile.

## Suggested cadence

Run `./update-check` before a maintenance session and after updating the
repository. Review APT repository failures and every candidate before applying.
Run `./upgrade` when the laptop is on a reliable network and has enough battery
or AC power. Restart if Ubuntu reports that one is required. Run the check again
afterward to confirm remaining updates and pin drift.

This is not a background timer. It does not wake a powered-off laptop. On a
laptop that is usually off, a practical policy is to run the check and upgrade
when it is used for maintenance, with security updates enabled through Ubuntu's
own policy. Do not schedule unattended Snap/Flatpak/application upgrades until
their battery, network, and failure-recovery behavior has been separately
decided.
