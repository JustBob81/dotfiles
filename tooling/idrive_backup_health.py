#!/usr/bin/env python3
"""Check IDrive desktop's latest default online job without reading credentials."""
import argparse
import json
import math
import os
from pathlib import Path
import pwd
import sys
import time

PROFILES = Path("/opt/IDriveForLinux/idriveIt/user_profile")


def online_sets(home, legacy_root=None):
    """Use the migrated desktop layout exclusively once present."""
    current = home / ".config/idrive"
    if current.exists() or current.is_symlink():
        # The 1.16 installer moves per-user state out of /opt. Do not let
        # an old summary mask missing or ambiguous evidence after migration.
        return list(current.glob("**/Backup/DefaultBackupSet"))
    if legacy_root is None:
        legacy_root = PROFILES / pwd.getpwuid(os.getuid()).pw_name
    return list(legacy_root.glob("*/Backup/DefaultBackupSet"))


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def freshness(folder, policy, now):
    job = read(folder / "jobSummary.json")
    require(isinstance(job, dict) and isinstance(job.get("status"), str), "unknown job format")
    if job["status"] != "Success":
        return ["latest online job did not report Success"], ""
    failed = job.get("failed_count")
    end = job.get("end_time")
    require(type(failed) is int and failed >= 0 and type(end) is int and 0 < end <= now,
            "invalid job summary")
    issues = []
    if failed:
        issues.append(f"{failed} failed files")
    if now - end > policy["maximum_backup_age_hours"] * 3600:
        issues.append("online backup overdue")
    return issues, f"online job reported Success {(now-end)/3600:.1f} hours ago, {failed} failed files"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-age-hours", type=float,
                        default=os.environ.get("IDRIVE_BACKUP_MAX_AGE_HOURS", "72"))
    parser.add_argument("--notify", action="store_true")
    args = parser.parse_args()
    if not math.isfinite(args.max_age_hours) or args.max_age_hours <= 0:
        parser.error("expected a positive, finite maximum age")
    try:
        jobs = online_sets(Path.home())
        require(len(jobs) == 1, "expected one desktop profile")
        issues, detail = freshness(jobs[0], {"maximum_backup_age_hours": args.max_age_hours},
                                   time.time())
    except (OSError, ValueError, KeyError):
        return report("Cannot verify the IDrive desktop online job. Check the profile and logs.",
                      args.notify, 1)
    if issues:
        return report(", ".join(issues), args.notify, 1)
    print(detail)
    return 0


def report(message, notify, status):
    print(message, file=sys.stderr)
    if notify:
        notify_send = "/usr/bin/notify-send"
        if os.path.isfile(notify_send) and os.access(notify_send, os.X_OK):
            os.spawnv(os.P_WAIT, notify_send,
                      [notify_send, "IDrive backup needs attention", message])
    return status


if __name__ == "__main__":
    sys.exit(main())
