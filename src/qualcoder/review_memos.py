"""Memo browser shared by Coding and both organiser views."""
from dataclasses import dataclass
from collections import defaultdict
import builtins
import logging

from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W, sip
from . import research as R
from . import review_analysis as A


def tr(zh, en):
    return zh if getattr(builtins, '_qc_review_lang', 'en') == 'zh' else en


# Identity of the object carrying a memo. Neither its name nor its text is a key.
TABLES = {
    'analysis': ('qc_analysis', 'id', 'memo'),
    'code': ('code_name', 'cid', 'memo'), 'cat': ('code_cat', 'catid', 'memo'),
    'excerpt': ('code_text', 'ctid', 'memo'), 'file': ('source', 'id', 'memo'),
    'case': ('cases', 'caseid', 'memo'), 'annotation': ('annotation', 'anid', 'memo'),
    'project': ('project', 'rowid', 'memo'), 'journal': ('journal', 'jid', 'jentry'),
}


@dataclass
class Note:
    key: tuple
    kind: str
    name: str
    text: str
    node: tuple = None
    ref: dict = None
    owner: str = None
    draft: dict = None
    stage: int = None

    def matches(self, query):
        return query in ' '.join((self.name, self.text, self.ref['seltext'] or '' if self.ref else '')).casefold()


def flagged(db, coder):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='qc_review_memo_star'").fetchone():
        return set()
    return set(map(tuple, db.execute('SELECT kind, item FROM qc_review_memo_star WHERE coder=?', (coder,))))


def transact(app, conn, fn):
    if app.conn is not conn or conn.in_transaction:
        raise ValueError(R.ui_text('项目已切换，未保存。'))
    with conn:
        conn.execute('BEGIN IMMEDIATE')
        result = fn(conn)
    app.delete_backup = False
    return result


def toggle_star(app, conn, key, coder, on):
    kind, item = key
    table, pk, column = TABLES[kind]
    def save(db):
        db.execute("""CREATE TABLE IF NOT EXISTS qc_review_memo_star
            (kind TEXT, item INTEGER, coder TEXT, PRIMARY KEY(kind,item,coder))""")
        if on:
            if not db.execute(f"SELECT 1 FROM {table} WHERE {pk}=? AND trim({column})<>''", (item,)).fetchone():
                raise ValueError(R.ui_text('编码或 Memo 已发生变化，未覆盖已有内容。'))
            # SQLite can reuse integer primary keys after an item is deleted.
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS qc_memo_drop_{kind} AFTER DELETE ON {table}
                BEGIN DELETE FROM qc_review_memo_star WHERE kind='{kind}' AND item=OLD.{pk}; END""")
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS qc_memo_clear_{kind} AFTER UPDATE OF {column} ON {table}
                WHEN trim(coalesce(NEW.{column},''))=''
                BEGIN DELETE FROM qc_review_memo_star WHERE kind='{kind}' AND item=OLD.{pk}; END""")
            db.execute('INSERT OR IGNORE INTO qc_review_memo_star VALUES (?,?,?)', (kind, item, coder))
        else:
            db.execute('DELETE FROM qc_review_memo_star WHERE kind=? AND item=? AND coder=?', (kind, item, coder))
    transact(app, conn, save)


def store(app, conn, note, value, citations=None):
    if note.owner is not None and note.owner != app.settings['codername']:
        raise ValueError(R.ui_text('只能修改自己标记的片段。'))
    if note.draft is not None:
        if (note.draft.get('memo') or '') != note.text or app.conn is not conn:
            raise ValueError(R.ui_text('新编码或 Memo 已发生变化，未覆盖。'))
        note.draft['memo'] = value
        return [], []
    kind, item = note.key
    table, pk, column = TABLES[kind]
    def save(db):
        A.ensure(db)
        sql = f"UPDATE {table} SET {column}=? WHERE {pk}=? AND coalesce({column},'')=?"
        args = [value, item, note.text]
        if note.ref:
            for field in ('cid', 'fid', 'owner', 'pos0', 'pos1', 'seltext'):
                sql += f' AND {field} IS ?'
                args.append(note.ref[field])
        elif note.owner is not None:
            sql += ' AND owner IS ?'
            args.append(note.owner)
        if db.execute(sql, args).rowcount != 1:
            raise ValueError(R.ui_text('编码或 Memo 已发生变化，未覆盖已有内容。'))
        if kind == 'analysis' and citations:
            return A.link_citations(db, note.key, citations)
        return [], []
    return transact(app, conn, save)


