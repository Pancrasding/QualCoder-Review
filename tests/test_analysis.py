import json
import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from PyQt6 import QtWidgets as W
from qualcoder import research as R, review_analysis as A, review_memos as M
from qualcoder.review_map import MemoMap


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE code_name(cid INTEGER PRIMARY KEY,name,memo,catid,supercid,color);
            CREATE TABLE code_cat(catid INTEGER PRIMARY KEY,name,memo,supercatid);
            CREATE TABLE source(id INTEGER PRIMARY KEY,name,memo,fulltext);
            CREATE TABLE cases(caseid,name,memo);
            CREATE TABLE case_text(caseid,fid,pos0,pos1);
            CREATE TABLE annotation(anid,owner,fid,pos0,pos1,memo);
            CREATE TABLE project(memo);
            CREATE TABLE journal(jid,name,jentry,owner);
            CREATE TABLE code_text(ctid INTEGER PRIMARY KEY,cid,fid,owner,pos0,pos1,seltext,memo,important,avid);
            CREATE VIEW code_text_visible AS SELECT * FROM code_text;
            INSERT INTO source VALUES(1,'A','file note','A walk home'),(2,'B','','other');
            INSERT INTO code_name VALUES(1,'Walking','',NULL,NULL,'#ffffff'),(2,'Route','',NULL,NULL,'#ffffff');
            INSERT INTO code_text VALUES(1,1,1,'Ann',2,6,'walk','',NULL,NULL);
        """)
        self.app = SimpleNamespace(conn=self.db,settings={'codername':'Ann'})
        with self.db:
            self.root = A.create(self.db,'为什么绕路',1,'Ann',('file',1),'detour')
            A.connect(self.db,self.root,[('excerpt',1)],4,'night')

    def test_file_note_and_analysis_are_independent(self):
        n = A.analyses(self.db)[0]
        M.store(self.app,self.db,n,'new idea')
        self.assertEqual(self.db.execute('SELECT memo FROM source WHERE id=1').fetchone()[0],'file note')
        self.assertEqual(self.db.execute('SELECT body FROM qc_revision').fetchone()[0],'detour')
        with self.assertRaises(ValueError):
            M.store(self.app,self.db,n,'stale editor')
        self.assertFalse(A.edges(self.db)[self.root][('file',1)][3])
        self.assertTrue(A.edges(self.db)[('file',1)][self.root][3])

    def test_cycle_report_and_conflicts(self):
        with self.db:
            A.connect(self.db,('file',1),[('excerpt',1)],2,'related')
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db:
                A.connect(self.db,('excerpt',1),[self.root],0,'')
        with self.assertRaises(ValueError):
            A.connect(self.db,self.root,[self.root],1,'')
        ix = R.Index(self.app)
        panel = SimpleNamespace(dialog=SimpleNamespace(ix=ix,scope=lambda:('file',1)),conn=self.db,notes=[])
        items = A.catalogue(panel)
        text = A.report(self.root,items,A.edges(self.db),trail=True)
        self.assertEqual(text.count('detour'),1)
        self.assertIn('file note',text)
        text = A.report(self.root,items,A.edges(self.db),counter=True)
        self.assertIn('walk',text)
        self.assertIn('night',text)
        self.assertNotIn('file note',text)

    def test_merge_and_delete_prevent_recycled_links(self):
        with self.db:
            A.connect(self.db,self.root,[('code',1),('code',2)],1,'checks')
            self.db.execute('INSERT INTO qc_map VALUES (?,?,?)',('view','analysis:1','{"code:1":[5,6]}'))
            A.transfer(self.db,'code',1,2)
            self.db.execute('DELETE FROM code_name WHERE cid=1')
            self.assertEqual(json.loads(self.db.execute('SELECT positions FROM qc_map').fetchone()[0]),{'code:2':[5,6]})
            self.db.execute('DELETE FROM code_name WHERE cid=2')
            self.db.execute("INSERT INTO code_name(cid,name) VALUES(2,'new code')")
        self.assertNotIn(('code',2),A.edges(self.db)[self.root])
        self.assertEqual(self.db.execute('SELECT positions FROM qc_map').fetchone()[0],'{}')

    def test_copy_keeps_analysis_on_original(self):
        with self.db:
            A.connect(self.db,self.root,[('code',1)],2,'walk')
            R.copy_markings(self.db,1,2,False)
        links = A.edges(self.db)[self.root]
        self.assertIn(('code',1),links)
        self.assertNotIn(('code',2),links)

    def test_link_navigation_and_graph(self):
        app = W.QApplication.instance() or W.QApplication([])
        ui = R.Review(self.app,tab=1)
        pane = ui.library
        pane.panel.visit(self.root,False)
        self.assertEqual(pane.active.key,self.root)
        pane.panel.visit(('excerpt',1))
        self.assertEqual(pane.active.ref['seltext'],'walk')
        pane.panel.go_back()
        diagram = MemoMap(pane.panel,self.root)
        self.assertEqual(len(diagram.cards),3)
        diagram.cards[('file',1)].setPos(80,300)
        with patch.object(W.QInputDialog,'getText',return_value=('Test',True)):
            diagram.save()
        diagram.arrange()
        with patch.object(W.QInputDialog,'getItem',return_value=('Test',True)):
            diagram.load()
        self.assertEqual(diagram.positions()[('file',1)],[80,300])
        self.assertFalse(diagram.image().isNull())
        diagram.close()
        ui.close()
        app.processEvents()
