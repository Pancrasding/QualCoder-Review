"""Shared insertion tools for notebooks, the memo browser and the analysis map."""
from datetime import datetime
import re

from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W

from . import research as R
from .review_memos import tr


# Keep the citation readable in the native memo dialog and plain-text exports.
CITATION = re.compile(r'【(编码|分类|Code|Category) #(\d+) · (.*?)】')


def citation(kind, item, name):
    label = tr('编码', 'Code') if kind == 'code' else tr('分类', 'Category')
    return f'【{label} #{item} · {name}】'


def insert(editor, text, block=False):
    cursor = editor.textCursor()
    cursor.beginEditBlock()
    try:
        if cursor.hasSelection():
            cursor.removeSelectedText()
        if block:
            text = ('\n' if cursor.positionInBlock() else '') + text + '\n'
        cursor.insertText(text)
    finally:
        cursor.endEditBlock()
    editor.setTextCursor(cursor)
    editor.setFocus()


def format_text(editor, style):
    cursor = editor.textCursor()
    cursor.beginEditBlock()
    try:
        if style in ('**', '*', '<u>'):
            end = '</u>' if style == '<u>' else style
            text = cursor.selectedText().replace('\u2029', '\n')
            cursor.insertText(style + text + end)
            cursor.setPosition(cursor.position() - len(end))
            if text:
                cursor.setPosition(cursor.position() - R.units(text), G.QTextCursor.MoveMode.KeepAnchor)
        else:
            start, end = cursor.selectionStart(), cursor.selectionEnd()
            cursor.setPosition(start)
            cursor.movePosition(G.QTextCursor.MoveOperation.StartOfBlock)
            first = cursor.position()
            cursor.setPosition(max(start, end - 1), G.QTextCursor.MoveMode.KeepAnchor)
            cursor.movePosition(G.QTextCursor.MoveOperation.EndOfBlock, G.QTextCursor.MoveMode.KeepAnchor)
            lines = cursor.selectedText().split('\u2029')
            prefixes = [f'{i+1}. ' if style == '1. ' else style for i in range(len(lines))]
            remove = all(line.startswith(prefix) for prefix,line in zip(prefixes,lines))
            cursor.insertText('\n'.join(line[len(prefix):] if remove else prefix+line
                                        for prefix,line in zip(prefixes,lines)))
            if start != end:
                cursor.setPosition(first, G.QTextCursor.MoveMode.KeepAnchor)
    finally:
        cursor.endEditBlock()
    editor.setTextCursor(cursor)
    editor.setFocus()


def pick_nodes(pad, kind):
    db = pad.conn
    nodes = {('cat', row['catid']): row for row in R.rows(db, 'SELECT * FROM code_cat')}
    if kind == 'code':
        nodes.update({('code', row['cid']): row for row in R.all_codes(pad.app)})
    options = sorted(((R.name_path(nodes,key), key) for key in nodes if key[0] == kind),
                     key=lambda pair:pair[0].casefold())
    if not options:
        W.QMessageBox.information(pad, 'Memo', tr('还没有已保存的条目。','No saved items yet.'))
        return
    dialog = W.QDialog(pad)
    dialog.setWindowTitle(tr('插入编码','Insert codes') if kind == 'code' else tr('插入分类','Insert categories'))
    dialog.resize(640,480)
    layout = W.QVBoxLayout(dialog)
    search = W.QLineEdit()
    search.setClearButtonEnabled(True)
    search.setPlaceholderText(tr('搜索名称、层级或 Memo，可多选','Find names, paths or memos · multiple selection'))
    layout.addWidget(search)
    items = W.QListWidget()
    items.setSelectionMode(W.QAbstractItemView.SelectionMode.ExtendedSelection)
    items.setWordWrap(True)
    layout.addWidget(items)
    terms = []
    for path,key in options:
        body = nodes[key]['memo'] or ''
        terms.append((path+' '+body).casefold())
        row = W.QListWidgetItem(path)
        row.setToolTip(R.escape(path+'\n'+body))
        items.addItem(row)
    buttons = W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok | W.QDialogButtonBox.StandardButton.Cancel)
    ok = buttons.button(W.QDialogButtonBox.StandardButton.Ok)
    ok.setText(tr('插入','Insert'))
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    items.itemDoubleClicked.connect(dialog.accept)
    layout.addWidget(buttons)
    def selected():
        return sorted(items.row(it) for it in items.selectedItems() if not it.isHidden())
    def update(query):
        first = -1
        query = query.strip().casefold()
        for i, term in enumerate(terms):
            hide = query not in term
            items.setRowHidden(i,hide)
            if first < 0 and not hide:
                first = i
        items.setCurrentRow(first)
        ok.setEnabled(first >= 0)
    search.textChanged.connect(update)
    items.itemSelectionChanged.connect(lambda:ok.setEnabled(bool(selected())))
    update('')
    search.setFocus()
    if pad.choose(dialog) and selected():
        keys = [options[i][1] for i in selected()]
        labels = []
        for key in keys:
            name = nodes[key]['name']
            label = citation(kind, key[1], name)
            labels.append(label)
            pad.track_citation(key, label, (name,))
        insert(pad.editor, tr('、', ', ').join(labels))
        pad.state.setText(tr('Ctrl + 单击引用查看原文','Ctrl+click a citation to browse excerpts'))


