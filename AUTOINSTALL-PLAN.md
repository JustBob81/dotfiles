# Ubuntu Autoinstall implementation and validation plan

Status: proposed; no Autoinstall configuration or new VM or laptop tests have been completed by this planning commit.

## Objective

Extend the declarative workstation recovery workflow to the Ubuntu 26.04 Desktop installation itself. Keep Dotbot responsible for user links, Ansible for ongoing system state, and existing bootstrap tooling for runtimes. Do not duplicate package or application policy in the installer. Keep personal data and credentials outside Git and the VM seed.

## Existing evidence and outstanding work

At the branch base (main, 8019050), the documented clean Server and Desktop baseline, main --install-apps replay, Emacs/Codex and LastPass checks, and applicable physical XPS live-USB checks have passed. These are scoped results, not proof of complete Full Recreation or restored personal data.

Read [the current README](README.md), [Resolute profile](docs/ubuntu-26.04-profile.md), [installation runbook](docs/ubuntu-resolute-laptop-install-runbook.md), [recovery plan](docs/recovery-plan.md), [credentials guide](docs/credential-recovery.md), [software inventory](docs/software-inventory.md), and [IDrive guide](docs/idrive-backups.md) for the evidence and boundaries.

## Required ordering

### 1. Establish the current provisioning baseline before changing the installer

- [ ] On a fresh disposable Desktop VM, use the existing interactive installer and current seed/bootstrap procedure.
- [ ] Run the syntax check, then check mode for `--profile full-recreation`; inspect the proposal.
- [ ] Apply Full Recreation and repeat it with the same source revision and flags. Confirm zero unexpected changes both in Ansible and in the post-playbook Python, Node, Ruby, R and developer-tool reconcilers; check exit codes and auditable drift. Confirm restart/login, shell, Emacs/Codex, desktop functionality and selected tool versions.
- [ ] Record skipped optional MongoDB, Google Cloud and Albert groups explicitly; test separately if selected. Do not claim those groups passed as part of Full Recreation.
- [ ] Resolve failures in focused provisioning fixes before attributing failures to Autoinstall.

This is the control run: it separates pre-existing provisioning defects from installation automation defects. Reuse a demonstrably equivalent recorded clean run if the baseline has been completed independently. Do not erase the physical laptop to run this test.

### 2. In parallel: address independent maintenance and recovery gates

- [ ] Fix release monitor API authentication/rate limits on the separate `fix/ci-release-monitor` branch; retain honest failed/unknown lookup reporting.
- [ ] Reconcile historical versus current status on `docs/recovery-status-cleanup`. Integrate the authoritative status once the documentation branch merges without duplicating the recovery checklist here.
- [ ] On the existing laptop, verify recent successful IDrive backups, selection and exclusions, representative current and older-version restores, and an independent copy of irreplaceable data. Restore and validate WaterRA source/data and rebuild its Python environment from the lockfile.
- [ ] Rehearse independent LastPass/MFA, IDrive login/encryption, GitHub SSH, and required GPG/authinfo recovery using disposable profiles where appropriate. Do not place recovery material in logs, Git, ISO or seed.
- [ ] Plan IDrive desktop client migration and adaptation of the old-client freshness checker. Verify the new client and monitoring against actual client logs after migration; keep the prior device/backup available until the new backup and restore tests pass.
- [ ] Identify remaining peripheral and Wayland acceptance tests; record which need physical hardware.

The recovery work is not blocked by Autoinstall. The CI monitor and documentation branches can proceed independently. Integrate relevant approved main changes before final replay.

### 3. Add installer policy and offline validation

- [ ] Introduce an autoinstall/ directory with a physical Desktop template, a separate disposable VM template, local seed generation and validation scripts, tests and instructions.
- [ ] Start with official Ubuntu 26.04.1 Desktop media and verify its signed checksums using existing runner conventions. Confirm source IDs and interactive capabilities against the exact ISO and installer version.
- [ ] Physical profile: reviewed locale, keyboard, timezone, software selection, driver/update choices and safe account defaults; retain manual network credentials, target disk confirmation, passphrase-based encryption and user password. Do not bypass installation confirmation, enable TPM-backed encryption or silently fall back to unencrypted storage.
- [ ] VM profile: unattended installation only against an explicitly new disposable virtual disk, with ephemeral test identity and generated credentials outside the repository. Never generate a physical installer from VM erase settings.
- [ ] Validate the correct delivery format (installation-media YAML or NoCloud cloud-config) with the matching Subiquity validation tooling, plus repository-specific safety and secret-exclusion tests. Add inexpensive offline checks to CI.
- [ ] No custom ISO, network boot infrastructure, Packer or new configuration manager is required for this milestone.

