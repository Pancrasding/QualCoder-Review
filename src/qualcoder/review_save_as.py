"""Save a complete project folder and switch only after checking the copy."""
import shutil
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

from PyQt6 import QtGui as G, QtWidgets as W
from .review_memos import tr


def install(ui, window):
    action = G.QAction(tr('项目另存为…', 'Save Project As…'), window)
    action.setShortcut(G.QKeySequence('Ctrl+Shift+S'))
    action.triggered.connect(lambda: save_as(window))
    anchor = ui.actionClose_Project
    ui.menuProject.insertAction(anchor, action)
    ui.actionSaveProjectAs = action
    action.setEnabled(anchor.isEnabled())
    anchor.changed.connect(lambda: action.setEnabled(anchor.isEnabled()))


def destination(source, parent, name):
    name = name.strip()
    if name.lower().endswith('.qda'):
        name = name[:-4].strip()
    if not name or name.endswith('.') or any(c in name for c in '<>:"/\\|?*\0'):
        raise ValueError(tr('请填写有效的项目名称。', 'Enter a valid project name.'))
    target = Path(parent).resolve(strict=True) / (name + '.qda')
    if target.is_symlink() or getattr(target, 'is_junction', lambda: False)():
        raise ValueError(tr('请选择实际的项目文件夹。', 'Choose a regular project folder.'))
    source = source.resolve()
    if (source == target or source in target.parents or target in source.parents
            or any(p.suffix.lower() == '.qda' for p in target.parents)
            or (target.exists() and source.samefile(target))):
        raise ValueError(tr('请换一个名称或目录，不能与当前项目重叠。',
                            'Choose another name or location outside project folders.'))
    if target.exists() and not (target / 'data.qda').is_file():
        raise ValueError(tr('目标已存在，且不是项目文件夹。', 'The existing destination is not a project folder.'))
    return target


def validate(db):
    if db.execute('PRAGMA integrity_check').fetchone() != ('ok',):
        raise ValueError(tr('项目完整性检查失败。', 'Project integrity check failed.'))
    row = db.execute('SELECT about FROM project LIMIT 1').fetchone()
    if not row or 'QualCoder' not in str(row[0]):
        raise ValueError(tr('无法识别该项目。', 'Unrecognised project.'))


def revision(target):
    if not target.exists():
        return None
    database = target / 'data.qda'
    stat = database.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def snapshot(app, target, expected=None):
    source = Path(app.project_path).resolve()
    target = destination(source, target.parent, target.name)
    if app.conn.in_transaction:
        raise ValueError(tr('项目正在写入，请稍后再试。', 'Project busy. Try again shortly.'))
    active = Path(app.conn.execute('PRAGMA database_list').fetchone()[2])
    if not active.samefile(source / 'data.qda'):
        raise ValueError(tr('项目已切换，请重试。', 'Project changed. Try again.'))
    backup = None
    with tempfile.TemporaryDirectory(prefix='.qc-save-', dir=target.parent) as temp:
        staged = Path(temp) / 'project'
        def skip_database(folder, names):
            return {'data.qda', 'data.qda-wal', 'data.qda-shm', 'data.qda-journal'} if Path(folder) == source else set()
        shutil.copytree(source, staged, ignore=skip_database, symlinks=True)
        db = sqlite3.connect(staged / 'data.qda')
        try:
            app.conn.backup(db)
            validate(db)
        finally:
            db.close()
        if revision(target) != expected:
            raise ValueError(tr('目标项目已变化，请重新选择。', 'Destination changed. Choose it again.'))
        if expected is not None:
            if any(target.glob('data.qda-*')):
                raise ValueError(tr('请先关闭目标项目。', 'Close the destination project first.'))
            old = sqlite3.connect((target / 'data.qda').as_uri() + '?mode=ro', uri=True)
            try:
                validate(old)
            finally:
                old.close()
            stamp = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
            backup = target.with_name(target.stem + '-before-' + stamp + '.qda')
            target.rename(backup)
        try:
            staged.rename(target)
        except OSError:
            if backup and not target.exists():
                backup.rename(target)
            raise
    return backup


def save_as(window):
    app = window.app
    if not app.project_path or app.conn is None:
        return
    source = Path(app.project_path)
    dlg = W.QDialog(window)
    dlg.setWindowTitle(tr('项目另存为', 'Save Project As'))
    dlg.setMinimumWidth(460)
    layout = W.QVBoxLayout(dlg)
    layout.addWidget(W.QLabel(tr('项目名称', 'Project name')))
    name = W.QLineEdit(source.stem)
    name.selectAll()
    layout.addWidget(name)
    row = W.QHBoxLayout()
    folder = W.QLineEdit(str(source.parent))
    folder.setReadOnly(True)
    folder.setCursorPosition(len(folder.text()))
    row.addWidget(folder)
    choose = W.QPushButton(tr('选择目录…', 'Browse…'))
    choose.setAutoDefault(False)
    row.addWidget(choose)
    layout.addLayout(row)

    def browse():
        directory = W.QFileDialog.getExistingDirectory(dlg, choose.text(), folder.text())
        if directory:
            folder.setText(directory)
    choose.clicked.connect(browse)
    hint = W.QLabel(tr('保存后切换到新项目，原项目保留。外部链接文件仍指向原位置。',
                       'Switch to the new project after saving. The original is kept. External files remain linked.'))
    hint.setWordWrap(True)
    layout.addWidget(hint)
    flags = W.QDialogButtonBox.StandardButton
    buttons = W.QDialogButtonBox(flags.Save | flags.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    layout.addWidget(buttons)
    while dlg.exec():
        try:
            if app.conn is None or Path(app.project_path) != source:
                W.QMessageBox.warning(window, dlg.windowTitle(), tr('项目已切换，请重新打开另存为。', 'The project changed. Reopen Save As.'))
                return
            target = destination(source, folder.text(), name.text())
            expected = revision(target)
            if expected is not None:
                yes, no = W.QMessageBox.StandardButton.Yes, W.QMessageBox.StandardButton.No
                prompt = tr('将先把旧项目改名备份，再用当前项目替换它。请确认目标项目已关闭。继续吗？',
                            'The existing project will be renamed as a backup before replacement. Close it first. Continue?')
                if W.QMessageBox.question(dlg, dlg.windowTitle(), f'{target}\n\n{prompt}', yes | no, no) != yes:
                    continue
            from .research import FilePad
            for w in W.QApplication.allWidgets():
                if isinstance(w, FilePad) and w.conn is app.conn and not w.flush(True):
                    return
                draft = getattr(w, 'review_draft', None)
                if draft and getattr(w, 'app', None) is app and w.has_unsaved_changes():
                    draft.flush()
                    W.QMessageBox.information(window, dlg.windowTitle(), tr(
                        '整理图有未提交的修改。请先点「保存整理」，再另存为。原项目未切换。',
                        'Apply pending diagram changes before saving as a new project. The current project remains open.'))
                    return
            backup = snapshot(app, target, expected)
        except (ValueError, OSError, sqlite3.Error) as exc:
            W.QMessageBox.warning(window, dlg.windowTitle(), str(exc))
            continue
        if backup:
            window.ui.textEdit.append(tr('已备份原目标项目　', 'Previous destination saved at ') + str(backup))
        window.open_project(target.as_posix())
        if Path(app.project_path).resolve() != target:
            W.QMessageBox.information(window, dlg.windowTitle(), tr(
                '副本已保存，尚未切换到新项目。', 'Copy saved. The new project is not open.') + '\n' + str(target))
        return
