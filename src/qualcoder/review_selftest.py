"""Offline Review bundle checks using only a temporary directory."""
from qualcoder.review_version import TITLE
import builtins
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
        'merge_code_into_code_action', '', 'coded_action', 'rename_action', 'copy', '', 'delete_action']
    main = W.QMainWindow()
    bar = main.menuBar()
    bar.addMenu('Project')
    main.setWindowTitle(TITLE)
    install(main, SimpleNamespace(menubar=bar, horizontalLayout=W.QHBoxLayout()))
    main.resize(1300, 720)
    main.show()
    application.processEvents()
    assert bar.actions()[0].text() == 'Project'
    if hasattr(main, 'review_header'):
        assert main.review_header.title.isVisible()
        assert bar.actionGeometry(bar.actions()[0]).left() >= main.review_header.title.width()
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
    builtins._qc_review_lang = 'zh'
    try:
        assert review.ui_text('刷新') == '刷新'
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
        graph.review_memo_only = W.QCheckBox()
        graph.review_stamp = W.QLabel()
        graph.review_clock = SimpleNamespace(sync=lambda: None)
        graph.scene = W.QGraphicsScene(graph)
        graph.ui = SimpleNamespace(graphicsView=W.QGraphicsView(graph.scene))
        draft = review.OrganiserDraft(graph)
        draft.initialise()
        draft.flush()
        assert draft.read()['changes'][0]['memo'] == '例'
        assert graph.review_catalog[('code', 1)]['name'] == 'A'
        draft.forget()
        assert not draft.path.exists()
        draft.timer.stop()
        graph.deleteLater()
        application.processEvents()
    print(TITLE + ' bundle checks passed')
