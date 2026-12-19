# Repaired Ubuntu APT baseline

> Historical record preserved from the pre-consolidation documentation. Statements
> about pending work describe that period; use [installation](../installation.md)
> and [validation](../validation.md) for current gates and evidence.


This records the existing laptop after the package-repair checkpoint. It is an
observed baseline and a starting point for declarative configuration, not a
complete fresh-machine installation specification.

## Repository policy

| Source | Current state | Rebuild policy |
| --- | --- | --- |
| Ubuntu Focal, updates, security, backports | Enabled | Match the installed Ubuntu release |
| Ubuntu Pro ESM Apps and Infrastructure | Enabled | Enroll using recoverable account credentials; never commit tokens |
| Canonical partner | Disabled after connection failures | Leave disabled unless an application requires it and availability is verified |
| Albert, R, RVM, LLVM Bionic sources | Renamed to `.list.disabled` | Leave disabled pending application and supported-release review |
| Chrome, Brave, Yarn, Google Cloud | Enabled | Review necessity, signing keys, and supported release before recreating |
| MongoDB 5.0 | Enabled | Review database usage and migration separately; do not silently change database major version |
| Toolchain test PPA | Enabled, Focal | Explicit opt-in only; current GDB came from this PPA |

The filename `ubuntu-toolchain-r-ubuntu-test-bionic.list` and its trailing
`disabled on upgrade` comment are misleading: the active entry uses Focal and is
not commented out. Do not infer repository state from filenames or comments.

The root sources file retains the partner entry as a comment. A pre-change copy
was saved as `/etc/apt/sources.list.before-partner-disable`. The four disabled
third-party files preserve their previous definitions for reference.

## Package repair

The four installed Bionic packages `python3.8`, `python3.8-minimal`,
`libpython3.8-minimal`, and `libpython3.8-stdlib` were replaced together with
Focal ESM version `3.8.10-0ubuntu1~20.04.18+esm7`; matching `libpython3.8` was added.
This exact version documents the repair, not a permanent version pin. Future
maintenance should use compatible, supported candidates from the intended release.

The system Python remains `/usr/bin/python3`. Keep it under Ubuntu package
management and use the declared project/runtime tools for other Python versions.

Subsequent upgrades resolved libpeas, GDB, and Samba packages. Samba's dependency
transition replaced `libldb1` with `libldb2` and added Python 3 dependencies.
The final reported state has no pending upgrades in currently enabled sources,
no dependency errors, and no incomplete packages. Disabled sources are excluded
from that claim. Automatic removal has not been performed.

## Declarative state policy

`config/apt-repositories.json` now controls enabled/disabled state for the eight
sources managed by `add_repositories.sh`. Unknown names, missing names, invalid
states, and a different target release are rejected before downloads or writes.
The disabled sources are not downloaded, refreshed, or re-enabled. If an active
managed `.list` file exists, applying the policy renames it to `.list.disabled`;
a pre-existing backup or alternate `.sources` definition stops application before
publication rather than losing configuration.

The `external_sources` section records policy for Ubuntu/ESM, Canonical partner,
Chrome, and the toolchain PPA. It is documentation for the future Ansible roles;
the helper does not enforce those entries. Source URLs and key URLs still live
in the helper, so this is a transitional state policy rather than the final
single-source configuration.

## Requirements for the next configuration change

- Move source URLs, signing-key identity, and external-source handling into the
  declarative Ansible roles, using the explicit repository states as the baseline.
- Keep account secrets and machine-specific credentials outside Git.
- Install reviewed application groups, not the entire historical package list.
- Keep system configuration separate from user dotfile linking and data restores.
- Test convergence on a supported Ubuntu LTS and verify hardware on this laptop.
- Review unattended update behavior on battery/AC power and verify later successful
  IDrive backups rather than assuming the manual backup fixed scheduling.
