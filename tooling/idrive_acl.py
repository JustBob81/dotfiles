#!/usr/bin/env python3
"""Capture a user-owned tree's ACLs or replay them in private staging."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def owned(path):
    info = path.lstat()
    require(info.st_uid == os.getuid(), "Foreign owner or unsupported entry")
    return info


def private(path):
    mode = owned(path).st_mode
    require(stat.S_ISDIR(mode) and not mode & 0o077, "Expected private parent (0700)")


def capture(root):
    require(stat.S_ISDIR(owned(root).st_mode), "Expected a real directory")
    require(root.name not in ("", ".", ".."), "Invalid directory")
    require(not root.name.startswith(("-", " ")), "Unsupported root name")
    # Reject entries that could change unrelated files or escape staging.
    pending = [root]
    count = 0
    while pending:
        path = pending.pop()
        info = owned(path)
        require(not info.st_mode & 0o7000, "Special mode bits are unsupported")
        require(not path.name.endswith((" ", "\t", "\r", "\n")), "Ambiguous filename")
        if stat.S_ISDIR(info.st_mode):
            pending.extend(path.iterdir())
        else:
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                    "Links and special files are unsupported")
        count += 1
    result = subprocess.run(["getfacl", "-RPnE", "--", root.name], cwd=root.parent,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    require(not result.stderr, "getfacl reported incomplete coverage")
    require(len(records(result.stdout)) == count, "Incomplete snapshot")
    return result.stdout


def records(data):
    require(data.endswith(b"\n\n"), "Truncated ACL manifest")
    entries = {}
    for block in data[:-2].split(b"\n\n"):
        lines = block.split(b"\n")
        require(len(lines) >= 6 and lines[0].startswith(b"# file: ") and
                lines[1].startswith(b"# owner: ") and lines[2].startswith(b"# group: ")
                and all(not line.startswith(b"#") for line in lines[3:]),
                "Unexpected manifest format")
        key = lines[0]
        name = key[len(b"# file: "):]
        require(not any(part in (b"", b".", b"..") for part in name.split(b"/")),
                "Invalid manifest path")
        require(key not in entries, "Duplicate path")
        entries[key] = lines[1:]
    return entries


def snapshot(root, manifest):
    private(manifest.parent)
    require(root.resolve() not in manifest.resolve().parents, "Keep manifest outside source")
    require(not manifest.is_symlink(), "Refusing a linked manifest")
    if manifest.exists():
        info = owned(manifest)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
                not info.st_mode & 0o077, "Unsafe destination")
        require(manifest.read_bytes().startswith(b"# file: " + os.fsencode(root.name) + b"\n"),
                "Destination is not a previous snapshot of this root")
    data = capture(root)
    with tempfile.NamedTemporaryFile(dir=manifest.parent, delete=False) as temp:
        try:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
            os.replace(temp.name, manifest)
        finally:
            Path(temp.name).unlink(missing_ok=True)
    print("SHA256", hashlib.sha256(data).hexdigest())


def recover(root, manifest, digest, apply):
    private(root.parent)
    require(stat.S_ISREG(owned(manifest).st_mode), "Expected regular manifest")
    data = manifest.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, "Manifest checksum mismatch")
    expected = records(data)
    actual = records(capture(root))
    require(actual.keys() == expected.keys(), "Tree differs from snapshot")
    require(all(actual[k][:2] == expected[k][:2] for k in actual),
            "Owner or group mismatch. Review numeric identities before migration.")
    changed = sum(actual[k] != expected[k] for k in actual)
    print(f"{len(actual)} entries, {changed} ACL or mode differences", flush=True)
    command = ["setfacl", "--restore=-"]
    subprocess.run(["setfacl", "--test", "--restore=-"], cwd=root.parent,
                   input=data, check=True, stdout=subprocess.DEVNULL if apply else None)
    if apply:
        subprocess.run(command, cwd=root.parent, input=data, check=True)
        require(records(capture(root)) == expected, "Post-restore verification failed")
        print("Verified all ACLs and modes")


def probe(parent):
    parent.mkdir(mode=0o700)
    root = parent / "sample"
    root.mkdir(mode=0o700)
    for name, mode in [("private.txt", 0o600), ("readme.txt", 0o644),
                       ("executable.txt", 0o750)]:
        item = root / name
        item.write_text("Harmless IDrive ACL test: " + name + "\n")
        item.chmod(mode)
    subprocess.run(["setfacl", "-m", "m::---", root / "private.txt"], check=True)
    subprocess.run(["setfacl", "-m", "d:u::rwx,d:g::---,d:o::---", root], check=True)
    snapshot(root, parent / "permissions.acl")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="action")
    commands.add_parser("probe").add_argument("directory", type=Path)
    for action in ("snapshot", "recover"):
        sub = commands.add_parser(action)
        sub.add_argument("directory", type=Path)
        sub.add_argument("manifest", type=Path)
        if action == "recover":
            sub.add_argument("--sha256", required=True)
            sub.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    require(os.geteuid() != 0, "Run as the desktop user without sudo")
    os.umask(0o077)
    os.environ.pop("POSIXLY_CORRECT", None)
    root = args.directory.absolute()
    if args.action == "probe":
        probe(root)
    elif args.action == "snapshot":
        snapshot(root, args.manifest.absolute())
    else:
        recover(root, args.manifest.absolute(), args.sha256, args.apply)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
