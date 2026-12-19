"""Shared local checks for the encrypted IDrive credential input."""
import os
from pathlib import Path
import stat
import subprocess
import sys


def private_file(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
            info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_size > 0)


def encrypted_input(path):
    if not private_file(path):
        return False
    kind = subprocess.check_output(["file", "-b", "--", str(path)],
                                   env=dict(os.environ, LC_ALL="C"))
    return b"PGP" in kind and b"encrypted" in kind


if __name__ == "__main__":
    if not encrypted_input(Path.home() / ".authinfo.gpg"):
        sys.exit("Expected a private, nonempty encrypted .authinfo.gpg file")
