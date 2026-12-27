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
        assert labels.gettext('Cancel') == '取消'
        assert labels.gettext('AI: Ready') == 'AI 就绪'
        assert labels.gettext('AI: Checked all documents, memory is up to date.') == 'AI 已检查全部文件，索引已是最新。'
    from qualcoder.review_chrome import install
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
        main.review_header.max_button.click()
        application.processEvents()
        assert not main.isMaximized()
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