def sync_views(app, note, value):
    """Advance memo baselines without loading/rearranging the graph or writing pending moves."""
    kind, i = note.key
    if kind == 'project':
        R.refresh_project(app)
        return
    if kind == 'analysis':
        return
    if kind == 'file':
        R.note_sync(app, i, value, None)
        return
    views = [w for w in W.QApplication.allWidgets() if getattr(w, 'app', None) is app]
    for g in views:
        if not getattr(g, 'review_graph', False) or not hasattr(g, 'review_model'):
            continue
        if kind not in ('code', 'cat', 'excerpt'):
            continue
        ix = g.review_ix
        if kind == 'excerpt':
            if ix:
                for ref in ix.refs:
                    if ref['ctid'] == i:
                        ref['memo'] = value
            if g.review_scope and i not in g.review_ctids.get(note.node[1], ()):
                continue
            notes = defaultdict(list)
            for cid, records in excerpts(g).items():
                notes[cid] = [(r['fid'], r['filename'], r['pos0'], r['memo'], r['owner']) for r in records]
            app.review_graph_notes = notes
        elif note.draft is None:
            if ix:
                entry = (ix.codes if kind == 'code' else ix.cats).get(i)
                if entry:
                    entry['memo'] = value
            for records in (g.review_catalog, g._initial_model):
                if note.key in records:
                    records[note.key]['memo'] = value
                    if 'original_memo' in records[note.key]:
                        records[note.key]['original_memo'] = value
            for x in g.review_model:
                if R.model_key(x) == note.key and (x.get('memo') or '') == note.text:
                    x.update(memo=value, original_memo=value)
            if g.review_draft.ready:
                g.review_draft.base = R.draft_base(g)
        for t in R.view_nodes(g):
            if R.node_key(t) == note.node:
                R.graph_style(t)
                R.refresh_graph_links(g.scene, t)
        g.review_draft.flush()
        g.scene.selectionChanged.emit()
        g.scene.update()
        schedule_notes(g)
    if note.draft is not None:
        return
    for h in views:
        if not getattr(h, 'review_text_tree', False) or not hasattr(h, 'review_details'):
            continue
        if kind == 'annotation':
            h.annotations = app.get_annotations()
        if kind in ('code', 'cat', 'excerpt'):
            collection, field = {'code': ('codes', 'cid'), 'cat': ('categories', 'catid'),
                                 'excerpt': ('code_text', 'ctid')}[kind]
            for x in getattr(h, collection, []) or []:
                if x.get(field) == i:
                    x['memo'] = value
            R.style_tree(h)
            R.refresh_details(h)