def select_material(pad, reference=False, target=None):
    from .memo import DialogSelectQuote, DialogSelectReference
    kind, key = target or pad.material_scope()
    if reference:
        dialog = DialogSelectReference(pad.app,kind,key)
        if not dialog.all_refs:
            W.QMessageBox.information(pad,'Memo',tr('当前项目还没有导入参考文献。','No references have been imported.'))
            return
        title = tr('插入参考文献','Insert reference')
    else:
        dialog = DialogSelectQuote(pad.app, kind, key, visible_text_only=pad.is_analysis())
        if not dialog.quotes:
            W.QMessageBox.information(pad,'Memo',tr('此范围没有已编码的片段。','No coded passages in this scope.'))
            return
        title = tr('插入已编码片段','Insert coded excerpts')
    dialog.setWindowTitle(title)
    dialog.ui.lineEdit_filter.setToolTip(tr('按关键词筛选，双击插入','Filter by keyword and double-click to insert'))
    dialog.ui.lineEdit_filter.setPlaceholderText(tr('输入关键词筛选，可多选','Search · multiple selection'))
    dialog.ui.lineEdit_filter.setFocus()
    if pad.choose(dialog):
        records = dialog.rows if reference else dialog.quotes
        table = dialog.ui.tableWidget
        indexes = sorted({i.row() for i in table.selectedIndexes() if not table.isRowHidden(i.row())})
        if indexes:
            selected = [records[i] for i in indexes]
            for row in selected:
                if row.get('type') == 'text':
                    # Track the source line even when the quotation itself is shortened.
                    attribution = row['insert'].rsplit('\n', 1)[-1]
                    pad.track_citation(('excerpt', row['ctid']), attribution, row['identity'])
            insert(pad.editor, '\n\n'.join(row['insert'] for row in selected), block=True)


def open_citation(pad, point):
    cursor = pad.editor.cursorForPosition(point)
    line, offset = cursor.block().text(), cursor.positionInBlock()
    for match in CITATION.finditer(line):
        if not R.units(line[:match.start()]) <= offset < R.units(line[:match.end()]):
            continue
        code = match[1] in ('编码','Code')
        item = int(match[2])
        sql = 'SELECT name FROM code_name WHERE cid=?' if code else 'SELECT name FROM code_cat WHERE catid=?'
        row = pad.conn.execute(sql,(item,)).fetchone()
        if not row or row[0] != match[3]:
            pad.state.setText(tr('引用已改名或删除，请重新插入。','Renamed or deleted. Insert the citation again.'))
            return True
        cursor.setPosition(cursor.block().position() + R.units(line[:match.end()]))
        pad.editor.setTextCursor(cursor)
        select_material(pad,target=('code' if code else 'category',item))
        return True
    return False


