"""Offline Review bundle checks using only a temporary directory."""
from qualcoder.review_version import TITLE
import builtins
import sqlite3
import gettext
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory

from PyQt6 import QtCore, QtWidgets as W


def verify():
    from qualcoder import research as review
    from qualcoder.app import App
    from qualcoder.review_organiser import CodeOrganiser
    from qualcoder.code_organiser import CodeOrganiser as FullOrganiser
    application = W.QApplication.instance() or W.QApplication([])
    assert FullOrganiser is not CodeOrganiser
    app = App.__new__(App)
    assert app.get_initial_language_code() == 'en'
    assert [k for k, _ in app.get_builtin_language_labels()] == ['en', 'zh']
    qt_labels = QtCore.QTranslator()
    assert qt_labels.load(app.get_language_file_path('zh', 'qm'))
    assert qt_labels.translate('MainWindow', 'Action Log') == '日志'
    assert qt_labels.translate('MainWindow', 'AI') == 'AI'
    assert qt_labels.translate('MainWindow', 'Code organiser') == '编码整理图'
    with open(app.get_language_file_path('zh', 'mo'), 'rb') as handle:
        labels = gettext.GNUTranslations(handle)
        assert labels.gettext('Latest Release: ').strip() == '最新版本：'
        assert labels.gettext('Newer release available: ').strip() == '发现新版本：'
        assert labels.gettext('Exit') == '退出'
        assert labels.gettext('Are you sure you want to quit?') == '确定要退出 QualCoder Review 吗？'
        assert labels.gettext('Cancel') == '取消'
        assert labels.gettext('AI: Ready') == 'AI 就绪'
        assert labels.gettext('AI: Checked all documents, memory is up to date.') == 'AI 已检查全部文件，索引已是最新。'
    from qualcoder.review_chrome import install
    menu = W.QMenu()
    actions = {key: menu.addAction(key) for key in (
        'delete_action', 'rename_action', 'merge_code_into_code_action', 'coded_action',
        'link_code_to_category_action', 'local_merge', 'case_action', 'add_sub_code_action')}
    actions['case_action'].setVisible(False)
    copy = menu.addAction('copy')
    copy.setProperty('review_copy', True)
    review.order_node_menu(menu, actions)
    assert [a.text() for a in menu.actions()] == [
        'link_code_to_category_action', 'add_sub_code_action', '', 'local_merge',
        'merge_code_into_code_action', '', 'coded_action', review.memos_ui.tr('复制名称到剪贴板','Copy name to clipboard'), 'rename_action', '', 'delete_action']
    main = W.QMainWindow()
    bar = main.menuBar()
    bar.addMenu('Project')
    from .review_save_as import install as install_save_as
    project_menu = bar.actions()[0].menu()
    project_ui = SimpleNamespace(menuProject=project_menu, actionClose_Project=project_menu.addAction("Close"))
    install_save_as(project_ui, main)
    assert project_menu.actions()[0] == project_ui.actionSaveProjectAs
    project_ui.actionClose_Project.setEnabled(False)
    assert not project_ui.actionSaveProjectAs.isEnabled()
    project_ui.actionClose_Project.setEnabled(True)
    assert project_ui.actionSaveProjectAs.isEnabled()
    main.setWindowTitle(TITLE)
    install(main, SimpleNamespace(menubar=bar, horizontalLayout=W.QHBoxLayout()))
    main.resize(1300, 720)
    main.show()
    application.processEvents()
    assert bar.actions()[0].text() == 'Project'
    if hasattr(main, 'review_header'):
        assert main.review_header.title.isVisible()
        assert bar.actionGeometry(bar.actions()[0]).left() >= main.review_header.title.width()
        main.setWindowTitle(TITLE + ' · 示例访谈.qda')
        application.processEvents()
        assert main.review_header.project.text() == '示例访谈.qda'
        row = bar.actionGeometry(bar.actions()[0]).center().y()
        assert abs(main.review_header.title.geometry().center().y() - row) <= 1
        assert abs(main.review_header.project.geometry().center().y() - row) <= 1
        assert abs(main.review_header.project.geometry().center().x() - bar.width() // 2) <= 2
        main.resize(2300, 800)
        main.setWindowTitle(TITLE + ' · ' + 'Long title ' * 15)
        application.processEvents()
        assert main.review_header.title.geometry().right() < bar.actionGeometry(bar.actions()[0]).left()
        main.review_header.max_button.click()
        application.processEvents()
        assert main.isMaximized()
        assert main.review_header.max_button.symbol == 'restore'
        main.review_header.max_button.click()
        application.processEvents()
        assert not main.isMaximized()
        assert main.review_header.max_button.symbol == 'maximize'
    main.close()
    assert review.ui_text('刷新') == 'Refresh'
    assert review.ui_text('移到/更换分类…') == 'Move to or change category…'
    host = W.QWidget()
    db = sqlite3.connect(':memory:')
    host.app = SimpleNamespace(conn=db)
    db.executescript('''
        CREATE TABLE code_cat(catid, name, supercatid);
        CREATE TABLE code_name(cid, name, supercid, catid);
        INSERT INTO code_name VALUES(1, 'Demo', NULL, NULL);
        CREATE TABLE code_text(ctid INTEGER PRIMARY KEY, cid, memo);
        INSERT INTO code_text VALUES(1, 1, '测试');
    ''')
    for kind in ('code', 'cat'):
        editor = review.NamePrompt(host, kind, [])
        editor.show()
        application.processEvents()
        height = editor.height()
        for _cycle in range(12):
            for name in ('River', 'River ', 'River', ''):
                editor.lineEdit.setText(name)
        application.processEvents()
        assert editor.height() == height
        editor.reject()
    for cid in (1, -1):
        prompt = review.NamePrompt(host, 'code', [], clone=dict(cid=cid, name='Demo'))
        assert prompt.refs.isChecked() == prompt.refs.isEnabled() == (cid > 0)
        if cid > 0:
            review.copy_markings(db, cid, 2, prompt.refs.isChecked())
            prompt.refs.click()
            review.copy_markings(db, cid, 3, prompt.refs.isChecked())
            assert db.execute('SELECT cid, memo FROM code_text ORDER BY cid').fetchall() == [(1, '测试'), (2, '测试')]
        prompt.reject()
    from . import review_analysis as analysis
    from .review_map import MemoMap
    assert issubclass(MemoMap, W.QDialog)
    with db:
        key = analysis.create(db, 'Example', 0, 'Demo', ('excerpt', 1))
        assert ('excerpt', 1) in analysis.edges(db)[key]
        db.execute("UPDATE qc_analysis SET memo='example'")
        assert db.execute('SELECT count(*) FROM qc_revision').fetchone()[0] == 1
        db.execute('DELETE FROM code_text WHERE ctid=1')
        assert not analysis.edges(db)[key]
    db.close()
    builtins._qc_review_lang = 'zh'
    try:
        assert review.ui_text('刷新') == '刷新'
        from . import review_note_tools as tools
        from .memo import DialogSelectReference
        previous = getattr(builtins, '_', None)
        builtins._ = labels.gettext
        example = sqlite3.connect(':memory:')
        try:
            example.executescript('''
                CREATE TABLE source(id INTEGER PRIMARY KEY, name, memo, risid);
                INSERT INTO source VALUES(1,'Walks','Example',1);
                CREATE TABLE project(memo);
                INSERT INTO project VALUES(NULL);
                CREATE TABLE ris(risid,tag,longtag,value);
                INSERT INTO ris VALUES(1,'TI','Title','Walking routes');
            ''')
            demo = SimpleNamespace(conn=example,settings={'fontsize':10,'font':'Arial','codername':'Test'})
            editor = review.FilePad(demo,project=True)
            def select_reference():
                dialog = application.activeModalWidget()
                if isinstance(dialog, DialogSelectReference):
                    dialog.ui.tableWidget.selectRow(0)
                    dialog.accept()
                elif dialog:
                    dialog.reject()

            QtCore.QTimer.singleShot(0, select_reference)
            tools.select_material(editor.tools, reference=True)
            assert editor.flush()
            body = example.execute('SELECT memo FROM project').fetchone()[0]
            assert 'Walking routes' in body and '参考文献' in body
            assert example.execute('SELECT memo FROM source').fetchone()[0] == 'Example'
            editor.close()
        finally:
            example.close()
            if previous is None:
                del builtins._
            else:
                builtins._ = previous
    finally:
        builtins._qc_review_lang = 'en'
    with TemporaryDirectory() as folder:
        graph = W.QWidget()
        graph.app = SimpleNamespace(settings={}, project_path=str(Path(folder) / 'Demo.qda'), confighome=folder)
        graph.review_last_key = ('demo', 1)
        graph.review_catalog = {('code', 1): dict(cid=1, name='A')}
        graph.review_model = [dict(cid=1, original_cid=1, name='B', memo='例')]
        graph.has_unsaved_changes = lambda: True
        graph.review_scope = None
        graph.review_filter = W.QComboBox()
        graph.review_order = W.QComboBox()
        graph.review_star_only = W.QCheckBox()
        graph.review_memo_only = review.memos_ui.memo_filter()
        graph.review_memo_only.setCurrentIndex(3)
        graph.review_stamp = W.QLabel()
        graph.review_clock = SimpleNamespace(sync=lambda: None)
        graph.scene = W.QGraphicsScene(graph)
        graph.ui = SimpleNamespace(graphicsView=W.QGraphicsView(graph.scene))
        draft = review.OrganiserDraft(graph)
        draft.initialise()
        draft.flush()
        assert draft.read()['changes'][0]['memo'] == '例'
        assert draft.read()['memo_mode'] == 3
        assert graph.review_catalog[('code', 1)]['name'] == 'A'
        draft.forget()
        assert not draft.path.exists()
        draft.timer.stop()
        graph.deleteLater()
        application.processEvents()
    print(TITLE + ' bundle checks passed')
