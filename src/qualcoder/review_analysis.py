"""Project-local analytical notes, evidence and named diagram views."""
from collections import defaultdict, deque
import json
import re
from PyQt6 import QtCore as C, QtWidgets as W
from . import research as R
from . import review_memos as M


def tr(zh, en):
    return M.tr(zh, en)


def states():
    return [tr('待验证', 'Open'), tr('分析中', 'Developing'), tr('已归纳', 'Synthesised')]


def relations(reverse=False):
    return [tr('相关', 'Related'),
            tr('支持', 'Supports') if reverse else tr('得到支持', 'Supported by'),
            tr('补充', 'Elaborates') if reverse else tr('得到补充', 'Elaborated by'),
            tr('对照', 'Contrast'),
            tr('构成反例', 'Challenges') if reverse else tr('反例', 'Counterexample'),
            tr('延伸', 'Develops') if reverse else tr('得到延伸', 'Developed by')]


def token(key):
    return f'{key[0]}:{int(key[1])}'


def parse(value):
    kind, num = value.split(':')
    return kind, int(num)


def ready(db):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='qc_analysis'").fetchone()


def ensure(db):
    """Called in the caller's write transaction. Never migrate a project on open."""
    if ready(db):
        return
    db.execute("""CREATE TABLE qc_analysis(id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL UNIQUE, memo TEXT NOT NULL DEFAULT '', status INTEGER NOT NULL, owner TEXT)""")
    db.execute("""CREATE TABLE qc_relation(id INTEGER PRIMARY KEY, a TEXT NOT NULL, b TEXT NOT NULL,
        kind INTEGER NOT NULL, reason TEXT NOT NULL, CHECK(a<>b))""")
    db.execute("CREATE UNIQUE INDEX qc_pair ON qc_relation(min(a,b),max(a,b))")
    db.execute("""CREATE TABLE qc_revision(id INTEGER PRIMARY KEY, node TEXT NOT NULL,
        stamp TEXT DEFAULT (datetime('now')), body TEXT NOT NULL, title TEXT, status INTEGER)""")
    db.execute("CREATE INDEX qc_by_node ON qc_revision(node,id)")
    db.execute("""CREATE TABLE qc_map(name TEXT PRIMARY KEY, focus TEXT, positions TEXT)""")
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for kind, (table, pk, column) in M.TABLES.items():
        if table not in tables or column not in {r[1] for r in db.execute(f'PRAGMA table_info({table})')}:
            continue
        node = f"'{kind}:' || OLD.{pk}"
        db.execute(f"""CREATE TRIGGER qc_forget_{kind} AFTER DELETE ON {table} BEGIN
            DELETE FROM qc_relation WHERE a={node} OR b={node};
            DELETE FROM qc_revision WHERE node={node};
            DELETE FROM qc_map WHERE focus={node};
            UPDATE qc_map SET positions=json_remove(positions,'$."' || {node} || '"')
                WHERE instr(positions, '"' || {node} || '"')>0;
            END""")
        cols = column
        when = f"coalesce(OLD.{column},'')<>coalesce(NEW.{column},'')"
        extra = 'NULL,NULL'
        if kind == 'analysis':
            cols += ',title,status'
            when += ' OR OLD.title<>NEW.title OR OLD.status<>NEW.status'
            extra = 'OLD.title,OLD.status'
        db.execute(f"""CREATE TRIGGER qc_history_{kind} AFTER UPDATE OF {cols} ON {table}
            WHEN {when} BEGIN
            INSERT INTO qc_revision(node,body,title,status)
            VALUES({node},coalesce(OLD.{column},''),{extra});
            END""")


