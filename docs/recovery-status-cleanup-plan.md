# Recovery documentation reconciliation

Status: planned; no new laptop or VM validation is asserted here.

## Objective

Consolidate the current recovery readiness status and distinguish historical evidence from uncompleted tests after the Ubuntu 26.04 profile merge (#6). Keep the manual migration path and the existing architectural boundaries explicit.

## Acceptance checklist

- [ ] Review README.md, recovery-plan.md, ubuntu-26.04-profile.md, ubuntu-resolute-laptop-install-runbook.md, credential-recovery.md, software-inventory.md, idrive-backups.md, ansible/README.md and AGENTS.md for contradictions, stale branch names and outdated pending milestones.
- [ ] Record merged baseline and documented results precisely: clean Server/Desktop baseline, main app bundle and applicable physical live USB checks, Emacs/Codex and LastPass checks. Keep revision, environment, commands, evidence location and limitations; don't promote scoped tests to complete recovery.
- [ ] Distinguish current decisions and readiness from historical milestones. Use a single authoritative migration gate checklist (prefer the existing runbook); link to supporting guides rather than duplicating it.
- [ ] Keep combined Full Recreation first/repeat apply, post-playbook tooling audits, personal data and versioned restore, WaterRA reconstruction, independent credential recovery, IDrive desktop client monitoring, and actual physical migration/remaining hardware checks explicitly outstanding unless new evidence is provided.
- [ ] Clarify ordering: demonstrate provisioning on the existing interactive disposable VM before changing the installer; recovery gates proceed independently. Autoinstall is a separate feature, not a prerequisite for the validated manual path. The destructive migration requires explicit approval and verified backup/credential gates.
- [ ] Check contributor and agent guidance against the current source of truth; keep Focal and Resolute profiles distinct, update documentation links, check whitespace and review changed claims against evidence. Do not invent local logs or expose sensitive data.
- [ ] Keep implementation and CI monitor changes outside this documentation-only PR.

Fold the final status into the existing canonical guides and remove this temporary checklist when the cleanup is complete.
