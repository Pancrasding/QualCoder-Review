import builtins
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile
from xml.etree import ElementTree

from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from qualcoder import research as R, review_memos as M, review_note_tools as T


class NoteTests(unittest.TestCase):
    def setUp(self):
        self.qt = W.QApplication.instance() or W.QApplication([])
        self.db = sqlite3.connect(':memory:')
        self.db.executescript("""
            CREATE TABLE project(memo);
            INSERT INTO project VALUES(NULL);
            CREATE TABLE source(id INTEGER PRIMARY KEY, name TEXT, memo TEXT);
            INSERT INTO source VALUES(1,'Lin','file'),(2,'Zhou','second');
            CREATE TABLE code_cat(catid INTEGER PRIMARY KEY,name TEXT,supercatid INTEGER,memo TEXT);
            INSERT INTO code_cat VALUES(5,'Places',NULL,'河边');
            CREATE TABLE code_name(cid INTEGER PRIMARY KEY,name TEXT,catid INTEGER,supercid INTEGER,memo TEXT);
            INSERT INTO code_name VALUES(5,'River',5,NULL,'flow');
        """)
        self.app = SimpleNamespace(conn=self.db,settings={'codername':'A'})
        self.pad = R.FilePad(self.app,True)
        self.addCleanup(self.db.close)
        self.addCleanup(self.pad.close)

    def test_project_is_independent_and_summary_refreshes(self):
        self.assertTrue(self.pad.editor.isEnabled())
        self.assertEqual(self.pad.editor.toPlainText(),'')
        file = R.FilePad(self.app)
        file.open_file(1)
        file.editor.setPlainText('edit')
        file.open_file(2)
        self.assertEqual(file.editor.toPlainText(),'second')
        self.pad.editor.setPlainText('研究\n#####\n笔记')
        self.assertTrue(self.pad.flush())
        self.assertEqual(self.db.execute('select memo from project').fetchone()[0],'研究\n#####\n笔记')
        self.assertEqual(self.db.execute('select memo from source where id=1').fetchone()[0],'edit')
        n = M.Note(('project',1),'Project','Project','研究\n#####\n笔记')
        M.store(self.app,self.db,n,'revised')
        M.sync_views(self.app,n,'revised')
        self.assertEqual(self.pad.editor.toPlainText(),'revised')
        file.close()

    def test_conflict_does_not_replace_text(self):
        self.pad.editor.setPlainText('current')
        with self.db:
            self.db.execute("UPDATE project SET memo='concurrent'")
        self.assertFalse(self.pad.flush())
        self.assertEqual(self.db.execute('SELECT memo FROM project').fetchone()[0],'concurrent')
        self.assertEqual(self.pad.editor.toPlainText(),'current')
        with patch.object(R,'confirm',return_value=True):
            self.pad.reload_note()
        self.assertEqual(self.pad.editor.toPlainText(),'concurrent')

    def test_pick_insert_format_undo(self):
        with patch.object(builtins,'_qc_review_lang','zh',create=True):
            def choose():
                dialog = self.qt.activeModalWidget()
                dialog.findChild(W.QLineEdit).setText('河边')
                dialog.accept()
            C.QTimer.singleShot(0,choose)
            T.pick_nodes(self.pad.tools,'cat')
            self.assertEqual(self.pad.editor.toPlainText(),'【分类 #5 · Places】')
        editor = self.pad.editor
        editor.setPlainText('绿地 🌳')
        editor.selectAll()
        T.format_text(editor,'**')
        self.assertEqual(editor.toPlainText(),'**绿地 🌳**')
        editor.undo()
        self.assertEqual(editor.toPlainText(),'绿地 🌳')
        editor.selectAll()
        T.insert(editor,'reference')
        self.assertEqual(editor.toPlainText(),'reference')

    def test_exports(self):
        with tempfile.TemporaryDirectory() as folder:
            for ext in ['md','txt','docx']:
                path = Path(folder)/('memo.'+ext)
                self.pad.editor.setPlainText('# 标题\n**River** & <u>notes</u>\n#####\n个人笔记')
                with patch.object(W.QFileDialog,'getSaveFileName',return_value=(str(path),ext)):
                    self.pad.export()
                if ext == 'docx':
                    with ZipFile(path) as z:
                        doc = ElementTree.fromstring(z.read('word/document.xml'))
                        self.assertIn('River & notes',''.join(doc.itertext()))
                        self.assertIn('个人笔记',''.join(doc.itertext()))
                else:
                    self.assertIn(self.pad.editor.toPlainText(),path.read_text('utf-8-sig'))
