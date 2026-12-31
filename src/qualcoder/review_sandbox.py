"""Read local, versioned Codex proposals separately from the project graph."""
from pathlib import Path
import hashlib
import json
from html import escape

from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from . import review_analysis as A
from . import research as R
from .review_map import Canvas
from . import review_overview as O
from .ai_memo import extract_ai_memo

GROUPS = ['已有回应', '部分回应', '对照或反例', '仍需追问']
COLORS = ['#047667', '#2063a6', '#a34822', '#805394']
LABELS = ['相关', '支持', '补充', '对照', '反例', '延伸']


def folder():
    return Path.home()/'.qualcoder'/'codex-proposals'/'maps'


def signature(ref):
    vals = [ref['filename'], ref['cid'], ref['pos0'], ref['pos1'], ref['owner'], ref['seltext'],
            extract_ai_memo(ref['codename']), extract_ai_memo(ref['memo'])]
    return hashlib.sha256(json.dumps(vals, ensure_ascii=False).encode()).hexdigest()


def valid(pack):
    if pack.get('schema') != 1 or not isinstance(pack.get('label'), str):
        return False
    refs, seen = pack['refs'], set()
    for key,(line,digest) in refs.items():
        if not key.isdecimal() or not isinstance(line,int) or line<1 or len(digest)!=64:
            return False
    for row in pack['rows']:
        key = row['id']
        if type(key)!=int or key in seen or str(key) not in refs or type(row['group'])!=int or row['group'] not in range(4):
            return False
        if not all(isinstance(row[k],str) for k in ('title','body','ask')):
            return False
        seen.add(key)
        for k,kind,why in row['edges']:
            if type(k)!=int or k==key or str(k) not in refs or type(kind)!=int or kind not in range(6) or not isinstance(why,str):
                return False
    return bool(seen)


def batches(name):
    name = str(name).strip()
    if name.lower().endswith('.qda'):
        name = name[:-4]
    for file in sorted(folder().glob('*.json'),reverse=True):
        try:
            if file.is_symlink() or file.stat().st_size>8000000:
                continue
            raw = file.read_bytes()
            pack = json.loads(raw)
            if pack['project']==name and pack['batch']==file.stem and valid(pack):
                pack['overview']=O.metadata(file,raw)
                yield pack
        except (ValueError, KeyError, TypeError, AttributeError, OSError, RecursionError):
            continue


def matching(db,pack):
    # Resolve IDs against current visible excerpts, even when the summary is filtered.
    result = {}
    for key,(line,digest) in pack['refs'].items():
        if len(key)>18:
            continue
        rows = R.rows(db, """SELECT t.*, c.name codename, s.name filename
            FROM code_text_visible t JOIN code_name c ON c.cid=t.cid JOIN source s ON s.id=t.fid
            WHERE t.ctid=?""",(int(key),))
        if rows and signature(rows[0])==digest:
            result[int(key)] = dict(rows[0],line=line)
    return result


def adopt(db,pack,a,b,kind,reason):
    refs = matching(db,pack)
    if a not in refs or b not in refs or a==b or not reason.strip() or kind not in range(6):
        raise ValueError('来源已变动或理由为空，请重新核对。')
    if not any(row['id']==a and any(e[0]==b for e in row['edges']) for row in pack['rows']):
        raise ValueError('这条关系不在本批次中。')
    source,target = ('excerpt',a),('excerpt',b)
    if target in A.edges(db)[source]:
        raise ValueError('项目已有关联，保留原方向和理由。')
    if same_span(refs[a],refs[b]):
        raise ValueError('相同原文不重复采纳。')
    reason = reason.strip() + '\n〔AI 建议 · 手动确认 · '+pack['batch']+'〕'
    A.connect(db,source,[target],kind,reason)


def same_span(a,b):
    return all(a[k]==b[k] for k in ('fid','pos0','pos1'))


def loc(ref):
    return f"{ref['filename'].split('_')[0]}  ·  第 {ref['line']} 行  ·  #{ref['cid']}"


