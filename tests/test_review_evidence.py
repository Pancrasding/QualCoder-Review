import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from qualcoder.review_evidence import execute


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'demo.sqlite'
        db = sqlite3.connect(path)
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE code_name(cid INTEGER PRIMARY KEY,name,memo,catid,supercid);
            CREATE TABLE code_cat(catid INTEGER PRIMARY KEY,name,memo,supercatid);
            CREATE TABLE source(id INTEGER PRIMARY KEY,name,memo,fulltext);
            CREATE TABLE code_text(ctid INTEGER PRIMARY KEY,cid,fid,owner,pos0,pos1,seltext,memo);
            CREATE VIEW code_text_visible AS SELECT * FROM code_text WHERE owner='Ann';
            INSERT INTO source VALUES(1,'A','','A walk');
            INSERT INTO code_name VALUES(1,'Walking','',NULL,NULL);
            INSERT INTO code_text VALUES(1,1,1,'Ann',2,6,'walk','note#####private');
            INSERT INTO code_text VALUES(2,1,1,'Ben',2,6,'walk','hidden');
        """)
        self.db = db
        self.mode = 2
        self.server = SimpleNamespace(
            app=SimpleNamespace(conn=db, settings={'codername': 'Ann'}),
            review_session='current', _connect=lambda: sqlite3.connect(path),
            _current_ai_permissions=lambda: self.mode, AI_PERMISSION_FULL_ACCESS=2,
            _tool_project_get_status=lambda: dict(project_name='Demo'))

    def write(self, name, **kwargs):
        return execute(self.server, name, dict(dict(project='Demo', session='current'), **kwargs))

    def test_scope(self):
        self.mode = 1
        self.assertEqual(execute(self.server, 'analysis_list', {})['total'], 0)
        with self.assertRaises(ValueError):
            self.write('analysis_create', title='X', memo='text')
        self.mode = 2
        with self.assertRaises(ValueError):
            self.write('analysis_create', title='X', memo='text', session='old')
        self.assertFalse(self.db.execute("SELECT 1 FROM sqlite_master WHERE name='qc_analysis'").fetchall())

    def test_history(self):
        self.write('analysis_create', title='X', memo='draft')
        with self.db:
            self.db.execute("UPDATE qc_analysis SET memo='draft#####private'")
        self.write('analysis_update', node='analysis:1', revision=1, memo='【Code #1 · Walking】')
        with self.assertRaises(ValueError):
            self.write('analysis_update', node='analysis:1', revision=1, memo='stale')
        self.assertIn('#####private', self.db.execute("SELECT memo FROM qc_analysis").fetchone()[0])
        item = execute(self.server, 'analysis_read', dict(node='analysis:1', history=True))
        self.assertEqual(item['citations'][0]['node'], 'code:1')
        self.assertEqual(item['revision'], 2)
        self.assertNotIn('private', str(item))

    def test_trace(self):
        for title in ('Theory', 'Claim', 'Other'):
            self.write('analysis_create', title=title, memo='text')
        for a, b, relation in [(1, 'analysis:2', 'elaborated_by'), (2, 'code:1', 'related'),
                               (3, 'code:1', 'related'), (3, 'excerpt:1', 'counterexample')]:
            self.write('analysis_link', a=f'analysis:{a}', b=b, relation=relation, reason='why')
        self.mode = 1
        trace = execute(self.server, 'analysis_trace', dict(node='analysis:1', direction='forward'))
        self.assertNotIn('private', str(trace))
        self.assertNotIn('hidden', str(trace))
        self.assertEqual(trace['rows'][-1]['item']['quote'], 'walk')
        self.assertTrue(trace['rows'][-1]['candidate'])
        reverse = execute(self.server, 'analysis_trace', dict(node='excerpt:1', direction='reverse'))
        self.assertIn('analysis:1', [r['item']['node'] for r in reverse['rows']])
        audit = execute(self.server, 'analysis_audit', {})['rows']
        self.assertEqual(audit[1]['possible_links'][0]['node'], 'analysis:3')
        self.assertEqual(audit[2]['counterexamples'], ['excerpt:1'])
        with self.assertRaises(ValueError):
            execute(self.server, 'analysis_read', dict(node='excerpt:2'))
