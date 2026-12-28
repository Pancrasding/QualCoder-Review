"""Regression checks for duplicate codings, source edits and dialog lifetime."""
import ast
import sqlite3
import unittest
from pathlib import Path

from qualcoder import research

PKG = Path(research.__file__).parent


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.execute("""CREATE TABLE code_text (
            ctid INTEGER PRIMARY KEY, cid INTEGER, fid INTEGER, pos0 INTEGER,
            pos1 INTEGER, owner TEXT, seltext TEXT, memo TEXT, important INTEGER,
            avid INTEGER, UNIQUE (cid, fid, pos0, pos1, owner))""")
        self.db.executemany("INSERT INTO code_text VALUES (?,?,?,?,?,?,?,?,?,?)", [
            (11, 1, 7, 2, 5, 'A', 'abc', 'source', 1, 3),
            (12, 2, 7, 2, 5, 'A', 'abc', 'target', None, None),
            (13, 1, 7, 2, 5, 'B', 'abc', 'other coder', None, None),
            (14, 1, 8, 2, 5, 'A', 'abc', 'other file', None, None),
            (15, 1, 7, 2, 6, 'A', 'abcd', 'overlap', None, None)])
        self.db.commit()

    def merge(self):
        with self.db:
            research.merge_text_codings(self.db, 1, 2, 'Old')

    def test_duplicate_keeps_target_id_memos_flag_and_link(self):
        self.merge()
        self.assertEqual(self.db.execute(
            'select ctid,cid,memo,important,avid from code_text order by ctid').fetchall(), [
            (12, 2, 'target\n\n〔Old〕\nsource', 1, 3),
            (13, 2, 'other coder', None, None), (14, 2, 'other file', None, None),
            (15, 2, 'overlap', None, None)])

    def test_equal_or_null_memos_and_target_flag(self):
        for memo in ('source', None):
            with self.db:
                self.db.execute("UPDATE code_text SET memo=?, important=1 WHERE ctid=12", (memo,))
                self.db.execute("UPDATE code_text SET important=NULL WHERE ctid=11")
                self.merge()
            text, flag = self.db.execute('SELECT memo,important FROM code_text WHERE ctid=12').fetchone()
            self.assertEqual(text.count('source'), 1)
            self.assertEqual(flag, 1)
            if memo:
                self.db.execute("INSERT INTO code_text VALUES(11,1,7,2,5,'A','abc','source',NULL,3)")

    def test_conflicting_media_rolls_back(self):
        self.db.execute('update code_text set avid=22 where ctid=12')
        self.db.commit()
        with self.assertRaises(ValueError):
            self.merge()
        self.assertEqual(self.db.execute('select count(*) from code_text').fetchone()[0], 5)


class RefreshTests(unittest.TestCase):
    def test_full_and_partial_documents(self):
        for a, b, length, expected in [
                (0, 4, 9, (0, 9)), (0, 4, 2, (0, 2)), (0, 4, 0, (0, 0)),
                (0, 2, 9, (0, 2)), (1, 4, 3, (1, 3)), (2, 4, 1, (1, 1))]:
            old = dict(start=a, end=b, characters=4)
            self.assertEqual(research.refreshed_range(old, length), expected)


class DialogTests(unittest.TestCase):
    def test_dialog_constructor_called_once(self):
        for file in PKG.glob('*.py'):
            if 'QDialog.__init__' not in file.read_text('utf8'):
                continue
            for cls in ast.walk(ast.parse(file.read_bytes())):
                if not isinstance(cls, ast.ClassDef):
                    continue
                for func in cls.body:
                    if getattr(func, 'name', '') != '__init__':
                        continue
                    calls = [n.lineno for n in ast.walk(func) if isinstance(n, ast.Call)
                             and getattr(n.func, 'attr', '') == '__init__'
                             and ('QDialog' in ast.unparse(n.func) or ast.unparse(n.func).startswith('super('))]
                    self.assertLessEqual(len(calls), 1, (file.name, cls.name, calls))