class Tile(W.QGraphicsRectItem):
    def __init__(self,host,key,x,y,header,title,sub,primary=False):
        super().__init__(0,0,262,96)
        self.host,self.key = host,key
        self.setPos(x,y)
        self.setCursor(C.Qt.CursorShape.PointingHandCursor)
        self.setToolTip(escape(title+'\n'+sub))
        self.setBrush(G.QColor('#154354' if primary else '#ffffff'))
        for line,top,size,bold,color in [(header,8,12,True,'#167563'),(title,33,15,True,'#1b3245'),
                                         (sub,63,13,False,'#4a5d71')]:
            label = W.QGraphicsSimpleTextItem(self)
            font = label.font()
            font.setPixelSize(size)
            font.setBold(bold)
            label.setFont(font)
            label.setText(G.QFontMetrics(font).elidedText(' '.join(line.split()), C.Qt.TextElideMode.ElideRight,238))
            label.setBrush(G.QColor(('#a2eddc' if top==8 else 'white') if primary else color))
            label.setPos(11,top)
            label.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton)
        host.tiles[key]=self
        host.scene.addItem(self)

    def mousePressEvent(self,event):
        self.host.inspect(self.key)
        event.accept()


class Sandbox(W.QWidget):
    def __init__(self,panel,packs,initial=None,live=None):
        super().__init__()
        self.panel,self.packs,self.live=panel,packs,live
        self.refs,self.tiles,self.current,self.selected={}, {},None,None
        outer=W.QVBoxLayout(self)
        outer.setContentsMargins(4,6,4,3)
        line=R.box(outer)
        self.batch=W.QComboBox()
        for pack in packs:
            stamp=pack['batch']
            self.batch.addItem(f"{pack['label']}  ·  {stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}  {stamp[9:11]}:{stamp[11:13]}:{stamp[13:]}")
        self.case=W.QComboBox()
        self.theme=W.QComboBox()
        self.group=W.QComboBox()
        self.search=W.QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText('搜索问题、Memo、编码或编号')
        for widget in (self.batch,self.case,self.theme,self.group,self.search):
            line.addWidget(widget)
        self.cross=W.QCheckBox('跨访谈对照')
        line.addWidget(self.cross)
        R.btn(line,'重置',self.reset_filters)
        R.btn(line,'适应窗口',self.fit_active)
        nav=R.box(outer)
        self.modes=W.QButtonGroup(self)
        for idx,title in enumerate(('关联总览','单条追问')):
            button=W.QPushButton(title)
            button.setAutoDefault(False)
            button.setCheckable(True)
            button.setStyleSheet("QPushButton{padding:5px 14px;border:1px solid #afbfcc;border-radius:4px;background:white;color:#20425a} QPushButton:checked{background:#154354;color:white;border-color:#154354}")
            self.modes.addButton(button,idx)
            nav.addWidget(button)
        self.modes.button(0).setChecked(True)
        self.modes.idClicked.connect(self.mode)
        self.status=R.label('')
        self.summary=R.label('')
        self.summary.setTextFormat(C.Qt.TextFormat.RichText)
        self.restore_filter=None
        nav.addWidget(self.status,1)
        nav.addWidget(self.summary,1)
        self.stack=W.QStackedWidget()
        self.overview=O.Overview(self)
        self.stack.addWidget(self.overview)
        split=W.QSplitter()
        self.list=W.QListWidget()
        self.list.setMinimumWidth(165)
        self.list.setTextElideMode(C.Qt.TextElideMode.ElideRight)
        self.scene=W.QGraphicsScene(self)
        self.canvas=Canvas(self.scene)
        self.canvas.setRenderHints(G.QPainter.RenderHint.Antialiasing|G.QPainter.RenderHint.TextAntialiasing)
        self.canvas.setBackgroundBrush(G.QColor('#f1f6fa'))
        self.canvas.setDragMode(W.QGraphicsView.DragMode.ScrollHandDrag)
        self.canvas.setTransformationAnchor(W.QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        right=W.QWidget()
        box=W.QVBoxLayout(right)
        box.setContentsMargins(3,0,0,0)
        self.info=W.QTextBrowser()
        self.info.setOpenLinks(False)
        self.info.anchorClicked.connect(lambda url:self.jump(int(url.path())))
        box.addWidget(self.info,1)
        foot=R.box(box)
        self.context=R.btn(foot,'原文上下文',self.show_context)
        self.copy=R.btn(foot,'复制建议',self.copy_note)
        self.apply=R.btn(foot,'手动采纳此线…',self.confirm)
        self.apply.setVisible(panel is not None)
        for w in (self.list,self.canvas,right):
            split.addWidget(w)
        split.setSizes([230,660,388])
        split.setStretchFactor(1,1)
        self.stack.addWidget(split)
        outer.addWidget(self.stack,1)
        self.hint=R.label('')
        outer.addWidget(self.hint)
        self.list.currentItemChanged.connect(lambda item,_: self.draw(item.data(256) if item else None))
        self.case.currentIndexChanged.connect(self.filter)
        self.theme.currentIndexChanged.connect(self.filter)
        self.group.currentIndexChanged.connect(self.filter)
        self.search.textChanged.connect(self.filter)
        self.cross.toggled.connect(self.filter)
        self.batch.currentIndexChanged.connect(self.load)
        self.load(0,initial)
        self.mode(0)

    def mode(self,index):
        self.modes.button(index).setChecked(True)
        self.stack.setCurrentIndex(index)
        self.status.setVisible(index==1)
        self.summary.setVisible(index==0)
        if index==0:
            if self.restore_filter is not None:
                f,t,g,s=self.restore_filter
                self.restore_filter=None
                with C.QSignalBlocker(self.case),C.QSignalBlocker(self.theme),C.QSignalBlocker(self.group),C.QSignalBlocker(self.search):
                    self.case.setCurrentIndex(f)
                    self.theme.setCurrentIndex(t)
                    self.group.setCurrentIndex(g)
                    self.search.setText(s)
                self.filter()
            self.hint.setText('点击追问展开编码和原文，悬停连线查看理由。主题分组只方便浏览，不代表组内所有 Memo 都有关联。')
        else:
            self.hint.setText('点「关联总览」返回原筛选。仅手动确认的建议线会写入项目。' if self.panel else
                              '沙盒只读预览 · 点「关联总览」返回原筛选。此窗口不会写入项目。')
            C.QTimer.singleShot(0,self.fit)

    def fit_active(self):
        if self.stack.currentIndex()==0:
            self.overview.fit()
        else:
            self.fit()

    def open_memo(self,k,other=None):
        for index in range(self.list.count()):
            if self.list.item(index).data(256)==k:
                self.list.setCurrentRow(index)
                self.draw(k)
                self.mode(1)
                self.list.scrollToItem(self.list.item(index))
                if other in self.tiles:
                    self.inspect(other)
                return True
        return False

    def reset_filters(self):
        self.restore_filter=None
        with C.QSignalBlocker(self.case),C.QSignalBlocker(self.theme),C.QSignalBlocker(self.group),C.QSignalBlocker(self.cross):
            self.case.setCurrentIndex(0)
            self.theme.setCurrentIndex(0)
            self.group.setCurrentIndex(0)
            self.cross.setChecked(False)
            with C.QSignalBlocker(self.search):
                self.search.clear()
        self.filter()

    def load(self,index,initial=None):
        self.restore_filter=None
        self.pack=pack=self.packs[index]
        self.refs=matching(self.panel.p.conn,pack) if self.panel else self.live
        self.rows={r['id']:r for r in pack['rows'] if r['id'] in self.refs}
        self.topics=O.topics(pack,self.rows)
        with C.QSignalBlocker(self.theme):
            self.theme.clear()
            self.theme.addItem('全部主题')
            for name in dict.fromkeys(n for n,_ in self.topics.values()):
                self.theme.addItem(name,name)
        self.graph=self.panel.graph if self.panel else {}
        with C.QSignalBlocker(self.case),C.QSignalBlocker(self.group),C.QSignalBlocker(self.search):
            self.search.clear()
            self.case.clear()
            self.case.addItem('全部访谈')
            for filename in dict.fromkeys(self.refs[i]['filename'] for i in self.rows):
                self.case.addItem(filename.split('_')[0],filename)
            self.group.clear()
            self.group.addItem('全部类型')
            for i,name in enumerate(GROUPS):
                self.group.addItem(name+'  '+str(sum(r['group']==i for r in self.rows.values())))
        self.current=initial
        self.filter()

    def refresh(self):
        if self.panel and self.panel.p.app.conn is self.panel.p.conn:
            self.panel.graph=A.edges(self.panel.p.conn)
            self.refs=matching(self.panel.p.conn,self.pack)
            self.rows={r['id']:r for r in self.pack['rows'] if r['id'] in self.refs}
            self.topics=O.topics(self.pack,self.rows)
            self.filter()

    def filter(self,*_):
        if self.sender() in (self.case,self.theme,self.group,self.search):
            self.restore_filter=None
        keep=self.current
        f=self.case.currentData()
        topic=self.theme.currentData()
        g=self.group.currentIndex()-1
        self.edges=O.links(self.pack,self.rows,self.refs,self.cross.isChecked())
        term=self.search.text().strip().casefold()
        with C.QSignalBlocker(self.list):
            self.list.clear()
            pick=0
            for i,r in self.rows.items():
                a=self.refs[i]
                if (f and a['filename']!=f) or (g>=0 and g!=r['group']) or (topic and self.topics[i][0]!=topic):
                    continue
                label=loc(a)+'\n'+r['title']
                if term and term not in (label+a['codename']+extract_ai_memo(a['memo'])+r['body']+''.join(self.topics[i])).casefold():
                    continue
                if i==keep:
                    pick=self.list.count()
                item=W.QListWidgetItem(label,self.list)
                item.setData(256,i)
                item.setToolTip(escape(GROUPS[r['group']]+' · '+r['title']))
                item.setForeground(G.QColor(COLORS[r['group']]))
                item.setSizeHint(C.QSize(100,max(56,self.list.fontMetrics().height()*2+12)))
            self.list.setCurrentRow(pick)
        keys={self.list.item(n).data(256) for n in range(self.list.count())}
        self.overview.populate(keys,self.edges)
        modes=[arc.edge[2] for arc in self.overview.arcs]
        counts=[f'<span style="color:{O.STYLES[m][0]}">{text} {modes.count(m)}</span>'
                for m,text in [('direct','━ 候选关联'),('shared','┄ 共同片段'),('copy','┄ 同源副本'),('compare','··· 跨访谈对照')]
                if m in modes]
        self.summary.setText('  ｜  '.join([f'<b>沙盒 · {len(keys)} / {len(self.pack["rows"])} 条</b>',*counts]))
        if missing:=len(self.pack['refs'])-len(self.refs):
            self.summary.setText(self.summary.text()+f'  ｜  {missing} 个片段已变化或不可见')
        self.draw(self.list.currentItem().data(256) if self.list.currentItem() else None)

    def jump(self,i):
        if i in self.rows:
            if self.open_memo(i):
                return
            if self.restore_filter is None:
                self.restore_filter=(self.case.currentIndex(),self.theme.currentIndex(),self.group.currentIndex(),self.search.text())
            self.current=i
            with C.QSignalBlocker(self.group),C.QSignalBlocker(self.search),C.QSignalBlocker(self.case),C.QSignalBlocker(self.theme):
                self.theme.setCurrentIndex(0)
                self.group.setCurrentIndex(0)
                self.case.setCurrentIndex(0)
                self.search.clear()
            self.filter()

    def existing(self,i):
        return self.graph.get(('excerpt',self.current),{}).get(('excerpt',i))

    def draw(self,i):
        self.current=i
        self.scene.clear()
        self.tiles={}
        self.info.clear()
        for btn in (self.apply,self.context,self.copy):
            btn.setEnabled(False)
        count=len(self.pack['rows'])
        missing=len(self.pack['refs'])-len(self.refs)
        msg=f'沙盒  ·  {self.list.count()} / {count} 条追问'
        if missing:
            msg+=f'    {missing} 个片段已变化或不可见，已隐藏'
        self.status.setText(msg)
        if i is None:
            self.info.setPlainText('没有匹配的追问。请检查筛选条件和项目版本。')
            return
        r=self.rows[i]
        a=self.refs[i]
        self.near={}
        self.comparisons=set()
        for k,kind,why in r['edges']:
            if k in self.refs:
                self.near[k]=(kind,why,False)
        for k,row in self.rows.items():
            for dest,kind,why in row['edges']:
                if dest==i and k not in self.near:
                    self.near[k]=(kind,why,True)
        for source,target,mode,why,_ in self.edges:
            if mode=='compare' and i in (source,target):
                k=target if source==i else source
                self.near[k]=(3,why,False)
                self.comparisons.add(k)
        cross=[k for k in self.near if self.refs[k]['fid']!=a['fid']]
        if cross and not self.cross.isChecked():
            for k in cross:
                self.near.pop(k)
            msg+=f'    另有 {len(cross)} 条跨访谈对照'
        self.status.setText(msg+'    ·    '+GROUPS[r['group']]+'    ·    '+str(len(self.near))+' 条关系')
        mid=(len(self.near)-1)*60
        Tile(self,i,0,mid,loc(a),r['title'],a['codename'],True)
        for index,(k,(kind,why,rev)) in enumerate(self.near.items()):
            b=self.refs[k]
            top=index*120
            exists=self.existing(k)
            label='项目已有' if exists else '同源副本' if same_span(a,b) else ('回链' if rev else LABELS[kind])
            color=G.QColor('#147565' if exists else '#627c9b')
            pen=G.QPen(color,1.8,C.Qt.PenStyle.SolidLine if exists else C.Qt.PenStyle.DashLine)
            path=G.QPainterPath(C.QPointF(262,mid+48))
            path.cubicTo(294,mid+48,289,top+48,324,top+48)
            path.lineTo(396,top+48)
            edge=self.scene.addPath(path,pen)
            edge.setToolTip(escape(why))
            text=self.scene.addSimpleText(label)
            font=text.font()
            font.setPixelSize(13)
            font.setBold(True)
            text.setFont(font)
            text.setBrush(color)
            text.setPos(354-text.boundingRect().width()/2,top+24)
            title=self.rows[k]['title'] if k in self.rows else b['codename']
            tag='跨访谈' if k in cross else '追问' if k in self.rows else '片段'
            Tile(self,k,396,top,tag+' · '+loc(b),title,b['seltext'])
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-14,-18,14,18))
        self.inspect(i)
        self.fit()

    def showEvent(self,event):
        super().showEvent(event)
        C.QTimer.singleShot(0,self.fit)

    def fit(self):
        if self.tiles:
            self.canvas.fitInView(self.scene.sceneRect(),C.Qt.AspectRatioMode.KeepAspectRatio)
            if self.canvas.transform().m11()>1.2:
                self.canvas.resetTransform()

    def inspect(self,k):
        self.selected=k
        for key,tile in self.tiles.items():
            tile.setPen(G.QPen(G.QColor('#c77a26' if k==key else '#b2c6d4'),3 if k==key else 1))
        i=self.current
        r=self.rows[i]
        def fmt(s):
            return escape(s or '').replace('\u2029','\n').replace('\n','<br>')
        def evidence(key):
            ref=self.refs[key]
            text=f'<p><b>{fmt(loc(ref))}</b><br>{fmt(ref["codename"])}</p>'
            if extract_ai_memo(ref['memo']).strip():
                text+='<p><b>片段 Memo</b><br>'+fmt(extract_ai_memo(ref['memo']))+'</p>'
            return text+'<p><b>原文</b><br>'+fmt(ref['seltext'])+'</p>'
        html=f'<b style="color:#277e79">AI 建议 · {GROUPS[r["group"]]}</b><h3>{fmt(r["title"])}</h3>'
        shared=''
        for a,b,mode,why,via in self.edges:
            if mode=='shared' and i in (a,b) and k in (i,via):
                target=b if a==i else a
                shared+=f'<p><b>共同片段 · #{self.refs[via]["cid"]}</b><br>另一条追问也引用了这段原文。<br><a href="{target}">{fmt(self.rows[target]["title"])} →</a></p>'
        self.apply.setEnabled(False)
        self.context.setEnabled(True)
        self.copy.setEnabled(True)
        if i==k:
            html+='<p>'+fmt(r['body'])+'</p><p><b>可继续问</b><br>'+fmt(r['ask'])+'</p>'
            html+=shared+'<hr>'+evidence(i)
        else:
            kind,why,rev=self.near[k]
            self.source,self.target=(k,i) if rev else (i,k)
            a,b=self.refs[self.source],self.refs[self.target]
            html+=f'<p><b>#{a["cid"]} · {A.relations()[kind]} · #{b["cid"]}</b><br>{fmt(why)}</p>'
            existing=self.existing(k)
            if existing:
                html+='<p><b>项目已有，保留原关系</b><br>'+fmt(A.relations(existing[3])[existing[1]]+' · '+existing[2])+'</p>'
            elif same_span(a,b):
                html+='<p>同一段原文的副本，不重复计为证据。</p>'
            elif k in self.comparisons:
                html+='<p>跨访谈对读提示，仅用于比较，不自动建立项目关系。</p>'
            elif self.panel:
                self.apply.setEnabled(True)
            if k in self.rows:
                html+=f'<p><a href="{k}">以这条追问为中心查看关联 →</a></p>'
            html+=shared+evidence(k)+'<hr><b>中心追问的来源</b>'+evidence(i)
        self.info.setHtml(html)

    def copy_note(self):
        i,k=self.current,self.selected
        r=self.rows[i]
        parts=[r['title'],r['body'],'可继续问 · '+r['ask'],loc(self.refs[i])]
        if i!=k:
            parts.extend([loc(self.refs[k]),self.near[k][1]])
        parts.append('〔AI 建议 · '+self.pack['batch']+'〕')
        W.QApplication.clipboard().setText('\n'.join(parts))

    def show_context(self):
        ref=self.refs[self.selected]
        if self.panel:
            from .review_memos import Note
            return self.panel.context(Note(('excerpt',self.selected),'片段',loc(ref),'',ref=ref))
        self.live_context(ref)

    def confirm(self):
        if not self.panel or self.current==self.selected or not self.apply.isEnabled():
            return
        a,b=self.source,self.target
        kind,why,_=self.near[self.selected]
        d=W.QDialog(self)
        d.setWindowTitle('手动采纳一条关系')
        d.resize(560,390)
        layout=W.QVBoxLayout(d)
        select=W.QComboBox()
        select.addItems(A.relations())
        select.setCurrentIndex(kind)
        for key in (a,b):
            ref=self.refs[key]
            label=W.QLabel(loc(ref)+'\n'+ref['codename'])
            label.setTextFormat(C.Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            layout.addWidget(label)
            if key==a:
                layout.addWidget(select)
        reason=W.QPlainTextEdit(why)
        layout.addWidget(reason)
        layout.addWidget(W.QLabel('仅把这两个片段之间的关系写入当前项目，附 AI 来源和批次。\n不会改动原 Memo，也不会采纳其余建议。'))
        foot=R.box(layout)
        foot.addStretch()
        cancel=R.btn(foot,'取消',d.reject)
        cancel.setDefault(True)
        save=R.btn(foot,'确认写入项目',d.accept)
        reason.textChanged.connect(lambda:save.setEnabled(bool(reason.toPlainText().strip())))
        if d.exec():
            if self.panel.p.app.settings['codername']!=self.panel.p.coder:
                raise ValueError('编码员已切换，请重新打开分析图。')
            self.panel.save(lambda db:adopt(db,self.pack,a,b,select.currentIndex(),reason.toPlainText()))
            self.graph=self.panel.graph
            self.panel.update()
            self.draw(self.current)
            self.inspect(b if self.current==a else a)
            self.changed()