def transfer(db, kind, old, new):
    """Keep evidence attached when a code, category or identical excerpt is merged."""
    if not ready(db) or old == new or new is None:
        return
    src, dst = token((kind, old)), token((kind, new))
    edges = db.execute('SELECT id,a,b,kind,reason FROM qc_relation WHERE a=? OR b=?', (src, src)).fetchall()
    for i, a, b, rel, reason in edges:
        a, b = (dst if a == src else a), (dst if b == src else b)
        if a == b:
            continue  # removed by the deletion trigger
        conflict = db.execute('SELECT id,reason FROM qc_relation WHERE (a=? AND b=?) OR (a=? AND b=?)',
                              (a,b,b,a)).fetchone()
        if conflict:
            label = relations(a == dst)[rel]
            db.execute('UPDATE qc_relation SET reason=? WHERE id=?',
                       ((conflict[1] + '\n' + tr('合并前 · ', 'Before merge · ') + label + ' ' + reason).strip(), conflict[0]))
        else:
            db.execute('UPDATE qc_relation SET a=?,b=? WHERE id=?', (a,b,i))
    db.execute('UPDATE qc_revision SET node=? WHERE node=?', (dst,src))
    for name, focus, data in db.execute('SELECT name,focus,positions FROM qc_map').fetchall():
        points = json.loads(data)
        if src in points:
            points.setdefault(dst, points.pop(src))
            db.execute('UPDATE qc_map SET focus=?, positions=? WHERE name=?',
                       (dst if focus == src else focus, json.dumps(points), name))


def create(db, title, status, owner, source=None, text=''):
    ensure(db)
    title = title.strip()
    if not title or db.execute('SELECT 1 FROM qc_analysis WHERE title=?', (title,)).fetchone():
        raise ValueError(tr('请填写未使用的标题。', 'Choose a unique, non-empty title.'))
    num = db.execute('INSERT INTO qc_analysis(title,status,owner,memo) VALUES(?,?,?,?)',
                     (title, status, owner, text)).lastrowid
    key = ('analysis', num)
    if source:
        connect(db, key, [source], 0, '')
    return key


def connect(db, key, targets, kind, reason):
    ensure(db)
    for k in [key, *targets]:
        table, pk, _ = M.TABLES[k[0]]
        if k[1] < 0 or not db.execute(f'SELECT 1 FROM {table} WHERE {pk}=?', (k[1],)).fetchone():
            raise ValueError(tr('请先保存整理或刷新来源。', 'Apply changes or refresh the source first.'))
    for other in targets:
        if key == other:
            raise ValueError(tr('不能关联自身。', 'Cannot link an item to itself.'))
        db.execute('INSERT INTO qc_relation(a,b,kind,reason) VALUES(?,?,?,?)',
                   (token(key), token(other), kind, reason))


def link_citations(db, key, citations):
    """Create neutral links in the same transaction as the analytical memo."""
    lookups = {
        'code': 'SELECT name FROM code_name WHERE cid=?',
        'cat': 'SELECT name FROM code_cat WHERE catid=?',
        'excerpt': """SELECT cid, fid, pos0, pos1, coalesce(owner,''), coalesce(seltext,'')
                      FROM code_text_visible WHERE ctid=?""",
    }
    linked, stale = [], []
    source = token(key)
    for target, identity in citations.items():
        kind, item = target
        # The source may have changed (including reuse of a deleted ID) since selection.
        if db.execute(lookups[kind], (item,)).fetchone() != identity:
            stale.append(target)
            continue
        dest = token(target)
        if db.execute('SELECT 1 FROM qc_relation WHERE min(a,b)=? AND max(a,b)=?',
                      tuple(sorted((source, dest)))).fetchone():
            continue
        db.execute("INSERT INTO qc_relation(a,b,kind,reason) VALUES(?,?,0,'')", (source, dest))
        linked.append(target)
    return linked, stale


# Legacy quotations contain a position and attribution, but no database ID.
QUOTE_START = re.compile(r'^\*\*(?:CODED SEGMENT|原文)[:：]\*\* "', re.M)
ATTRIBUTION = re.compile(r'^\[(\d+)-(\d+)\] (.+)$', re.M)
QUOTE_MEMO = re.compile(r'"\n\*\*(?:CODED MEMO|片段备忘录)[:：]\*\* "')


