#!/usr/bin/env python3
"""Report whether the latest IDrive online backup is recent and successful.

IDrive's Linux client stores backup log entries using names of the form
<epoch>_<status>_<kind> under Backup/DefaultBackupSet/LOGS. This checks those
local outcome markers; it does not verify remote file contents or restoreability.
"""

import argparse
import datetime
import os
from pathlib import Path
import re
import sys


LOG_NAME = re.compile(
    r"^(?P<epoch>\d+)_(?P<status>Success\*?|Failure|Aborted|Running)_(?P<kind>[^/]+)$"
)


def find_log_directories(root):
    if not root.is_dir():
        return []
    matches = []
    for candidate in root.rglob("LOGS"):
        if (candidate.is_dir() and candidate.parent.name == "DefaultBackupSet"
                and candidate.parent.parent.name == "Backup"):
            matches.append(candidate)
    return sorted(matches)


def read_runs(log_dir):
    runs = []
    for entry in log_dir.iterdir():
        match = LOG_NAME.match(entry.name)
        if not match or not entry.is_file():
            continue
        try:
            stamp = int(match.group("epoch"))
        except ValueError:
            continue
        runs.append((stamp, match.group("status"), match.group("kind")))
    return sorted(runs)


def format_time(stamp):
    return datetime.datetime.fromtimestamp(
        stamp, datetime.timezone.utc
    ).astimezone().strftime("%Y-%m-%d %H:%M %Z")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--logs-dir", type=Path,
        help="IDrive online backup LOGS directory (otherwise discover the default profile)",
    )
    parser.add_argument(
        "--max-age-hours", type=float,
        default=os.environ.get("IDRIVE_BACKUP_MAX_AGE_HOURS", "72"),
        help="maximum age of the last successful backup (default: 72; or IDRIVE_BACKUP_MAX_AGE_HOURS)",
    )
    parser.add_argument(
        "--notify", action="store_true",
        help="send a desktop notification when the backup needs attention",
    )
    args = parser.parse_args()
    if args.max_age_hours <= 0:
        parser.error("--max-age-hours must be greater than zero")

    if args.logs_dir:
        log_dirs = [args.logs_dir.expanduser()]
    else:
        profile_root = Path.home() / "idrive" / "idriveIt" / "user_profile"
        log_dirs = find_log_directories(profile_root)

    if len(log_dirs) != 1:
        message = ("IDrive backup health: expected one online backup log directory, "
                   "found {}. Supply --logs-dir explicitly.".format(len(log_dirs)))
        return report(message, args.notify, 1)

    log_dir = log_dirs[0]
    if not log_dir.is_dir():
        return report("IDrive backup health: log directory is missing.", args.notify, 1)

    runs = read_runs(log_dir)
    if not runs:
        return report("IDrive backup health: no recognized online backup results found.",
                      args.notify, 1)

    latest = max(runs, key=lambda run: run[0])
    successes = [run for run in runs if run[1].startswith("Success")]
    now = datetime.datetime.now(datetime.timezone.utc).timestamp()
    last_success = max(successes, key=lambda run: run[0]) if successes else None
    age = (now - last_success[0]) / 3600 if last_success else None
    latest_label = "{} {} ({})".format(latest[1], format_time(latest[0]), latest[2])

    if latest[1] not in ("Success", "Success*"):
        last_success_text = (format_time(last_success[0]) if last_success else "none recorded")
        message = "IDrive backup needs attention: latest run {}; last success {}.".format(
            latest_label, last_success_text)
        return report(message, args.notify, 1)

    if age is None:
        return report("IDrive backup health: no successful online backup result found.",
                      args.notify, 1)
    if age > args.max_age_hours:
        message = ("IDrive backup is stale: last success {} ({:.1f} hours ago; "
                   "limit {:.1f} hours).".format(
                       format_time(last_success[0]), age, args.max_age_hours))
        return report(message, args.notify, 1)

    message = ("IDrive backup is recent: latest run {}; last success {:.1f} hours ago "
               "(limit {:.1f} hours).".format(latest_label, age, args.max_age_hours))
    print(message)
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
