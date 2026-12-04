set shell := ["bash", "-euo", "pipefail", "-c"]

# Report manager updates and review candidates without installing anything.
update-check:
    ./update-check

# Apply available manager updates and restore versions declared in config/.
upgrade:
    ./upgrade

# Preview the lean Resolute base profile.
resolute-minimal-check:
    ./ansible/run-resolute --check --profile minimal

# Apply the lean Resolute base profile.
resolute-minimal:
    ./ansible/run-resolute --apply --profile minimal

# Preview the complete declared laptop recreation.
resolute-full-check:
    ./ansible/run-resolute --check --profile full-recreation

# Apply the complete declared laptop recreation.
resolute-full:
    ./ansible/run-resolute --apply --profile full-recreation

# Check the Resolute playbook syntax.
resolute-syntax:
    ./ansible/run-resolute --syntax-check