def recover_citations(text, names, passages):
    from .review_note_tools import CITATION
    targets = {}
    unresolved = 0
    text = R.normal(text)

    def scan_labels(fragment):
        missing = 0
        for match in CITATION.finditer(fragment):
            kind = 'code' if match[1] in ('Code', '编码') else 'cat'
            if len(match[2]) > 19:
                missing += 1
                continue
            key = kind, int(match[2])
            if names.get(key) == match[3]:
                targets[key] = (match[3],)
            else:
                missing += 1
        return missing

    offset = 0
    for start in QUOTE_START.finditer(text):
        if start.start() < offset:
            continue
        unresolved += scan_labels(text[offset:start.start()])
        offset = start.end()
        source = ATTRIBUTION.search(text, offset)
        if not source or QUOTE_START.search(text, offset, source.start()):
            unresolved += 1
            continue
        body = text[offset:source.start()].rstrip('\n')
        offset = source.end()
        matches = {}
        for ctid, name, filename, identity in passages.get((source[1], source[2]), ()):
            _, _, _, _, owner, quote = identity
            raw = R.normal(quote)
            if body != raw + '"' and not (body.startswith(raw) and QUOTE_MEMO.match(body, len(raw))):
                continue
            for file_tag, coder_tag, case_tag in [('File: ', 'Coder: ', 'Case: '), ('文件： ', '编码员： ', '案例： ')]:
                suffix = ', ' + file_tag + filename + (', ' + coder_tag + owner if owner else '') + '.'
                if source[3].endswith(suffix):
                    path = source[3][:-len(suffix)].split(', ' + case_tag, 1)[0]
                    if path == name or path.endswith(' > ' + name):
                        matches['excerpt', ctid] = identity
        if len(matches) == 1:
            targets.update(matches)
        else:
            unresolved += 1
    unresolved += scan_labels(text[offset:])
    return targets, unresolved


def complete_links(db, coder, key=None):
    """Called inside a write transaction. Only process the current author's analyses."""
    notes = [n for n in analyses(db) if n.owner == coder and (key is None or n.key == key)]
    if not notes:
        return {}, 0, 0
    names = {('code', i): name for i, name in db.execute('SELECT cid,name FROM code_name')}
    names.update({('cat', i): name for i, name in db.execute('SELECT catid,name FROM code_cat')})
    passages = defaultdict(list)
    if any(QUOTE_START.search(n.text) for n in notes):
        for tid, cid, fid, a, b, owner, quote, filename in db.execute("""
                SELECT t.ctid,t.cid,t.fid,t.pos0,t.pos1,t.owner,t.seltext,s.name
                FROM code_text_visible t JOIN source s ON s.id=t.fid"""):
            if ('code', cid) in names:
                identity = (cid, fid, a, b, owner or '', quote or '')
                passages[str(a), str(b)].append((tid, names['code', cid], filename, identity))
    added = {}
    existing = missing = 0
    for note in notes:
        targets, unidentified = recover_citations(note.text, names, passages)
        linked, stale = link_citations(db, note.key, targets)
        added[note.key] = linked
        existing += len(targets) - len(linked) - len(stale)
        missing += unidentified + len(stale)
    return added, existing, missing


def stale_message(stale):
    return tr('正文已保存。以下来源已更改或不可见，请重新引用。',
              'Text saved. Reinsert changed or hidden sources. ') + ', '.join(map(token, stale))


def analyses(db):
    if not ready(db):
        return []
    return [M.Note(('analysis', i), tr('分析备忘录','Analytical memo'), name, body, owner=owner, stage=stage)
            for i,name,body,stage,owner in db.execute('SELECT id,title,memo,status,owner FROM qc_analysis ORDER BY id DESC')]


def edges(db):
    graph = defaultdict(dict)
    if ready(db):
        for i,a,b,k,r in db.execute('SELECT id,a,b,kind,reason FROM qc_relation ORDER BY id'):
            a,b = parse(a),parse(b)
            graph[a][b] = (i,k,r,False)
            graph[b][a] = (i,k,r,True)
    return graph


