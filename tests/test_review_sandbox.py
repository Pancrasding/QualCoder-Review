import sqlite3
import unittest
from qualcoder import review_analysis as A, review_sandbox as S


class SuggestionTests(unittest.TestCase):
    def setUp(self):
        self.db = db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE source(id,name);
            CREATE TABLE code_name(cid,name);
            CREATE TABLE code_text(ctid,cid,fid,pos0,pos1,owner,seltext,memo);
            CREATE VIEW code_text_visible AS SELECT * FROM code_text WHERE owner='Ann';
            INSERT INTO source VALUES(1,'A.txt');
            INSERT INTO code_name VALUES(1,'Walk');
            INSERT INTO code_text VALUES(1,1,1,0,4,'Ann','walk','why?#####personal'),
            (2,1,1,5,8,'Ann','sit',''), (3,1,1,5,8,'Ann','sit','copy');
        """)
        refs = S.R.rows(db, 'SELECT t.*, c.name codename, s.name filename FROM code_text t JOIN code_name c ON c.cid=t.cid JOIN source s ON s.id=t.fid')
        self.batch = dict(schema=1, batch='Demo', label='demo',
                          refs={str(x['ctid']): [1,S.signature(x)] for x in refs},
                          rows=[dict(id=1,group=0,title='Question',body='Body',ask='Follow-up',
                                     edges=[[2,2,'Because'],[3,0,'Related']]),
                                dict(id=2,group=3,title='Other',body='',ask='',edges=[[3,0,'Copy']])])

    def test_preview_and_stale_sources(self):
        self.assertTrue(S.valid(self.batch))
        self.assertEqual(len(S.matching(self.db,self.batch)),3)
        self.assertFalse(A.ready(self.db))
        self.db.execute("UPDATE code_text SET memo='why?#####updated' WHERE ctid=1")
        self.assertIn(1,S.matching(self.db,self.batch))
        self.db.execute("UPDATE code_text SET memo='new' WHERE ctid=1")
        self.db.execute("UPDATE code_text SET owner='Hidden' WHERE ctid=2")
        self.assertEqual(list(S.matching(self.db,self.batch)),[3])
        with self.assertRaises(ValueError):
            S.adopt(self.db,self.batch,1,2,2,'Because')
        self.assertFalse(A.ready(self.db))

    def test_confirm_one_never_replace(self):
        with self.db:
            S.adopt(self.db,self.batch,1,2,3,'My comparison')
        for a,b in [(1,2),(2,1),(2,3)]:
            with self.assertRaises(ValueError):
                S.adopt(self.db,self.batch,a,b,0,'Should fail')
        graph=A.edges(self.db)
        self.assertEqual(list(graph['excerpt',1]), [('excerpt',2)])
        self.assertIn('Demo',graph['excerpt',1]['excerpt',2][2])
        self.assertEqual(len(A.analyses(self.db)),0)
        self.assertEqual(self.db.execute('SELECT memo FROM code_text WHERE ctid=1').fetchone()[0],
                         'why?#####personal')

    def test_overview_keeps_memos_and_distinguishes_shared_evidence(self):
        refs = S.matching(self.db,self.batch)
        rows = {1:dict(title='First',edges=[[3,0,'a']]),2:dict(title='Second',edges=[[3,2,'b']])}
        links = S.O.links(self.batch,rows,refs,False)
        self.assertEqual([(x[2],x[4]) for x in links], [('shared',3)])
        rows[1]['edges'].append([2,3,'compare'])
        self.assertEqual([x[2] for x in S.O.links(self.batch,rows,refs,False)], ['direct'])
        self.assertEqual(len(S.O.topics(self.batch,rows)),2)
        self.assertFalse(A.ready(self.db))

    def test_overview_optional_comparisons(self):
        refs = S.matching(self.db,self.batch)
        refs[2]['fid']=2
        rows={k:dict(title=str(k),edges=[]) for k in refs}
        self.batch['overview']=dict(themes=[['Theme',[[1,'One'],[2,'Two']]]],
                                    comparisons=[[1,2,'Compare'],[2,1,'Reverse']])
        self.assertIn(3,S.O.topics(self.batch,rows))
        self.assertFalse(S.O.links(self.batch,rows,refs,False))
        self.assertEqual([e[2] for e in S.O.links(self.batch,rows,refs,True)],['compare'])
        self.assertFalse(A.ready(self.db))
