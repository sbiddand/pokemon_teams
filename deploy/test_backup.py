import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from backup import backup


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "source.db"
        self.destination = Path(self.temp.name) / "backups"
        self.db = sqlite3.connect(self.source)
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE saved_team (name TEXT)")
        self.db.commit()

    def test_snapshot_restores_committed_data_while_wal_is_in_use(self):
        self.db.execute("INSERT INTO saved_team VALUES ('Saved team')")
        self.db.commit()
        self.db.execute("INSERT INTO saved_team VALUES ('Uncommitted edit')")
        snapshot = backup(self.source, self.destination)
        with closing(sqlite3.connect(snapshot)) as restored:
            self.assertEqual(restored.execute("SELECT name FROM saved_team").fetchall(),
                             [("Saved team",)])
            self.assertEqual(restored.execute("PRAGMA quick_check").fetchall(), [("ok",)])

    def test_retains_seven_successful_snapshots_and_preserves_unrelated_files(self):
        self.destination.mkdir()
        unrelated = self.destination / "keep-me.txt"
        unrelated.write_text("unrelated")
        snapshots = [backup(self.source, self.destination) for _ in range(9)]
        self.assertEqual(sorted(self.destination.glob("pokemon-*.sqlite3")), snapshots[-7:])
        self.assertTrue(unrelated.exists())

    def test_missing_source_never_prunes_good_snapshots_or_creates_empty_database(self):
        snapshots = [backup(self.source, self.destination) for _ in range(7)]
        missing = Path(self.temp.name) / "missing.db"
        with self.assertRaises(sqlite3.OperationalError):
            backup(missing, self.destination)
        self.assertEqual(sorted(self.destination.glob("pokemon-*.sqlite3")), snapshots)
        self.assertFalse(missing.exists())
        self.assertEqual(list(self.destination.glob("*.partial")), [])