def catalogue(p):
    # Resolve cross-file links against saved project data, not pending organiser labels.
    ix, db = p.dialog.ix, p.conn
    all_notes = ix.memos(db, None, ix.refs, set()) if p.dialog.scope() else p.notes
    items = {n.key:n for n in list(all_notes) + analyses(db)}
    for kind, data, label in [('code',ix.codes,R.ui_text('编码')), ('cat',ix.cats,R.ui_text('类别'))]:
        for i,c in data.items():
            key = (kind,i)
            items.setdefault(key, M.Note(key,label,c['name'],'',key))
    for i,(name,_) in ix.files.items():
        items.setdefault(('file',i), M.Note(('file',i),R.ui_text('文件'),name,''))
    for i,body in db.execute('SELECT rowid,memo FROM project'):
        items.setdefault(('project',i), M.Note(('project',i),R.ui_text('项目'),R.ui_text('项目 Memo'),body or ''))
    for r in ix.refs:
        key = ('excerpt',r['ctid'])
        if key not in items:
            name = f"{r['codename']} · {r['filename']} [{r['pos0']}–{r['pos1']}]"
            items[key] = M.Note(key,R.ui_text('片段'),name,'',('code',r['cid']),r,r['owner'])
    for n in p.notes:
        if n.draft is None:
            items[n.key] = n
    return items


def caption(n):
    return n.kind+' · '+n.name


def content(n):
    return (n.text or '') + (('\n“'+(n.ref['seltext'] or '')+'”') if n.ref else '')


def report(root, items, graph, trail=False, counter=False):
    queue, seen, lines = deque([root]), {root}, []
    while queue:
        key = queue.popleft()
        n = items[key]
        lines.extend([caption(n), *([states()[n.stage]] if n.stage is not None else []), content(n), ''])
        for other, (_,kind,reason,rev) in sorted(graph[key].items(),key=lambda pair:pair[1][1]):
            if other not in items or (counter and (kind != 4 or rev)):
                continue
            target = items[other]
            lines.append('• '+relations(rev)[kind]+' · '+caption(target))
            if reason:
                lines.append(tr('关联说明　','Reason — ')+reason)
            if trail:
                if other not in seen:
                    seen.add(other)
                    queue.append(other)
            else:
                lines.append(content(target))
            lines.append('')
    return '\n'.join(lines)


def modal(parent, title, width=490, height=200):
    d = W.QDialog(parent)
    d.setWindowTitle(title)
    d.resize(width,height)
    return d, W.QVBoxLayout(d)


def accept_buttons(d, layout):
    standard = W.QDialogButtonBox.StandardButton
    buttons = W.QDialogButtonBox(standard.Ok | standard.Cancel)
    buttons.accepted.connect(d.accept)
    buttons.rejected.connect(d.reject)
    layout.addWidget(buttons)
    return buttons.button(standard.Ok)


def pick_relation(parent, items=None, current=None):
    d,v = modal(parent, tr('关联材料', 'Link evidence'), 690, 560 if items is not None else 220)
    if items is not None:
        search = W.QLineEdit()
        search.setPlaceholderText(tr('搜索全项目的 Memo、编码、文件或原文，可多选', 'Search all memos, codes, files or excerpts · select one or more'))
        search.setClearButtonEnabled(True)
        v.addWidget(search)
        listing = W.QListWidget()
        listing.setSelectionMode(W.QAbstractItemView.SelectionMode.ExtendedSelection)
        v.addWidget(listing, 1)
        values = list(items.values())
        def refresh():
            query = search.text().strip().casefold()
            for j,n in enumerate(values):
                listing.item(j).setHidden(not n.matches(query))
            check()
        for n in values:
            item = W.QListWidgetItem(caption(n)+'   '+R.compact(content(n),65))
            item.setToolTip(R.escape(content(n)))
            listing.addItem(item)
        def chosen():
            return [values[listing.row(i)].key for i in listing.selectedItems() if not i.isHidden()]
        search.textChanged.connect(refresh)
    rev = current[3] if current else False
    v.addWidget(R.label(tr('当前条目与所选材料的关系','How the current item relates to the selection')))
    kind = W.QComboBox()
    kind.addItems(relations(rev))
    kind.setCurrentIndex(current[1] if current else 0)
    v.addWidget(kind)
    reverse = W.QCheckBox(tr('反转方向（例如，当前材料支持所选观点）','Reverse direction (e.g. this item supports the selected claim)'))
    def reverse_labels(on):
        for i,label in enumerate(relations(rev != on)):
            kind.setItemText(i,label)
    reverse.toggled.connect(reverse_labels)
    v.addWidget(reverse)
    reason = W.QPlainTextEdit()
    reason.setPlaceholderText(tr('为什么有关联？（可选）','Why link these items? (optional)'))
    reason.setMaximumHeight(80)
    reason.setPlainText(current[2] if current else '')
    v.addWidget(reason)
    ok = accept_buttons(d,v)
    if items is not None:
        def check():
            ok.setEnabled(bool(chosen()))
        listing.itemSelectionChanged.connect(check)
        check()
    if d.exec():
        return (chosen() if items is not None else [],kind.currentIndex(),reason.toPlainText().strip(),reverse.isChecked())