class NoteToolbar(W.QToolBar):
    """Bind one toolbar to an editor and update its scope as the selected memo changes."""

    def __init__(self, parent, app, editor, state):
        super().__init__(parent)
        self.app = app
        self.conn = app.conn
        self.editor = editor
        self.state = state
        self.key = None
        self.pending = {}
        self.setMovable(False)
        self.setIconSize(C.QSize(16, 16))
        self.setSizePolicy(W.QSizePolicy.Policy.Ignored, W.QSizePolicy.Policy.Fixed)
        self.setStyleSheet('QToolButton {padding: 3px 4px;}')
        self.add_tool(tr('编码', 'Code'), lambda: pick_nodes(self, 'code'),
                      tr('引用已保存的编码', 'Cite saved codes'))
        self.add_tool(tr('分类', 'Category'), lambda: pick_nodes(self, 'cat'),
                      tr('引用已保存的分类', 'Cite saved categories'))
        self.add_tool(tr('摘录', 'Quote'), lambda: select_material(self),
                      tr('插入已编码片段及出处', 'Insert coded excerpts with sources'))
        self.add_tool(tr('文献', 'Ref'), lambda: select_material(self, True),
                      tr('插入项目参考文献', 'Insert bibliographic references'))
        self.add_tool(tr('日期', 'Date'), lambda: insert(editor, datetime.now().strftime('%Y-%m-%d %H:%M'), True),
                      tr('插入当前日期和时间', 'Insert date and time'))
        self.add_format_menu()
        editor.setToolTip(tr('Ctrl + 单击编码或分类引用，查看并插入对应摘录。',
                             'Ctrl+click a code or category citation to browse and insert excerpts.'))
        editor.viewport().installEventFilter(self)
        editor.installEventFilter(self)
        self.set_note(None)

    def add_tool(self, title, fn, tip):
        action = self.addAction(title)
        action.setToolTip(tip)
        action.triggered.connect(lambda checked=False: R.safe(self, fn))

    def add_format_menu(self):
        button = W.QToolButton(self)
        button.setText('Aa')
        button.setToolTip(tr('文字格式（Markdown）', 'Formatting (Markdown)'))
        button.setPopupMode(W.QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = W.QMenu(button)
        self.formats = []
        for name, style, shortcut in [
                (tr('一级标题', 'Heading 1'), '# ', None), (tr('二级标题', 'Heading 2'), '## ', None),
                (tr('加粗', 'Bold'), '**', 'Ctrl+B'), (tr('斜体', 'Italic'), '*', 'Ctrl+I'),
                (tr('下划线', 'Underline'), '<u>', 'Ctrl+U'), (tr('项目符号', 'Bullets'), '- ', None),
                (tr('编号列表', 'Numbered list'), '1. ', None)]:
            action = menu.addAction(name)
            self.formats.append(action)
            action.triggered.connect(lambda checked=False, s=style: format_text(self.editor, s))
            if shortcut:
                action.setShortcut(G.QKeySequence(shortcut))
                action.setShortcutContext(C.Qt.ShortcutContext.WidgetShortcut)
                self.editor.addAction(action)
        self.separator = menu.addSeparator()
        self.marker = menu.addAction(tr('插入个人笔记分隔线 #####', 'Insert private note marker #####'),
                                     lambda: insert(self.editor, '#####', True))
        button.setMenu(menu)
        self.addWidget(button)

    def is_analysis(self):
        return bool(self.key and self.key[0] == 'analysis')

    def track_citation(self, key, marker, identity):
        if self.is_analysis():
            self.pending[key] = (marker, identity)

    def new_citations(self, previous, current):
        # Use the actual picker IDs. Plain text may contain namesakes or quoted citations.
        return {key: identity for key, (marker, identity) in self.pending.items()
                if current.count(marker) > previous.count(marker)}

    def set_note(self, key):
        if self.key != key:
            self.pending.clear()
        self.key = key
        project = bool(key and key[0] == 'project')
        self.marker.setVisible(project)
        self.separator.setVisible(project)
        enabled = key is not None and not self.editor.isReadOnly()
        self.setEnabled(enabled)
        # Formatting shortcuts are also installed directly on the editor.
        for action in self.formats:
            action.setEnabled(enabled)

    def material_scope(self):
        kind, item = self.key
        if kind in ('file', 'case'):
            return kind, item
        return 'project', None

    def choose(self, dialog):
        # A pending search can switch the current memo during the modal event loop.
        key = self.key
        revision = self.editor.document().revision()
        if not dialog.exec():
            return False
        if (key != self.key or revision != self.editor.document().revision()
                or self.app.conn is not self.conn or not self.isEnabled()):
            self.state.setText(tr('编辑内容已切换，请重新选择引用。',
                                  'The editor changed. Select the citation again.'))
            return False
        return True

    def eventFilter(self, obj, event):
        if obj is self.editor and event.type() == C.QEvent.Type.ReadOnlyChange:
            self.set_note(self.key)
        if (event.type() == C.QEvent.Type.MouseButtonPress and self.isEnabled()
                and obj is self.editor.viewport() and event.button() == C.Qt.MouseButton.LeftButton
                and event.modifiers() & C.Qt.KeyboardModifier.ControlModifier):
            return bool(R.safe(self, lambda: open_citation(self, event.position().toPoint())))
        return super().eventFilter(obj, event)


def word_paragraph(line):
    """Render the toolbar's simple Markdown in a Word paragraph, escaping user text."""
    def run(value, props=''):
        value = R.escape(''.join(c for c in value if c=='\t' or ord(c)>=32), quote=False)
        value = value.replace('\t','</w:t><w:tab/><w:t xml:space="preserve">')
        return f'<w:r><w:rPr>{props}</w:rPr><w:t xml:space="preserve">{value}</w:t></w:r>'
    heading = re.match(r'^(#{1,2}) (.*)$', line)
    if heading:
        size = 28 if len(heading[1]) == 1 else 25
        return '<w:p>'+run(heading[2],f'<w:b/><w:sz w:val="{size}"/>')+'</w:p>'
    if line.startswith('- '):
        line = '• '+line[2:]
    result = []
    start = 0
    for match in re.finditer(r'\*\*([^*]+)\*\*|(?<!\*)\*([^*]+)\*(?!\*)|<u>(.+?)</u>',line):
        result.append(run(line[start:match.start()]))
        props = ('<w:b/>','<w:i/>','<w:u w:val="single"/>')[match.lastindex-1]
        result.append(run(match[match.lastindex],props))
        start = match.end()
    return '<w:p>'+''.join(result)+run(line[start:])+'</w:p>'
