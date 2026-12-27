"""Offline Review bundle checks using only a temporary directory."""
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
    assert QtCore.QTranslator().load(app.get_language_file_path('zh', 'qm'))
    with open(app.get_language_file_path('zh', 'mo'), 'rb') as handle:
        assert gettext.GNUTranslations(handle).gettext('Cancel') == '取消'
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
    print('Review 17 bundle checks passed')