### 4. Prove unattended Desktop installation and end-to-end convergence

- [ ] Extend the existing ansible/vm-desktop-resolute runner or add an explicitly opt-in sibling; preserve the existing interactive runner and its fresh-disk/evidence protections.
- [ ] Start with a new disk and official verified Desktop ISO, provide the VM-only seed, install without human input, boot from the installed disk without reinstalling, and capture sanitized installer/first-boot logs.
- [ ] Verify release, identity, intended desktop selection, boot and networking before applying the existing repository snapshot.
- [ ] Replay the exact Full Recreation acceptance sequence from step 1 on the autoinstalled VM, including second apply and bootstrap audits, restart and smoke tests. Use a matching baseline revision when comparing results; otherwise rerun the baseline.
- [ ] Exercise failure/recovery paths and confirm the runner refuses reuse of existing disks and unsafe physical targets. Scripts must not assume unrestricted sudo, KVM or network access in public CI.
- [ ] Record ISO/version, exact commits or snapshot hashes, commands, evidence location, failures, skipped gates and results. Keep disks, secrets and raw machine-specific logs outside Git.
- [ ] Consider scheduled KVM integration testing only after the local runner is reliable. Keep public CI offline unless an appropriate isolated runner is available.

### 5. Validate semi-automated physical installation without disk erasure

- [ ] Rehearse the physical template on a disposable Desktop VM first. Verify interactive disk and credential prompts, passphrase encryption, login and reboot; demonstrate no unattended physical-disk erasure or unencrypted fallback.
- [ ] On the actual XPS, only inspect/rehearse the installer and review the proposed disk layout without confirming any destructive operation. Recheck the applicable live-USB hardware evidence when the ISO or hardware changes.
- [ ] Document recovery-media preparation and the distinction between physical and VM seeds. Preserve the existing manual installation path.

### 6. Physical migration: separate explicit decision

- [ ] Only after the Full Recreation baseline, backup/data/credential gates, applicable hardware checks and installation runbook gates pass, choose whether to use the validated physical Autoinstall template or the existing manual installer. Autoinstall is not a mandatory prerequisite for migration if the manual route is ready.
- [ ] Obtain explicit user approval for any destructive physical installation; verify the target internal disk and encryption choice at the installer summary. No automation should erase the existing laptop merely because a VM test passed.
- [ ] Complete first boot, provision the reviewed profile, manually authenticate, restore data, test actual peripherals/Wayland behavior and verify IDrive backup and current/versioned restore on the new client. Retain independently recoverable backups and the old IDrive device until verified.

## Acceptance and scope

The Autoinstall feature can be reviewed and merged independently of the physical migration once its offline checks, clean unattended Desktop replay, Full Recreation convergence, and physical-profile VM safety rehearsal are documented. Do not claim production recovery or unattended backup validation from those tests. Actual physical migration is intentionally a later human-approved milestone.

## Reference documentation

- [Ubuntu Desktop 26.04 installation](https://ubuntu.com/desktop/docs/en/26.04/tutorial/install-ubuntu-desktop/)
- [Subiquity Autoinstall reference](https://canonical-subiquity.readthedocs-hosted.com/en/latest/reference/autoinstall-reference.html)
- [Providing Autoinstall configuration](https://canonical-subiquity.readthedocs-hosted.com/en/latest/tutorial/providing-autoinstall.html)
- [Autoinstall validation](https://canonical-subiquity.readthedocs-hosted.com/en/latest/howto/autoinstall-validation.html)
- [Autoinstall quick start](https://canonical-subiquity.readthedocs-hosted.com/en/latest/howto/autoinstall-quickstart.html)
