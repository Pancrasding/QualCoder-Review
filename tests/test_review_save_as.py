import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from qualcoder.review_save_as import snapshot, destination, revision


class SaveAsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name).resolve() / '访谈.qda'
        self.source.mkdir()
        self.dest = destination(self.source, self.source.parent, '新版')
        db = sqlite3.connect(self.source / 'data.qda')
        self.addCleanup(db.close)
        db.executescript("create table project(about);insert into project values('QualCoder');")
        self.app = SimpleNamespace(project_path=str(self.source), conn=db)
        (self.source / 'notes.txt').write_text('demo')

    def test_save_and_replace(self):
        self.assertIsNone(snapshot(self.app, self.dest))
        self.assertEqual((self.dest / 'notes.txt').read_text(), 'demo')
        (self.source / 'notes.txt').write_text('new')
        with self.assertRaises(ValueError):
            snapshot(self.app, self.dest)
        backup = snapshot(self.app, self.dest, revision(self.dest))
        self.assertEqual((backup / 'notes.txt').read_text(), 'demo')
        self.assertEqual((self.dest / 'notes.txt').read_text(), 'new')

    def test_rollback_if_rename_fails(self):
        snapshot(self.app, self.dest)
        original = Path.rename

        def move(path, to):
            if path.name == 'project':
                raise PermissionError('Simulated lock')
            return original(path, to)
        with patch.object(Path, 'rename', move), self.assertRaises(PermissionError):
            snapshot(self.app, self.dest, revision(self.dest))
        self.assertEqual((self.dest / 'notes.txt').read_text(), 'demo')

    def test_reject_active_folder_nested_folder_and_non_project(self):
        self.dest.mkdir()
        for parent, name in [(self.source.parent, '访谈'), (self.source, 'child'),
                             (self.source.parent, '新版.qda'), (self.source.parent, '../sibling')]:
            with self.assertRaises(ValueError):
                destination(self.source, parent, name)

    def test_reject_open_transaction(self):
        self.app.conn.execute("update project set about='QualCoder-test'")
        with self.assertRaises(ValueError):
            snapshot(self.app, self.dest)
        self.assertFalse(self.dest.exists())
