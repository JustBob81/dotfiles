"""Synthetic desktop profiles only. Never read a live IDrive profile."""
import contextlib
import hashlib
from unittest.mock import patch
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import tempfile
import time
import tarfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
cli = runpy.run_path(str(ROOT / "tooling/idrive-policy"))


class PolicyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.timer = dict(UnitFileState="disabled", ActiveState="inactive")
        timer_patch = patch.dict(cli["audit"].__globals__, {"timer_state": lambda: self.timer})
        timer_patch.start()
        self.addCleanup(timer_patch.stop)
        self.policy, self.roots = cli["validate"](ROOT / "config")
        self.profiles = self.home / "profiles"
        self.folder = self.profiles / "private-account/Backup/DefaultBackupSet"
        self.folder.mkdir(parents=True)
        self.selection = self.folder / "BackupsetFile.enc.json"
        self.job = self.folder / "jobSummary.json"
        self.job_data = dict(status="Success", failed_count=0, end_time=int(time.time()))
        self.job.write_text(json.dumps(self.job_data))
        self.paths = {}
        for name in self.policy["include"]:
            path = self.home / name
            if name == ".authinfo.gpg":
                path.write_bytes(b"synthetic ciphertext")
                path.chmod(0o600)
            else:
                path.mkdir(mode=0o700)
            self.paths[str(path) + ("/" if path.is_dir() else "")] = {}
        self.archive = self.home / "key-recovery/gpg-key-backup-20260101T120000Z.tar.gz.gpg"
        self.archive.write_bytes(b"synthetic fixture")
        self.sidecar = Path(str(self.archive) + ".sha256")
        self.sidecar.write_text(hashlib.sha256(self.archive.read_bytes()).hexdigest() + "  /tmp/old-path\n")
        for file in (self.archive, self.sidecar):
            file.chmod(0o600)
        inspector = patch("subprocess.check_output", wraps=cli["subprocess"].check_output)
        original = cli["subprocess"].check_output
        self.inspect = inspector.start()
        self.addCleanup(inspector.stop)
        self.inspect.side_effect = lambda args, **kw: (
            b"PGP RSA encrypted session key" if args[0] == "file" and args[-1].endswith(".authinfo.gpg")
            else b"GPG symmetrically encrypted data"
            if args[0] == "file" else original(args, **kw))
        self.selection.write_text(json.dumps(self.paths))
        self.links = self.home / ".config/systemd/user/timers.target.wants"
        self.links.mkdir(parents=True)
        for name in self.roots:
            unit = name.replace(" ", r"\x20")
            path = self.home / "IDriveACLs" / (unit + ".acl")
            path.write_text(f"# file: {name}\n# owner: 1000\n# group: 1000\n"
                            "# type: directory\nuser::rwx\ngroup::---\nother::---\n# entries: 1\n\n")
            path.chmod(0o600)
            link = self.links / ("idrive-acl@" + unit + ".timer")
            link.symlink_to(ROOT / "config/systemd/user/idrive-acl@.timer")

    def audit(self, code, diff=False):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = cli["audit"](self.policy, self.roots, self.home, self.profiles, diff)
        self.assertEqual(result, code, output.getvalue())
        self.assertNotIn("private-account", output.getvalue())
        return output.getvalue()

    def test_matching_and_manual(self):
        self.assertIn("13/13", self.audit(0))
        output = self.audit(0, True)
        self.assertIn("MANUAL", output)
        self.assertNotIn("INFO", output)

    def test_selection_diff_and_redaction(self):
        del self.paths[str(self.home / "scan") + "/"]
        del self.paths[str(self.home / "key-recovery") + "/"]
        self.paths["/private-account"] = {}
        self.selection.write_text(json.dumps(self.paths))
        before = self.selection.read_bytes()
        report = self.audit(1, True)
        self.assertIn("missing selection scan", report)
        self.assertIn("key-recovery", report)
        self.assertEqual(self.selection.read_bytes(), before)

    def test_authinfo_guard(self):
        path = self.home / ".authinfo.gpg"
        path.chmod(0o644)
        self.assertIn(".authinfo.gpg", self.audit(1))
        path.chmod(0o600)
        self.inspect.side_effect = None
        self.inspect.return_value = b"ASCII text"
        self.assertFalse(cli["encrypted_input"](path))
        path.write_bytes(b"")
        self.assertFalse(cli["encrypted_input"](path))
        path.unlink()
        path.symlink_to(self.archive)
        self.assertFalse(cli["encrypted_input"](path))

    def test_recovery_guard(self):
        self.archive.chmod(0o644)
        self.assertIn("key-recovery", self.audit(1))
        self.archive.chmod(0o600)
        self.archive.write_bytes(b"changed")
        self.assertIn("key-recovery", self.audit(1))
        self.archive.write_bytes(b"synthetic fixture")
        (self.archive.parent / "unexpected").touch()
        self.assertIn("key-recovery", self.audit(1))

    def test_reject_plaintext(self):
        self.inspect.side_effect = None
        self.inspect.return_value = b"ASCII text"
        self.assertFalse(cli["recovery_files"](self.archive.parent))

    def test_unknown_profiles(self):
        self.selection.write_text("invalid")
        self.assertIn("UNKNOWN selection", self.audit(2))
        (self.profiles / "other/Backup/DefaultBackupSet").mkdir(parents=True)
        self.assertIn("found 2", self.audit(2))
        shutil.rmtree(self.profiles)
        self.assertIn("found 0", self.audit(2))

    def test_health_uses_desktop_profile_only(self):
        import idrive_backup_health as health
        import pwd
        username = pwd.getpwuid(os.getuid()).pw_name
        (self.home / username).symlink_to(self.profiles)
        with patch.object(Path, "home", return_value=self.home), patch.object(health, "PROFILES", self.home), patch("sys.argv", ["health"]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(health.main(), 0)
            self.job.write_text("invalid")
            self.assertEqual(health.main(), 1)
            self.job.unlink()
            self.assertEqual(health.main(), 1)

    def test_user_profile_supersedes_previous_desktop_data(self):
        current = self.home / ".config/idrive/user_profile"
        current.mkdir(parents=True)
        self.assertIn("found 0", self.audit(2))
        migrated = current / "private-account/Backup/DefaultBackupSet"
        shutil.copytree(self.folder, migrated)
        self.job.write_text("broken old profile")
        self.audit(0)
        (migrated / "jobSummary.json").write_text("broken current profile")
        self.audit(2)
        (current / "another/Backup/DefaultBackupSet").mkdir(parents=True)
        self.assertIn("found 2", self.audit(2))

    def test_archive_audit(self):
        self.timer["UnitFileState"] = "linked"
        self.audit(0)
        self.timer["ActiveState"] = "active"
        self.assertIn("not disabled", self.audit(1))
        self.timer.update(UnitFileState="enabled", ActiveState="active")
        self.assertIn("not disabled", self.audit(1))
        self.policy["enable_authinfo_snapshot"] = True
        self.assertIn("missing or unsafe credential archive", self.audit(1))
        archive = self.home / "Documents/IDriveSnapshots/encrypted-authinfo.tar.gz"
        archive.parent.mkdir(mode=0o700)
        with tarfile.open(archive, "w:gz") as bundle:
            bundle.add(self.home / ".authinfo.gpg", arcname=".authinfo.gpg")
        archive.chmod(0o600)
        self.audit(0)
        self.timer["ActiveState"] = "inactive"
        self.assertIn("not enabled", self.audit(1))
        self.timer["ActiveState"] = "active"
        archive.chmod(0o644)
        self.assertIn("unsafe credential archive", self.audit(1))
        archive.chmod(0o600)
        os.utime(archive, (1, 1))
        self.assertIn("stale credential archive", self.audit(1))
        archive.write_bytes(b"invalid")
        self.assertIn("unreadable credential archive", self.audit(1))

    def test_archive_opt_in(self):
        config = self.home / "config"
        config.mkdir()
        for item in ("idrive-acl-roots.json", "idrive-backup-health.env", "systemd"):
            (config / item).symlink_to(ROOT / "config" / item)
        path = config / "idrive-backup-policy.json"
        self.assertIs(self.policy["enable_authinfo_snapshot"], False)
        path.write_text(json.dumps(dict(self.policy, enable_authinfo_snapshot=True)))
        cli["validate"](config)
        path.write_text(json.dumps(dict(self.policy, enable_authinfo_snapshot="false")))
        with self.assertRaises(ValueError):
            cli["validate"](config)

    def test_freshness(self):
        for changes, code in [({"status": "Failed"}, 1), ({"failed_count": 2}, 1),
                              ({"end_time": 1}, 1), ({"end_time": "bad"}, 2),
                              ({"end_time": int(time.time()) + 3600}, 2)]:
            self.job.write_text(json.dumps(dict(self.job_data, **changes)))
            self.audit(code)

    def test_manifest_structure(self):
        path = self.home / "IDriveACLs/scan.acl"
        original = path.read_text()
        for invalid in ("fixture", original[:-1], original.replace("scan", "Documents"),
                        original.replace("entries: 1", "entries: 2"),
                        original.replace("user::rwx", "user:12345:rwx"),
                        original.replace("group::---", "group::zzz")):
            path.write_text(invalid)
            self.assertIn("invalid, incomplete or legacy ACL manifest for scan", self.audit(1))

    def test_stale_missing_and_insecure(self):
        path = self.home / "IDriveACLs/scan.acl"
        os.utime(path, (1, 1))
        self.assertIn("stale", self.audit(1))
        path.unlink()
        self.assertIn("missing", self.audit(1))
        path.parent.chmod(0o755)
        self.assertIn("nonprivate", self.audit(1))

    def test_policy_validation(self):
        for field, value in [("include", ["../escape"]), ("include", ["scan", "scan"]),
                             ("maximum_backup_age_hours", 42), ("maximum_snapshot_age_hours", 0),
                             ("schedule", dict(self.policy["schedule"], snapshot_time="15:00")),
                             ("exclude_directory_names", ["Documents"])]:
            config = self.home / "config"
            config.mkdir(exist_ok=True)
            for item in ("idrive-acl-roots.json", "idrive-backup-health.env", "systemd"):
                if not (config / item).exists():
                    (config / item).symlink_to(ROOT / "config" / item)
            (config / "idrive-backup-policy.json").write_text(json.dumps(dict(self.policy, **{field: value})))
            with self.assertRaises(ValueError):
                cli["validate"](config)


if __name__ == "__main__":
    unittest.main()
