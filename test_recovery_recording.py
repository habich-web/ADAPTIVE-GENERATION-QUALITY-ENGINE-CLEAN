import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from merge_recovery import record_recovery_attempt, save_recovery_history, load_recovery_history


class RecoveryRecordingTests(unittest.TestCase):
    def test_record_once_per_exact_revision(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "history.json"
            args = ("Owner/Repo", 42, "a"*40, "b"*40)
            with self.assertRaises(FileNotFoundError):
                record_recovery_attempt(path, *args)
            save_recovery_history(path, [])
            self.assertTrue(record_recovery_attempt(path, *args))
            self.assertFalse(record_recovery_attempt(path, "owner/repo", *args[1:]))
            self.assertTrue(record_recovery_attempt(path, *args[:3], "c"*40))
            self.assertEqual(len(load_recovery_history(path)), 2)
            path.write_text("invalid", encoding="utf-8")
            with self.assertRaises(ValueError):
                record_recovery_attempt(path, *args)

    def test_exclusive_writer(self):
        from merge_recovery import record_recovery_attempt_exclusive
        with TemporaryDirectory() as directory:
            path = Path(directory) / "history.json"
            lock = Path(str(path) + ".lock")
            args = ("owner/repo", 42, "a"*40, "b"*40)
            save_recovery_history(path, [])
            lock.touch()
            with self.assertRaises(FileExistsError):
                record_recovery_attempt_exclusive(path, *args)
            self.assertTrue(lock.exists())
            self.assertEqual(load_recovery_history(path), [])
            lock.unlink()
            self.assertTrue(record_recovery_attempt_exclusive(path, *args))
            self.assertFalse(record_recovery_attempt_exclusive(path, *args))
            self.assertFalse(lock.exists())
            path.write_text("invalid", encoding="utf-8")
            with self.assertRaises(ValueError):
                record_recovery_attempt_exclusive(path, *args)
            self.assertFalse(lock.exists())
