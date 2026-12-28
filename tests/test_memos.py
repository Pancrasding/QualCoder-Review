"""Memo identity, write conflicts and independence from the organiser draft."""
import sqlite3
import unittest
from types import SimpleNamespace

from qualcoder.review_memos import Note, flagged, store, toggle_star


class MemoChecks(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE code_name(cid INTEGER PRIMARY KEY, memo TEXT);
            CREATE TABLE code_text(ctid INTEGER PRIMARY KEY, cid, fid, owner, pos0, pos1, seltext, memo, important);
            INSERT INTO code_name VALUES(1, 'same');
            INSERT INTO code_text VALUES(1, 1, 2, 'A', 3, 7, 'walk', 'same', 0);
        """)
        self.app = SimpleNamespace(conn=self.db, settings={'codername': 'A'})
        ref = dict(cid=1, fid=2, owner='A', pos0=3, pos1=7, seltext='walk')
        self.note = Note(('excerpt', 1), 'Excerpt', 'Route', 'same', ('code', 1), ref, 'A')

    def test_flags_are_separate_and_follow_memo_lifetime(self):
        for key in (self.note.key, self.note.node):
            toggle_star(self.app, self.db, key, 'A', True)
        self.assertEqual(flagged(self.db, 'A'), {self.note.key, self.note.node})
        self.assertFalse(flagged(self.db, 'B'))
        self.assertEqual(self.db.execute('SELECT important FROM code_text').fetchone(), (0,))
        store(self.app, self.db, self.note, '')
        self.assertEqual(flagged(self.db, 'A'), {self.note.node})
        self.db.execute('DELETE FROM code_name')
        self.db.execute("INSERT INTO code_name VALUES(1,'new')")
        self.assertFalse(flagged(self.db, 'A'))

    def test_do_not_overwrite_another_edit_or_another_coders_excerpt(self):
        self.app.settings['codername'] = 'B'
        with self.assertRaises(ValueError):
            store(self.app, self.db, self.note, 'changed')
        self.app.settings['codername'] = 'A'
        with self.db:
            self.db.execute("UPDATE code_text SET memo='elsewhere'")
        with self.assertRaises(ValueError):
            store(self.app, self.db, self.note, 'changed')
        self.assertEqual(self.db.execute('SELECT memo FROM code_text').fetchone(), ('elsewhere',))

    def test_draft_and_search(self):
        self.assertTrue(self.note.matches('walk'))
        self.assertTrue(self.note.matches('route'))
        self.assertTrue(self.note.matches('same'))
        draft = {'memo': 'pending'}
        note = Note(('code', 1), 'Code', 'Route', 'pending', draft=draft)
        store(self.app, self.db, note, 'edited')
        self.assertEqual(draft['memo'], 'edited')
        self.assertEqual(self.db.execute('SELECT memo FROM code_name').fetchone(), ('same',))