def combo(title):
    c = W.QComboBox()
    c.setSizeAdjustPolicy(W.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    c.setMinimumContentsLength(6)
    c.setAccessibleName(title)
    c.addItem(title, None)
    return c


class MemoPane(W.QWidget):
    def __init__(self, dialog, graph):
        super().__init__(dialog)
        self.dialog, self.graph, self.app = dialog, graph, dialog.app
        self.find = G.QShortcut(G.QKeySequence.StandardKey.Find, self)
        self.find.setContext(C.Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.find.activated.connect(self.focus_search)
        self.conn = self.app.conn
        self.coder = self.app.settings['codername']
        self.active = None
        self.results = []
        self.dirty = False
        self.changed = False
        self.saving = False
        self.delay = C.QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.flush)
        v = W.QVBoxLayout(self)
        bar = R.box(v)
        self.kind = combo(R.ui_text('全部类型'))
        self.kind.addItems([R.ui_text(s) for s in ('编码','片段','类别')] + ['Case'] +
                           [R.ui_text(s) for s in ('文件','批注','项目','日志')])
        self.kind.addItem(tr('分析备忘录','Analytical memo'))
        self.category = combo(tr('全部分类', 'All categories'))
        self.code = combo(tr('全部编码', 'All codes'))
        for field in (self.category, self.code):
            field.setEditable(True)
            field.setInsertPolicy(W.QComboBox.InsertPolicy.NoInsert)
            field.completer().setCompletionMode(W.QCompleter.CompletionMode.PopupCompletion)
            field.completer().setFilterMode(C.Qt.MatchFlag.MatchContains)
            field.completer().setCaseSensitivity(C.Qt.CaseSensitivity.CaseInsensitive)
            field.setToolTip(tr('输入部分名称，从匹配项中选择', 'Type part of a name and select a match'))
            field.lineEdit().editingFinished.connect(lambda f=field: self.finish_filter(f))
        self.starred = W.QCheckBox(tr('★ 只看星标', '★ Starred only'))
        bar.addWidget(self.kind)
        bar.addWidget(self.category, 2)
        bar.addWidget(self.code, 3)
        bar.addWidget(self.starred)
        self.count = W.QLabel()
        bar.addWidget(self.count)
        self.split = W.QSplitter()
        v.addWidget(self.split, 1)
        self.grid = W.QTableWidget(0, 3)
        self.grid.setHorizontalHeaderLabels(['★', tr('类型 / 来源', 'Type / source'), R.ui_text('Memo 内容')])
        self.grid.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.grid.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
        self.grid.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
        self.grid.setVerticalScrollMode(W.QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.grid.setAlternatingRowColors(True)
        self.grid.verticalHeader().hide()
        self.grid.setColumnWidth(0, 40)
        self.grid.setColumnWidth(1, 230)
        self.grid.horizontalHeader().setStretchLastSection(True)
        self.grid.setWordWrap(True)
        self.grid.setTextElideMode(C.Qt.TextElideMode.ElideNone)
        self.grid.setToolTip(tr('单击星号标记 Memo，双击来源定位，双击正文编辑',
                                'Click the star to flag a memo. Double-click a source to locate or text to edit.'))
        self.split.addWidget(self.grid)
        right = W.QWidget()
        self.split.addWidget(right)
        self.split.setSizes([800, 410])
        layout = W.QVBoxLayout(right)
        layout.setContentsMargins(6, 0, 0, 0)
        self.header = R.label('')
        layout.addWidget(self.header)
        self.editor = W.QPlainTextEdit()
        self.editor.setAccessibleName(tr('编辑备忘录', 'Edit memo'))
        self.editor.setTabChangesFocus(True)
        self.editor.setPlaceholderText(tr('选择 Memo，在这里编辑。停止输入后自动保存。',
                                          'Select a memo to edit. Changes save automatically.'))
        from .review_note_tools import NoteToolbar
        self.status = R.label('')
        self.tools = NoteToolbar(right, self.app, self.editor, self.status)
        layout.addWidget(self.tools)
        layout.addWidget(self.editor, 3)
        status = R.box(layout)
        status.addWidget(self.status, 1)
        self.undo = R.btn(status, tr('放弃本次编辑','Discard edit'), self.revert)
        self.undo.hide()
        self.source_label = R.label(tr('原文', 'Excerpt'))
        layout.addWidget(self.source_label)
        self.quote = R.reader()
        layout.addWidget(self.quote, 2)
        buttons = R.box(layout)
        self.jump = R.btn(buttons, tr('定位到整理图','Show in diagram') if graph else R.ui_text('定位到编码'), self.locate)
        self.convert = R.btn(buttons, R.ui_text('Memo 转新编码…'), dialog.convert)
        self.panel = A.Panel(self,bar,layout)
        self.resize_timer = C.QTimer(self)
        self.resize_timer.setSingleShot(True)
        self.resize_timer.timeout.connect(self.resize_rows)
        self.grid.horizontalHeader().sectionResized.connect(lambda *_: self.resize_timer.start(80))
        self.grid.currentCellChanged.connect(self.select)
        self.grid.cellClicked.connect(self.click)
        self.grid.cellDoubleClicked.connect(self.double_click)
        self.editor.textChanged.connect(self.edited)
        self.starred.toggled.connect(self.filter)
        self.kind.currentIndexChanged.connect(self.filter)
        self.code.currentIndexChanged.connect(self.filter)
        self.category.currentIndexChanged.connect(self.codes)
        self.editor.installEventFilter(self)

    def highlight_memo(self, key):
        # Leave the code/category selectors open so neighbouring notes stay visible.
        for row, note in enumerate(self.results):
            if note.key == key:
                self.grid.setCurrentCell(row, 2)
                self.grid.selectRow(row)
                self.grid.setFocus()
                self.center_key = key
                self.resize_timer.start(0)
                return True
        return False

    def resize_rows(self):
        self.grid.resizeRowsToContents()
        if self.grid.currentItem():
            hint = W.QAbstractItemView.ScrollHint
            center = self.active and self.active.key == getattr(self, 'center_key', None)
            self.grid.scrollToItem(self.grid.currentItem(), hint.PositionAtCenter if center else hint.EnsureVisible)
        self.center_key = None

    def focus_search(self):
        self.dialog.search.setFocus()
        self.dialog.search.selectAll()

    def eventFilter(self, obj, event):
        if obj is self.editor and event.type() == C.QEvent.Type.FocusOut:
            self.flush()
        return super().eventFilter(obj, event)

    def finish_filter(self, field):
        if not field.currentText().strip():
            field.setCurrentIndex(0)
        field.setEditText(field.itemText(field.currentIndex()))

    def clear(self):
        for c in (self.kind, self.category, self.code):
            with C.QSignalBlocker(c):
                c.setCurrentIndex(0)
        with C.QSignalBlocker(self.starred):
            self.starred.setChecked(False)

    def reset(self, notes, ix, keys):
        self.panel.graph = A.edges(self.conn)
        self.notes = list(notes)
        self.flags = flagged(self.conn, self.coder)
        self.nodes = {k: (ix.codes if k[0]=='code' else ix.cats)[k[1]] for k in keys}
        self.drafts = {}
        if self.graph:
            # Use the live diagram hierarchy for filters even before Apply.
            for t in R.view_nodes(self.graph):
                k, x = R.node_key(t), t.code_or_cat
                if k in self.nodes or k[1] < 0:
                    self.nodes[k] = x
                    old = self.graph._initial_model.get(k)
                    if k[1] < 0 or (old and (old['memo'] or '') != (x.get('memo') or '')):
                        self.drafts[k] = x
            self.notes = [n for n in notes if n.key not in self.drafts]
            for n in self.notes:
                if n.node in self.nodes and n.key == n.node:
                    n.name = self.nodes[n.node]['name']
                if n.ref and n.node in self.nodes:
                    n.name = self.nodes[n.node]['name'] + n.name[len(n.ref['codename']):]
            for key,x in self.drafts.items():
                if (x.get('memo') or '').strip():
                    kind = R.ui_text('编码' if key[0]=='code' else '类别')
                    self.notes.append(Note(key, kind, x['name'], x['memo'], key, draft=x))
        self.panel.items = A.catalogue(self)
        self.panel.items = {k:n for k,n in self.panel.items.items() if k not in self.drafts}
        scoped = {n.key for n in self.notes}
        visible = set(scoped) | set(self.nodes)
        visible.update(('excerpt', r['ctid']) for r in self.dialog.refs)
        visible.update(('file', r['fid']) for r in self.dialog.refs)
        if self.dialog.scope() and self.dialog.scope()[0]=='file':
            visible.add(self.dialog.scope())
        for k,n in self.panel.items.items():
            if k in scoped:
                continue
            if n.stage is not None:
                if not self.dialog.scope() or visible.intersection(self.panel.graph[k]):
                    self.notes.append(n)
            elif (k in self.panel.graph or k in self.flags) and (not self.dialog.scope() or k in visible):
                self.notes.append(n)
        self.parents = {}
        for key in self.nodes:
            path = set()
            k = key
            while k in self.nodes and k not in path:
                path.add(k)
                k = R.model_parent(self.nodes[k])
            self.parents[key] = path
        self.notes.sort(key=lambda n:n.stage is None)
        self.populate(self.category, 'cat')
        self.codes()

    def populate(self, combo, kind):
        old = combo.currentData()
        with C.QSignalBlocker(combo):
            title = combo.itemText(0)
            combo.clear()
            combo.addItem(title, None)
            entries = sorted((x['name'],k) for k,x in self.nodes.items()
                             if k[0]==kind and (kind=='cat' or not self.category.currentData()
                             or tuple(self.category.currentData()) in self.parents[k]))
            for name, k in entries:
                combo.addItem(name, k)
                combo.setItemData(combo.count()-1, R.name_path(self.nodes,k), C.Qt.ItemDataRole.ToolTipRole)
                if old and tuple(old)==k:
                    combo.setCurrentIndex(combo.count()-1)
            combo.view().setMaximumWidth(620)

    def codes(self, *_):
        self.populate(self.code, 'code')
        self.filter()

    def filter(self, *_):
        if not self.flush():
            return
        previous = self.active.key if self.active else None
        cat, code = self.category.currentData(), self.code.currentData()
        query = self.dialog.search.text().strip().casefold()
        def matches_node(n):
            if not (cat or code):
                return True
            nodes = [n.node]
            if n.stage is not None:
                nodes = [self.panel.items[k].node for k in self.panel.graph[n.key] if k in self.panel.items]
            return any((not code or key==tuple(code)) and
                       (not cat or tuple(cat) in self.parents.get(key, ())) for key in nodes)
        self.results = [n for n in self.notes
                        if (not self.kind.currentIndex() or n.kind==self.kind.currentText())
                        and matches_node(n)
                        and (not self.starred.isChecked() or n.key in self.flags)
                        and n.matches(query)]
        table = self.grid
        row = 0
        with C.QSignalBlocker(table):
            table.setRowCount(len(self.results))
            for i, n in enumerate(self.results):
                if n.key==previous:
                    row = i
                name = self.nodes.get(n.key, {}).get('name', n.name)
                if n.stage is not None:
                    name = A.states()[n.stage]+' · '+name
                if n.draft is not None:
                    name = tr('〔草稿〕','[Draft] ') + name
                for col, text in enumerate(('★' if n.key in self.flags else '☆', n.kind+'\n'+name, n.text or (n.ref['seltext'] if n.ref else ''))):
                    cell = W.QTableWidgetItem(text)
                    if col == 0:
                        cell.setTextAlignment(C.Qt.AlignmentFlag.AlignCenter)
                        cell.setToolTip(tr('切换 Memo 星标','Toggle memo star'))
                    table.setItem(i,col,cell)
            if self.results:
                table.setCurrentCell(row,2)
        self.count.setText(str(len(self.results))+tr(' 条',' memos'))
        if self.results:
            self.grid.scrollToItem(self.grid.item(row, 0))
        self.resize_timer.start(0)
        self.select(row if self.results else -1)

    def select(self, row, *_):
        if not self.flush():
            with C.QSignalBlocker(self.grid):
                self.grid.setCurrentCell(self.results.index(self.active), 2)
            return
        n = self.results[row] if 0<=row<len(self.results) else None
        self.active = n
        self.panel.update()
        with C.QSignalBlocker(self.editor):
            self.editor.setPlainText(n.text if n else '')
        self.header.setText((A.states()[n.stage]+' · ' if n.stage is not None else '')+n.name if n else tr('暂无匹配的 Memo', 'No matching memos'))
        self.jump.setEnabled(bool(n and n.node))
        self.convert.setEnabled(bool(n and self.dialog.tabs.isTabEnabled(0) and n.draft is None))
        self.source_label.setVisible(bool(n and n.ref))
        self.quote.setVisible(bool(n and n.ref))
        self.quote.setPlainText(n.ref['seltext'] if n and n.ref else '')
        allowed = n and n.owner in (None, self.coder)
        self.editor.setReadOnly(not allowed)
        self.tools.set_note(n.key if n else None)
        self.status.setText(('' if not n else tr('只读 · 其他编码员','Read only · another coder')) if not allowed
                            else tr('随整理图草稿保存','Saved with diagram draft') if n.draft is not None
                            else tr('编辑后自动保存','Autosave on edit'))

    def click(self, row, col):
        if col != 0 or not self.flush() or row>=len(self.results):
            return
        n = self.results[row]
        if n.key[1]<0:
            self.status.setText(tr('新节点请先保存整理，再标星','Apply changes before starring new nodes'))
            return
        def toggle():
            toggle_star(self.app, self.conn, n.key, self.coder, n.key not in self.flags)
            self.flags = flagged(self.conn, self.coder)
            if self.graph:
                schedule_notes(self.graph)
            self.filter()
        R.safe(self, toggle)

    def double_click(self, row, col):
        if col==1:
            R.safe(self, self.locate)
        elif col==2:
            self.editor.setFocus()

    def edited(self):
        if self.active is not None:
            self.dirty = True
            self.delay.start(700)
            self.status.setText(tr('正在编辑…','Editing…'))

    def revert(self):
        self.delay.stop()
        self.dirty = False
        self.undo.hide()
        self.dialog.reload(self.dialog.current())

    def flush(self):
        if not self.dirty:
            return True
        if self.saving:
            return False
        self.saving = True
        self.delay.stop()
        synced = True
        linked, stale = [], []
        n = self.active
        value = self.editor.toPlainText()
        try:
            if value != n.text:
                citations = self.tools.new_citations(n.text, value)
                linked, stale = store(self.app, self.conn, n, value, citations)
                self.tools.pending.clear()
                self.dirty = False
                self.changed = True
                try:
                    sync_views(self.app, n, value)
                    if linked:
                        self.panel.graph = A.edges(self.conn)
                        self.panel.update()
                except Exception:
                    logging.exception('Memo refresh failed')
                    synced = False
                n.text = value
                if n.ref:
                    n.ref['memo'] = value
                row = self.grid.currentRow()
                if row<0 or self.results[row] is not n:
                    row = self.results.index(n)
                self.grid.item(row, 2).setText(value)
                self.grid.resizeRowToContents(row)
                if not value.strip():
                    self.flags.discard(n.key)
                    self.grid.item(row, 0).setText('☆')
            self.dirty = False
            self.undo.hide()
            if not synced:
                self.status.setText(R.ui_text('Memo 已保存，请重新打开编码视图查看更新。'))
            elif stale:
                self.status.setText(A.stale_message(stale))
            elif linked:
                self.status.setText(tr(f'已保存 · 新增 {len(linked)} 条关联', f'Saved · New links: {len(linked)}'))
            elif n.draft is not None:
                self.status.setText(tr('已更新草稿 · 保存整理后写入项目','Draft updated · Apply to commit'))
            else:
                self.status.setText(R.ui_text('已保存'))
            return True
        except Exception as exc:
            self.status.setText(R.ui_text('未保存 · ')+str(exc))
            self.undo.show()
            return False
        finally:
            self.saving = False

    def locate(self):
        if not self.flush() or not self.active or not self.active.node:
            return
        if not self.graph:
            self.dialog.locate()
            return
        g = self.graph
        t = next((x for x in R.view_nodes(g) if R.node_key(x)==self.active.node), None)
        if t and not t.isVisible():
            g.review_pins.add(self.active.node)
            R.apply_lens(g, relink=True)
        if not t or not t.isVisible():
            self.status.setText(tr('当前图中未显示，请检查整理图筛选范围。','Hidden by diagram scope or filters.'))
            return
        self.dialog.accept()
        g.review_generation += 1
        g.scene.clearSelection()
        t.setSelected(True)
        g.review_target = R.node_key(t)
        g.ui.graphicsView.centerOn(t)
        g.ui.graphicsView.viewport().update()

# Indices 0 and 1 also represent the original draft checkbox values.
ANY_MEMO, CODE_MEMO, EXCERPT_MEMO = 1, 2, 3


def memo_filter():
    combo = W.QComboBox()
    combo.addItems([tr('Memo 不限', 'All codes'), tr('有 Memo（任一）', 'Either memo'),
                    tr('有编码 Memo', 'Code memo'), tr('有片段 Memo', 'Excerpt memo')])
    combo.setToolTip(tr('按 Memo 类型筛选编码。片段只统计当前范围，任一表示至少有一种。',
                        'Filter codes by memo type. Either matches one or both. Excerpts follow the current scope.'))
    return combo


def matches_memo(mode, own, excerpts):
    if not mode:
        return True
    has_code = bool((own or '').strip())
    if mode == CODE_MEMO:
        return has_code
    if mode == EXCERPT_MEMO:
        return bool(excerpts)
    return has_code or bool(excerpts)


def excerpts(g):
    result = defaultdict(list)
    if g.review_scope and g.review_ix:
        refs = g.review_ix.filter(g.review_scope)
    else:
        refs = R.rows(g.app.conn, """SELECT t.*, s.name filename FROM code_text_visible t
                       JOIN source s ON t.fid=s.id WHERE trim(t.memo)<>''
                       ORDER BY t.fid, t.pos0, t.ctid""")
    for ref in refs:
        if (ref.get('memo') or '').strip():
            result[ref['cid']].append(ref)
    return result


class Sticky(W.QGraphicsItem):
    """A display-only child. No changes to node geometry, hit counts or stored positions."""
    def __init__(self, parent, notes):
        super().__init__(parent)
        self.notes = notes
        self.key, text, star = notes[0]
        self.font = G.QFont(parent.font())
        self.font.setItalic(False)
        self.font.setBold(False)
        fm = G.QFontMetrics(self.font)
        extra = ('  +'+str(len(notes)-1)) if len(notes)>1 else ''
        self.text = fm.elidedText(('★ ' if star else '')+R.compact(text, 110),
                                   C.Qt.TextElideMode.ElideRight, 230)+extra
        self.rect = C.QRectF(0, 0, fm.horizontalAdvance(self.text)+14, fm.height()+6)
        self.setToolTip('<div style="max-width:440px">'+'<hr>'.join(
            ('★ ' if st else '')+R.escape(body).replace('\n','<br>') for _,body,st in notes)+'</div>')
        self.setCursor(C.Qt.CursorShape.PointingHandCursor)

    def boundingRect(self):
        return self.rect

    def paint(self, painter, option, widget=None):
        dark = W.QApplication.palette().base().color().lightness()<128
        painter.setFont(self.font)
        painter.fillRect(self.rect, G.QColor('#554926' if dark else '#fff3be'))
        painter.fillRect(C.QRectF(0,0,3,self.rect.height()),G.QColor('#d8a331'))
        painter.setPen(G.QColor('#fff7d2' if dark else '#423414'))
        painter.drawText(self.rect.adjusted(7,0,-3,0), C.Qt.AlignmentFlag.AlignVCenter, self.text)

    def mousePressEvent(self, event):
        event.accept()

    def contextMenuEvent(self, event):
        event.accept()
        g = self.scene().parent
        menu = W.QMenu()
        summary_action(menu, g, R.node_key(self.parentItem()), self.notes, g)
        menu.exec(event.screenPos())

    def mouseDoubleClickEvent(self, event):
        g = self.scene().parent
        event.accept()
        key, node = self.key, R.node_key(self.parentItem())
        C.QTimer.singleShot(0, lambda: open_notes(g, key, node))


def summary_action(menu, host, node, notes, graph=None):
    if not notes:
        return None
    title = tr('在 Memo 汇总中查看', 'Show in memo summary')
    def jump(key):
        def show():
            if sip.isdeleted(host):
                return
            window = host.window()
            if getattr(window, 'app', None) is not host.app:
                window = host
            source = host if graph is None and hasattr(host, 'review_files') else None
            R.safe(host, lambda: R.launch(window, 1, graph, key, node, scope_host=source))
        C.QTimer.singleShot(0, show)

    if len(notes) == 1:
        return menu.addAction(title, lambda: jump(notes[0][0]))
    submenu = menu.addMenu(title)
    for key, body, _ in notes:
        kind = tr('片段', 'Excerpt') if key[0] == 'excerpt' else tr('编码', 'Code')
        label = f"{kind} #{key[1]} · " + R.compact(body, 48).replace('&', '&&')
        submenu.addAction(label, lambda checked=False, k=key: jump(k))
    return submenu.menuAction()


def open_notes(g, key=None, node=None):
    if not sip.isdeleted(g):
        R.safe(g, lambda: R.launch(g.window() if hasattr(g.window(), "app") else g, 1, g, key, node))


def add_button(g, layout):
    button = W.QToolButton()
    button.setText('Memo')
    button.setToolTip(tr('打开 Memo 汇总 · 右侧箭头开关便签', 'Open memo summary · arrow for sticky notes'))
    button.setPopupMode(W.QToolButton.ToolButtonPopupMode.MenuButtonPopup)
    button.clicked.connect(lambda: open_notes(g))
    menu = W.QMenu(button)
    menu.addAction(R.ui_text('Memo 汇总…'), lambda: open_notes(g))
    g.note_switch = menu.addAction(tr('显示 Memo 便签', 'Show memo notes'))
    g.note_switch.setCheckable(True)
    g.note_timer = C.QTimer(g)
    g.note_timer.setSingleShot(True)
    g.note_timer.timeout.connect(lambda: R.safe(g, lambda: draw_notes(g)))
    g.note_switch.toggled.connect(lambda _: R.safe(g, lambda: draw_notes(g)))
    button.setMenu(menu)
    layout.addWidget(button)


def schedule_notes(g):
    if getattr(g, 'note_switch', None) and not sip.isdeleted(g.note_switch) and g.note_switch.isChecked():
        g.note_timer.start(60)


def draw_notes(g):
    if sip.isdeleted(g.scene):
        return
    for t in g.scene.items():
        if isinstance(t, Sticky):
            t.setParentItem(None)
            g.scene.removeItem(t)
    if not g.note_switch.isChecked():
        return
    mode = g.review_memo_only.currentIndex()
    refs = excerpts(g) if mode != CODE_MEMO else {}
    flags = flagged(g.app.conn, g.app.settings['codername'])
    # Reserve the existing nodes first. Prefer a free space immediately below, then beside.
    visible = [t for t in R.view_nodes(g) if t.isVisible()]
    lanes = defaultdict(list)
    def bands(rect):
        return range(int(rect.top()//40), int(rect.bottom()//40)+1)
    def reserve(rect):
        for band in bands(rect):
            lanes[band].append(rect)
    for t in visible:
        reserve(t.sceneBoundingRect())
    for t in sorted(visible, key=lambda x:(x.y(),x.x())):
        k = R.node_key(t)
        notes = []
        memo = t.code_or_cat.get('memo') or ''
        if memo.strip() and (k[0] != 'code' or mode != EXCERPT_MEMO):
            notes.append((k, memo, k in flags))
        if k[0]=='code' and mode != CODE_MEMO:
            for ref in refs[k[1]]:
                key = ('excerpt', ref['ctid'])
                notes.append((key, ref['memo'], key in flags))
        if not notes:
            continue
        notes.sort(key=lambda n: not n[2])
        item = Sticky(t, notes)
        base = t.sceneBoundingRect()
        rect = C.QRectF(item.boundingRect())
        rect.moveTopLeft(base.bottomLeft()+C.QPointF(5, 3))
        def clashes():
            return [other for j in bands(rect) for other in lanes[j] if rect.intersects(other)]
        if clashes():
            rect.moveTopLeft(base.topRight()+C.QPointF(12, 0))
            while True:
                occupied = clashes()
                if not occupied:
                    break
                rect.moveLeft(max(r.right() for r in occupied)+6)
        reserve(rect)
        item.setPos(t.mapFromScene(rect.topLeft()))
    g.scene._grow_scene_rect_to_items()