class Panel:
    def __init__(self,p,bar,layout):
        self.p = p
        self.back = []
        self.graph = defaultdict(dict)
        R.btn(bar,tr('＋ 分析备忘录','＋ Analysis'),self.new)
        self.map_button = R.btn(bar,tr('分析图…','Memo map…'),self.open_map)
        self.menu = W.QToolButton()
        self.menu.setText(tr('更多','More'))
        self.menu.setPopupMode(W.QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = W.QMenu(self.menu)
        def add(zh,en,fn):
            return menu.addAction(tr(zh,en),lambda checked=False:R.safe(p,fn))
        self.complete_current = add('补全当前分析备忘录的关联', 'Complete links for this analysis',
                                    lambda: self.complete_links(p.active.key))
        add('补全我的全部分析备忘录关联', 'Complete links for all my analyses', self.complete_links)
        menu.addSeparator()
        self.derive = add('从当前条目新建分析备忘录…','Start analysis from this item…',lambda:self.new(True))
        self.rename = add('修改标题或分析状态…','Edit title or status…',self.metadata)
        self.delete_action = add('删除分析备忘录…','Delete analytical memo…',self.delete)
        self.history_action = add('修改历史…','Revision history…',self.history)
        self.source = add('查看原文上下文…','Read excerpt in context…',self.context)
        menu.addSeparator()
        add('导出分析材料…','Export evidence…',self.export)
        add('导出反例汇总…','Export counterexamples…',lambda:self.export(counter=True))
        add('导出全部关联路径…','Export memo trail…',lambda:self.export(trail=True))
        self.menu.setMenu(menu)
        bar.addWidget(self.menu)
        row = R.box(layout)
        self.fold = W.QToolButton()
        self.fold.setToolButtonStyle(C.Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.fold.setCheckable(True)
        row.addWidget(self.fold)
        self.prev = R.btn(row,tr('返回','Back'),self.go_back)
        row.addStretch()
        self.add = R.btn(row,tr('＋ 关联','＋ Link'),self.link)
        self.listing = W.QTreeWidget()
        self.listing.setHeaderHidden(True)
        self.listing.setRootIsDecorated(False)
        self.listing.setColumnCount(2)
        self.listing.header().setSectionResizeMode(0,W.QHeaderView.ResizeMode.ResizeToContents)
        self.listing.setAlternatingRowColors(True)
        self.listing.setMaximumHeight(170)
        self.listing.setMinimumHeight(72)
        self.listing.setContextMenuPolicy(C.Qt.ContextMenuPolicy.CustomContextMenu)
        self.listing.customContextMenuRequested.connect(lambda pos:R.safe(p,lambda:self.options(pos)))
        self.listing.itemDoubleClicked.connect(lambda it,_:R.safe(p,lambda:self.follow(it)))
        layout.addWidget(self.listing)
        self.fold.toggled.connect(self.show_links)
        self.show_links(False)

    def show_links(self,on):
        self.fold.setArrowType(C.Qt.ArrowType.DownArrow if on else C.Qt.ArrowType.RightArrow)
        self.listing.setVisible(on)

    def save(self,fn):
        def write(db):
            ensure(db)
            fn(db)
        M.transact(self.p.app,self.p.conn,write)
        self.graph = edges(self.p.conn)

    def update(self):
        p,n = self.p,self.p.active
        self.prev.setVisible(bool(self.back))
        valid = n is not None and n.draft is None
        for action in (self.menu,self.map_button,self.add,self.fold):
            action.setEnabled(valid)
        self.rename.setVisible(bool(valid and n.stage is not None and n.owner==p.coder))
        self.delete_action.setVisible(self.rename.isVisible())
        self.complete_current.setVisible(self.rename.isVisible())
        self.source.setVisible(bool(valid and n.ref))
        self.listing.clear()
        links = self.graph[n.key] if valid else {}
        self.fold.setText(tr('关联材料','Links')+f' ({len(links)})')
        for key,(_,kind,reason,rev) in links.items():
            if key not in self.items:
                continue
            other = self.items[key]
            row = W.QTreeWidgetItem([relations(rev)[kind],caption(other)])
            row.setData(0,C.Qt.ItemDataRole.UserRole,key)
            tip = tr('双击打开，右键编辑或解除关联','Double-click to open · right-click to edit or unlink')
            for col in (0,1):
                row.setToolTip(col,R.escape(reason+'\n'+content(other)+'\n'+tip))
            self.listing.addTopLevelItem(row)
        if self.listing.topLevelItemCount() and not self.fold.isChecked():
            self.fold.setToolTip(tr('展开查看关联材料','Show linked evidence'))

    def visit(self, key, remember=True):
        p = self.p
        if not p.flush():
            return
        if remember and p.active and key!=p.active.key:
            self.back.append(p.active.key)
        p.dialog.search.clear()
        p.dialog.timer.stop()
        p.clear()
        with C.QSignalBlocker(p.dialog.scopebox):
            p.dialog.scopebox.setCurrentIndex(0)
        p.dialog.reload()
        for i,n in enumerate(p.results):
            if n.key == key:
                p.grid.setCurrentCell(i,2)
                p.grid.scrollToItem(p.grid.item(i,2))
                p.editor.setFocus()
                return
        if key in self.items:
            self.edit_item(key)

    def go_back(self):
        if self.back and self.p.flush():
            self.visit(self.back.pop(),False)

    def new(self,derive=False,source=None):
        p = self.p
        if not p.flush():
            return
        n = p.active if derive else source
        d,v = modal(p,tr('新建分析备忘录','New analytical memo'))
        title = W.QLineEdit()
        title.setPlaceholderText(tr('分析问题或标题','Research question or title'))
        v.addWidget(title)
        stage = W.QComboBox()
        stage.addItems(states())
        v.addWidget(stage)
        if n:
            v.addWidget(R.label(tr('关联原笔记，保留原文 · ','Keep the original and link to ')+caption(n)))
        ok = accept_buttons(d,v)
        ok.setEnabled(False)
        title.textChanged.connect(lambda t:ok.setEnabled(bool(t.strip())))
        if d.exec():
            def insert(db):
                self.created = create(db,title.text(),stage.currentIndex(),p.coder,n.key if n else None)
            self.save(insert)
            self.visit(self.created)
            self.fold.setChecked(bool(n))

    def delete(self):
        p = self.p
        if not p.flush():
            return
        n = p.active
        if W.QMessageBox.question(p,tr('删除分析备忘录','Delete analytical memo'),
                tr('同时删除该备忘录的历史、关联和以它为中心的视图。保留来源材料。确定删除？',
                   'Delete this memo, its history, links and centred views? Sources will be kept.'),
                W.QMessageBox.StandardButton.Yes | W.QMessageBox.StandardButton.No,
                W.QMessageBox.StandardButton.No) != W.QMessageBox.StandardButton.Yes:
            return
        def remove(db):
            if db.execute('DELETE FROM qc_analysis WHERE id=? AND owner=? AND title=? AND memo=?',
                          (n.key[1],p.coder,n.name,n.text)).rowcount != 1:
                raise ValueError(tr('请先刷新。','Refresh first.'))
        self.save(remove)
        self.back.clear()
        p.dialog.reload()

    def metadata(self):
        if not self.p.flush():
            return
        n = self.p.active
        d,v = modal(self.p,tr('标题和状态','Title and status'))
        title = W.QLineEdit(n.name)
        v.addWidget(title)
        stage = W.QComboBox()
        stage.addItems(states())
        stage.setCurrentIndex(n.stage)
        v.addWidget(stage)
        accept_buttons(d,v)
        if d.exec() and title.text().strip():
            def change(db):
                if db.execute('UPDATE qc_analysis SET title=?,status=? WHERE id=? AND title=? AND status=? AND owner=?',
                              (title.text().strip(),stage.currentIndex(),n.key[1],n.name,n.stage,self.p.coder)).rowcount!=1:
                    raise ValueError(tr('请刷新后重试。','Please reload before editing.'))
            self.save(change)
            self.visit(n.key,False)

    def link(self,key=None):
        p = self.p
        if not p.flush():
            return
        key = key or p.active.key
        options = {k:n for k,n in self.items.items() if k!=key and k not in self.graph[key] and n.draft is None}
        result = pick_relation(p,options)
        if result:
            targets,rel,reason,reverse = result
            def write(db):
                if reverse:
                    for target in targets:
                        connect(db,target,[key],rel,reason)
                else:
                    connect(db,key,targets,rel,reason)
            self.save(write)
            self.update()
            self.fold.setChecked(True)
            return targets
        return []

    def follow(self,it):
        self.visit(tuple(it.data(0,C.Qt.ItemDataRole.UserRole)))

    def options(self,pos):
        it = self.listing.itemAt(pos)
        if not it:
            return
        menu = W.QMenu(self.p)
        view = menu.addAction(tr('打开','Open'))
        edit = menu.addAction(tr('编辑关系和说明…','Edit relation and reason…'))
        remove = menu.addAction(tr('解除关联','Unlink'))
        action = menu.exec(self.listing.viewport().mapToGlobal(pos))
        if action == view:
            self.follow(it)
        elif action in (edit,remove):
            self.edit_edge(self.p.active.key,tuple(it.data(0,C.Qt.ItemDataRole.UserRole)),action==remove)

    def edit_edge(self,key,other,remove=False):
        edge = self.graph[key][other]
        if remove:
            self.save(lambda db:db.execute('DELETE FROM qc_relation WHERE id=?',(edge[0],)))
        else:
            result = pick_relation(self.p,current=edge)
            if result:
                flip = ',a=b,b=a' if result[3] else ''
                self.save(lambda db:db.execute('UPDATE qc_relation SET kind=?,reason=?'+flip+' WHERE id=?',
                                               (result[1],result[2],edge[0])))
        self.update()

    def context(self,n=None):
        if self.p.flush():
            n = n or self.p.active
            _,body = R.checked_text(self.p.conn,n.ref)
            d,v = modal(self.p,caption(n),790,620)
            text = R.reader()
            text.setPlainText(body)
            v.addWidget(text)
            cursor = text.textCursor()
            cursor.setPosition(n.ref['pos0'])
            cursor.setPosition(n.ref['pos1'],cursor.MoveMode.KeepAnchor)
            text.setTextCursor(cursor)
            C.QTimer.singleShot(0,text.centerCursor)
            d.exec()

    def edit_item(self,key):
        p,n = self.p,self.items[key]
        from .review_note_tools import NoteToolbar
        d,v = modal(p,caption(n),680,480)
        editor = W.QPlainTextEdit()
        editor.setPlainText(n.text)
        editor.setReadOnly(n.owner not in (None,p.coder))
        status = R.label(tr('只读 · 其他编码员','Read only · another coder') if editor.isReadOnly() else '')
        tools = NoteToolbar(d, p.app, editor, status)
        tools.set_note(n.key)
        v.addWidget(tools)
        v.addWidget(editor, 3)
        v.addWidget(status)
        editor.setFocus()
        if n.ref:
            quote = R.reader()
            quote.setPlainText(n.ref['seltext'])
            v.addWidget(quote)
            R.btn(v,tr('查看原文上下文','Read in context'),lambda:self.context(n))
        accept_buttons(d,v)
        if d.exec() and not editor.isReadOnly() and editor.toPlainText()!=n.text:
            value = editor.toPlainText()
            citations = tools.new_citations(n.text, value)
            linked, stale = M.store(p.app, p.conn, n, value, citations)
            M.sync_views(p.app,n,value)
            p.dialog.reload(p.dialog.current())
            if stale:
                W.QMessageBox.information(p, 'Memo', stale_message(stale))
            return linked
        return []

    def history(self):
        p = self.p
        if not p.flush():
            return
        n = p.active
        rows = p.conn.execute("""SELECT datetime(stamp,'localtime'),body,title,status FROM qc_revision
                              WHERE node=? ORDER BY id DESC""",(token(n.key),)).fetchall() if ready(p.conn) else []
        if not rows:
            W.QMessageBox.information(p,tr('修改历史','Revision history'),tr('暂无历史版本。','No earlier revisions.'))
            return
        d,v = modal(p,tr('修改历史 · 保存前的内容','History · previous versions'),650,490)
        pick = W.QComboBox()
        for stamp,body,title,state in rows:
            pick.addItem(stamp+(' · '+states()[state]+' · '+title if title else '')+' · '+R.compact(body,35))
        v.addWidget(pick)
        preview = R.reader()
        v.addWidget(preview)
        pick.currentIndexChanged.connect(lambda i:preview.setPlainText(rows[i][1]))
        preview.setPlainText(rows[0][1])
        if n.owner in (None,p.coder):
            R.btn(v,tr('将此版本正文恢复到编辑器','Restore this text to the editor'),d.accept)
        if d.exec():
            p.editor.setPlainText(rows[pick.currentIndex()][1])
            p.flush()

    def export(self,trail=False,counter=False):
        p = self.p
        if not p.flush():
            return
        n = p.active
        title = tr('反例汇总','Counterexamples') if counter else tr('关联路径','Memo trail') if trail else tr('分析材料','Evidence')
        path,fmt = W.QFileDialog.getSaveFileName(p,title,'Memo','Word (*.docx);;Markdown (*.md);;Text (*.txt)')
        if path and not R.Path(path).suffix:
            path += '.docx' if 'docx' in fmt else '.md' if '.md' in fmt else '.txt'
            if R.Path(path).exists() and not R.confirm(p,tr('覆盖已有文件','Replace file'),path):
                return
        if path:
            R.export_note(path,title+' · '+n.name,report(n.key,self.items,self.graph,trail,counter))

    def complete_links(self, key=None, parent=None):
        p = self.p
        if not p.flush():
            return []
        added, existing, missing = M.transact(p.app, p.conn, lambda db: complete_links(db, p.coder, key))
        self.graph = edges(p.conn)
        self.update()
        if p.active and added.get(p.active.key):
            self.fold.setChecked(True)
        count = sum(map(len, added.values()))
        message = tr(f'已检查 {len(added)} 条分析备忘录。新增 {count} 条关联，跳过已有的 {existing} 条。'
                     f'有 {missing} 处引用无法唯一匹配。',
                     f'Checked {len(added)} analyses. Added {count} links, skipped {existing} existing links. '
                     f'Unmatched or ambiguous citations: {missing}.')
        W.QMessageBox.information(parent or p, tr('补全关联', 'Complete links'), message)
        return added.get(key, [])

    def open_map(self):
        if self.p.flush():
            from .review_map import MemoMap
            MemoMap(self,self.p.active.key).exec()
