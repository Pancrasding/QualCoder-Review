import json
import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from PyQt6 import QtCore as C, QtWidgets as W
from qualcoder import review_note_tools as tools
from qualcoder import research as R, review_analysis as A, review_memos as M
from qualcoder.review_map import MemoMap


class AnalysisTests(unittest.TestCase):
    def test_concurrent_additions_and_draft_recovery(self):
        old = SimpleNamespace(codes={1: dict(name='A')}, cats={7: dict(name='Parent')})
        live = SimpleNamespace(codes={**old.codes, 2: dict(name='B'), 3: dict(name='C')}, cats=old.cats)
        graph = SimpleNamespace(review_catalog={('code', 1): old.codes[1], ('cat', 7): old.cats[7]})
        draft = dict(base=R.draft_base(graph))
        limits = R.draft_limits(graph)
        graph.review_catalog.update({('code', i): row for i, row in live.codes.items()})
        R.check_organiser_snapshot(old, live, [dict(cid=1, name='Renamed')])
        self.assertTrue(R.draft_compatible(graph, draft))
        self.assertTrue(R.draft_compatible(graph, dict(draft, limits=limits)))
        with self.assertRaises(ValueError):
            R.check_organiser_snapshot(old, live, [dict(cid=1, name='C')])
        graph.review_catalog['code', 1] = live.codes[1] = dict(name='Other')
        self.assertFalse(R.draft_compatible(graph, draft))
        self.assertFalse(R.draft_compatible(graph, dict(draft, limits=limits)))
        with self.assertRaises(ValueError):
            R.check_organiser_snapshot(old, live, [])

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

    def test_memo_modes(self):
        for own, excerpts, expected in [
                ('  ', [], [True, False, False, False]),
                ('definition', [], [True, True, True, False]),
                ('', ['evidence'], [True, True, False, True]),
                ('definition', ['evidence'], [True, True, True, True])]:
            self.assertEqual([M.matches_memo(i, own, excerpts) for i in range(4)], expected)

    def test_jump_highlights_in_full_file_summary(self):
        self.qt_app = W.QApplication.instance() or W.QApplication([])
        with self.db:
            self.db.execute("UPDATE code_text SET memo='specific' WHERE ctid=1")
            self.db.execute("UPDATE code_name SET memo='general' WHERE cid=1")
        self.app.project_path = 'example.qda'
        window = W.QWidget()
        window.app = self.app
        host = SimpleNamespace(review_files=W.QComboBox())
        host.review_files.addItem('A', ('file', 1))
        def inspect(ui):
            pane = ui.library
            self.assertEqual(ui.scope(), ('file', 1))
            self.assertEqual(pane.active.key, ('excerpt', 1))
            self.assertEqual(pane.code.currentIndex(), 0)
            self.assertEqual(pane.category.currentIndex(), 0)
            self.assertEqual({n.key for n in pane.results}, {n.key for n in pane.notes})
            self.assertIn(('file', 1), [n.key for n in pane.results])
            self.assertEqual(len(pane.grid.selectedItems()), 3)
            return 0
        with patch.object(R.Review, 'exec', inspect):
            R.launch(window, 1, memo_key=('excerpt', 1), focus_node=('code', 1), scope_host=host)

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

    def test_citations_in_summary_and_map(self):
        app = W.QApplication.instance() or W.QApplication([])
        ui = R.Review(self.app, tab=1)
        self.addCleanup(ui.close)
        pane = ui.library
        pane.panel.visit(self.root)
        self.assertEqual(pane.tools.material_scope(), ('project', None))
        self.assertFalse(pane.tools.marker.isVisible())
        C.QTimer.singleShot(0, lambda: app.activeModalWidget().accept())
        tools.pick_nodes(pane.tools, 'code')
        pane.panel.visit(('file', 1))
        self.assertEqual(pane.tools.material_scope(), ('file', 1))
        saved = A.analyses(self.db)[0].text
        self.assertIn('Route】', saved)
        self.assertIn(('code', 2), pane.panel.graph[self.root])
        self.assertEqual(A.edges(self.db)[self.root][('code', 2)][1:3], (0, ''))
        self.assertEqual(pane.editor.toPlainText(), 'file note')

        def edit_map():
            dialog = app.activeModalWidget()
            bar = dialog.findChild(tools.NoteToolbar)
            tools.insert(bar.editor, 'map edit ')
            dialog.accept()

        diagram = MemoMap(pane.panel, self.root)
        self.addCleanup(diagram.close)
        C.QTimer.singleShot(0, edit_map)
        diagram.edit(self.root)
        self.assertEqual(A.analyses(self.db)[0].text, 'map edit ' + saved)

    def test_complete_existing_citations_without_overwriting_links(self):
        body = ('【Code #1 · Walking】【分类 #5 · Paths】【Category #5 · Paths】'
                '【编码 #2 · Renamed】\n**原文:** "walk"\n**片段备忘录:** "a note"\n'
                '[2-6] Paths > Walking, 案例： Home, 文件： A, 编码员： Ann.')
        with self.db:
            self.db.execute("INSERT INTO code_cat VALUES(5,'Paths','',NULL)")
            A.connect(self.db, ('code', 1), [self.root], 2, 'detail')
            other = A.create(self.db, 'Other', 1, 'Ben', None, body)
        M.store(self.app, self.db, next(n for n in A.analyses(self.db) if n.key == self.root), body)
        with self.db:
            self.assertEqual(A.complete_links(self.db, 'Ann'), ({self.root: [('cat', 5)]}, 2, 1))
            self.assertEqual(A.complete_links(self.db, 'Ann'), ({self.root: []}, 3, 1))
            self.assertEqual(A.complete_links(self.db, 'Ann', other), ({}, 0, 0))
        graph = A.edges(self.db)[self.root]
        self.assertEqual(graph[('code', 1)][1:], (2, 'detail', True))
        self.assertEqual(graph[('excerpt', 1)][1:], (4, 'night', False))
        self.assertNotIn(('code', 2), graph)

    def test_backfill_ambiguous_excerpt_and_map_button(self):
        body = '**CODED SEGMENT:** "walk"\n[2-6] Walking, File: A, Coder: Ann.'
        with self.db:
            self.db.execute("INSERT INTO code_text VALUES(2,1,1,'Ann',2,6,'walk','',NULL,NULL)")
            key = A.create(self.db,'Example',1,'Ann',None,body)
            self.assertEqual(A.complete_links(self.db, 'Ann', key), ({key: []}, 0, 1))
            self.db.execute('DELETE FROM code_text WHERE ctid=2')
        app = W.QApplication.instance() or W.QApplication([])
        self.qt_app = app
        ui = R.Review(self.app, tab=1)
        self.addCleanup(ui.close)
        ui.library.panel.visit(key)
        diagram = MemoMap(ui.library.panel, key)
        self.addCleanup(diagram.close)
        with patch.object(W.QMessageBox, 'information'):
            diagram.complete_links()
        self.assertIn(('excerpt', 1), diagram.cards)
        self.assertEqual(A.edges(self.db)[key][('excerpt',1)][1:], (0, '', False))

    def test_auto_links_keep_manual_relations_and_reject_recycled_ids(self):
        with self.db:
            self.db.execute("INSERT INTO code_cat VALUES(5,'Paths','',NULL)")
            A.connect(self.db, ('code', 1), [self.root], 2, 'detail')
        note = A.analyses(self.db)[0]
        citations = {('code', 1): ('Walking',), ('cat', 5): ('Paths',),
                     ('excerpt', 1): (1, 1, 2, 6, 'Ann', 'walk'), ('code', 2): ('Old name',)}
        linked, stale = M.store(self.app, self.db, note, 'Evidence', citations)
        self.assertEqual(linked, [('cat', 5)])
        self.assertEqual(stale, [('code', 2)])
        graph = A.edges(self.db)[self.root]
        self.assertEqual(graph[('code', 1)][1:], (2, 'detail', True))
        self.assertEqual(graph[('excerpt', 1)][1:], (4, 'night', False))
        self.assertNotIn(('code', 2), graph)
        with self.assertRaises(ValueError):
            M.store(self.app, self.db, note, 'stale', {('code', 2): ('Route',)})
        self.assertNotIn(('code', 2), A.edges(self.db)[self.root])

    def test_failed_link_rolls_back_memo_and_history(self):
        self.db.execute('''CREATE TRIGGER stop_link BEFORE INSERT ON qc_relation
                           BEGIN SELECT RAISE(ABORT,'test'); END''')
        with self.assertRaises(sqlite3.IntegrityError):
            M.store(self.app, self.db, A.analyses(self.db)[0], 'draft', {('code', 1): ('Walking',)})
        self.assertEqual(A.analyses(self.db)[0].text, 'detour')
        self.assertEqual(self.db.execute('SELECT count(*) FROM qc_revision').fetchone()[0], 0)

    def test_pending_selection_does_not_insert_into_another_memo(self):
        app = W.QApplication.instance() or W.QApplication([])
        ui = R.Review(self.app, tab=1)
        self.addCleanup(ui.close)
        pane = ui.library
        pane.panel.visit(self.root)

        def switch():
            dialog = app.activeModalWidget()
            pane.panel.visit(('file', 1))
            dialog.accept()

        C.QTimer.singleShot(0, switch)
        tools.pick_nodes(pane.tools, 'code')
        self.assertEqual(pane.editor.toPlainText(), 'file note')
        self.assertFalse(pane.dirty)
        self.assertEqual(A.analyses(self.db)[0].text, 'detour')
        pane.editor.setReadOnly(True)
        self.assertFalse(pane.tools.isEnabled())
        self.assertTrue(all(not action.isEnabled() for action in pane.tools.formats))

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
