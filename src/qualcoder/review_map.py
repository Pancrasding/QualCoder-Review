"""An opt-in, local neighbourhood view. Edges point from evidence to claim."""
import json
import math
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from . import research as R
from .review_analysis import tr, relations, states, content, token, parse, caption

COLORS = ['#597080','#147562','#2761a8','#86539c','#b33f34','#96600d']
Q = C.QPointF
FLAGS = W.QGraphicsItem.GraphicsItemFlag
ALIGN = C.Qt.AlignmentFlag


class Card(W.QGraphicsRectItem):
    def __init__(self, host, key):
        super().__init__(0,0,256,126)
        self.host,self.key = host,key
        self.setFlags(FLAGS.ItemIsMovable | FLAGS.ItemIsSelectable | FLAGS.ItemSendsGeometryChanges)
        self.setCursor(C.Qt.CursorShape.OpenHandCursor)
        self.setZValue(2)
        n = host.panel.items[key]
        self.setToolTip(R.escape(caption(n)+'\n'+content(n)))

    def itemChange(self, change, value):
        if change == self.GraphicsItemChange.ItemPositionHasChanged:
            for edge in self.host.incident.get(self.key,()):
                edge.place()
        return super().itemChange(change,value)

    def paint(self,p,option,widget=None):
        n = self.host.panel.items[self.key]
        primary = self.key == self.host.root
        ink = '#ffffff' if primary else '#18324b'
        accent = '#a9eddd' if primary else '#126c64'
        p.setBrush(G.QColor('#164258' if primary else '#ffffff'))
        p.setPen(G.QPen(G.QColor('#ef9e39' if self.isSelected() else '#a2bbce'),3 if self.isSelected() else 1))
        p.drawRoundedRect(self.rect().adjusted(1,1,-1,-1),9,9)
        f = p.font()
        def line(y,s,size,color,bold=False):
            f.setPixelSize(size)
            f.setBold(bold)
            p.setFont(f)
            p.setPen(G.QColor(color))
            p.drawText(13,y,G.QFontMetrics(f).elidedText(s,C.Qt.TextElideMode.ElideRight,229))
        label = n.kind if not n.ref else n.ref['filename']
        if n.stage is not None:
            label += '  ·  '+states()[n.stage]
        line(23,label,13,accent,True)
        line(49,n.ref['codename'] if n.ref else n.name,16,ink,True)
        f.setPixelSize(14)
        f.setBold(False)
        p.setFont(f)
        p.setPen(G.QColor(ink))
        text = ' '.join((n.text or (n.ref['seltext'] if n.ref else '') or tr('暂无笔记','No memo')).split())
        fm = G.QFontMetrics(f)
        for i in range(3):
            if not text:
                break
            if i==2:
                line(73+i*20,text,14,ink)
                break
            cut = min(230,len(text))
            while cut>1 and fm.horizontalAdvance(text[:cut])>228:
                cut-=1
            if cut < len(text) and text[cut].isascii() and text.rfind(' ',0,cut)>cut//2:
                cut = text.rfind(' ',0,cut)
            line(73+i*20,text[:cut],14,ink)
            text = text[cut:].strip()

    def mouseDoubleClickEvent(self,event):
        event.accept()
        self.host.defer(lambda:self.host.edit(self.key))


class Connection(W.QGraphicsLineItem):
    def __init__(self, host, a,b, edge):
        super().__init__()
        self.host,self.a,self.b = host,a,b
        _,kind,reason,_ = edge
        self.directed = kind not in (0,3)
        self.color = G.QColor(COLORS[kind])
        self.setPen(G.QPen(self.color,2))
        self.setToolTip(R.escape(reason or tr('双击修改关系','Double-click to edit relation')))
        self.tag = W.QGraphicsSimpleTextItem(relations(True)[kind],self)
        font = self.tag.font()
        font.setPixelSize(13)
        font.setBold(True)
        self.tag.setFont(font)
        self.tag.setBrush(self.color)
        self.tag.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton)
        self.setCursor(C.Qt.CursorShape.PointingHandCursor)
        self.place()

    def place(self):
        a,b = [self.host.cards[k].pos()+Q(128,63) for k in (self.a,self.b)]
        delta = b-a
        factor = max(abs(delta.x())/128,abs(delta.y())/63,2)
        self.prepareGeometryChange()
        self.setLine(C.QLineF(b-delta/factor,a+delta/factor))
        self.tag.setPos((a+b)/2-self.tag.boundingRect().center())

    def boundingRect(self):
        return super().boundingRect().adjusted(-48,-17,48,17)

    def shape(self):
        path = super().shape()
        path.addRect(self.tag.mapRectToParent(self.tag.boundingRect()).adjusted(-5,-3,5,3))
        return path

    def paint(self,p,option,widget=None):
        super().paint(p,option,widget)
        line = self.line()
        if self.directed and line.length()>20:
            u = line.unitVector()
            v = u.p2()-u.p1()
            w = Q(-v.y(),v.x())
            end = line.p2()
            p.setBrush(self.color)
            p.drawPolygon(G.QPolygonF([end,end-v*9+w*4,end-v*9-w*4]))
        p.setPen(C.Qt.PenStyle.NoPen)
        p.setBrush(G.QColor('#f3f7fa'))
        p.drawRoundedRect(self.tag.mapRectToParent(self.tag.boundingRect()).adjusted(-5,-2,5,2),4,4)

    def mouseDoubleClickEvent(self,event):
        event.accept()
        self.host.defer(lambda:self.host.relate(self.a,self.b))


class Canvas(W.QGraphicsView):
    def wheelEvent(self,event):
        factor = 1.12 if event.angleDelta().y()>0 else 1/1.12
        if 0.08 < self.transform().m11()*factor < 5:
            self.scale(factor,factor)
        event.accept()


class MemoMap(W.QDialog):
    def __init__(self,panel,key):
        super().__init__(panel.p)
        self.panel,self.root = panel,key
        self.setWindowTitle(tr('Memo 分析图','Memo map'))
        self.setWindowFlag(C.Qt.WindowType.WindowMaximizeButtonHint)
        self.resize(1180,730)
        from .review_sandbox import Sandbox, batches
        packs = list(batches(getattr(panel.p.app,'project_name','')))
        if packs:
            self.resize(1360,800)
            tabs = W.QTabWidget()
            W.QVBoxLayout(self).addWidget(tabs)
            manual = W.QWidget()
            tabs.addTab(manual,tr('项目关系','Project links'))
            self.sandbox = Sandbox(panel,packs,key[1] if key[0]=='excerpt' else None)
            self.sandbox.changed = lambda:self.render_nodes(self.positions())
            tabs.addTab(self.sandbox,tr('AI 沙盒','AI sandbox'))
            tabs.currentChanged.connect(lambda index: R.safe(self,self.sandbox.refresh) if index==1 else None)
            v = W.QVBoxLayout(manual)
        else:
            v = W.QVBoxLayout(self)
        row = R.box(v)
        self.title = R.label('')
        row.addWidget(self.title,1)
        R.btn(row,tr('＋ 关联','＋ Link'),self.add)
        self.complete_button = R.btn(row, tr('补全关联','Complete links'), self.complete_links,
                                     tr('补全中心分析备忘录的引用关联','Link citations in the central analysis'))
        R.btn(row,tr('展开','Expand'),self.expand)
        R.btn(row,tr('整理','Arrange'),self.arrange)
        R.btn(row,tr('适应窗口','Fit'),self.fit)
        R.btn(row,tr('保存视图…','Save view…'),self.save)
        R.btn(row,tr('打开视图…','Open view…'),self.load)
        R.btn(row,tr('导出 PNG…','Export PNG…'),self.export)
        self.scene = W.QGraphicsScene(self)
        self.canvas = Canvas(self.scene)
        self.canvas.setRenderHints(G.QPainter.RenderHint.Antialiasing | G.QPainter.RenderHint.TextAntialiasing)
        self.canvas.setBackgroundBrush(G.QColor('#f3f7fa'))
        self.canvas.setDragMode(W.QGraphicsView.DragMode.ScrollHandDrag)
        self.canvas.setTransformationAnchor(W.QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.canvas.setContextMenuPolicy(C.Qt.ContextMenuPolicy.CustomContextMenu)
        self.canvas.customContextMenuRequested.connect(lambda pos:R.safe(self,lambda:self.menu(pos)))
        v.addWidget(self.canvas,1)
        v.addWidget(R.label(tr('选中节点后展开或关联，未选中时操作中心条目。双击编辑，右键查看原文或隐藏。箭头从材料指向观点。布局需手动保存。',
                              'Select a node to expand or link, or use the central item. Double-click to edit. Right-click for context or hide. Arrows point to claims. Save layouts manually.')))
        self.name = ''
        self.cards = {}
        self.arrange([key,*panel.graph[key]])
        C.QTimer.singleShot(0,self.fit)

    def defer(self,fn):
        C.QTimer.singleShot(0,lambda:R.safe(self,fn))

    def selected(self):
        return next((it.key for it in self.scene.selectedItems() if isinstance(it,Card)), self.root)

    def positions(self):
        return {k:[c.x(),c.y()] for k,c in self.cards.items()}

    def complete_links(self):
        linked = self.panel.complete_links(self.root, self)
        if linked:
            self.expand(linked, origin=self.root)

    def render_nodes(self,positions):
        root = self.panel.items[self.root]
        self.complete_button.setVisible(root.stage is not None and root.owner == self.panel.p.coder)
        self.incident = {}
        self.cards = {}
        self.scene.clear()
        self.title.setText(R.compact(self.panel.items[self.root].name,42))
        for k,(x,y) in positions.items():
            if k in self.panel.items:
                card = self.cards[k] = Card(self,k)
                self.incident[k] = []
                self.scene.addItem(card)
                card.setPos(x,y)
        for k in self.cards:
            for other,edge in self.panel.graph[k].items():
                if other in self.cards and not edge[3]:
                    item = Connection(self,k,other,edge)
                    self.scene.addItem(item)
                    self.incident[k].append(item)
                    self.incident[other].append(item)
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-900,-800,900,800))

    def arrange(self,keys=None):
        rest = [k for k in (keys or self.cards) if k!=self.root and k in self.panel.items]
        points = {self.root:[0,0]}
        for i,k in enumerate(rest):
            col = i%2
            rows = (len(rest)+1-col)//2
            points[k] = [445 if col else -445, (i//2-(rows-1)/2)*185]
        self.render_nodes(points)
        self.fit()

    def fit(self):
        self.canvas.fitInView(self.scene.itemsBoundingRect().adjusted(-28,-35,28,35),C.Qt.AspectRatioMode.KeepAspectRatio)
        if self.canvas.transform().m11()>1.35:
            self.canvas.resetTransform()
            self.canvas.centerOn(self.cards[self.root])

    def expand(self, keys=None, origin=None):
        points = self.positions()
        origin = origin or self.selected()
        for k in (self.panel.graph[origin] if keys is None else keys):
            if k not in points and k in self.panel.items:
                point = self.cards[origin].pos()+Q(435,0)
                while any(abs(x-point.x())<285 and abs(y-point.y())<150 for x,y in points.values()):
                    point += Q(0,185)
                points[k] = [point.x(),point.y()]
        self.render_nodes(points)
        self.fit()

    def edit(self,key):
        linked = self.panel.edit_item(key)
        if linked:
            self.expand(linked, origin=key)
        else:
            self.render_nodes(self.positions())

    def relate(self,a,b,remove=False):
        self.panel.edit_edge(a,b,remove)
        self.render_nodes(self.positions())

    def add(self):
        targets = self.panel.link(self.selected())
        if targets:
            self.expand(targets)

    def menu(self,pos):
        item = self.canvas.itemAt(pos)
        if not item:
            return
        if item.parentItem():
            item=item.parentItem()
        menu = W.QMenu(self)
        if isinstance(item,Connection):
            edit = menu.addAction(tr('编辑关系…','Edit relation…'))
            unlink = menu.addAction(tr('解除关联','Unlink'))
            choice = menu.exec(self.canvas.viewport().mapToGlobal(pos))
            if choice:
                self.relate(item.a,item.b,choice==unlink)
            return
        self.scene.clearSelection()
        item.setSelected(True)
        key = item.key
        menu.addAction(tr('展开关联','Expand links'),lambda:self.defer(self.expand))
        menu.addAction(tr('添加关联…','Add links…'),lambda:self.defer(self.add))
        n = self.panel.items[key]
        if n.ref:
            menu.addAction(tr('原文上下文…','Read in context…'),lambda:self.defer(lambda:self.panel.context(n)))
        if key!=self.root:
            def hide():
                points = self.positions()
                points.pop(key)
                self.render_nodes(points)
            menu.addAction(tr('从视图隐藏','Hide in this view'),lambda:self.defer(hide))
        menu.exec(self.canvas.viewport().mapToGlobal(pos))

    def save(self):
        title = tr('保存视图','Save view')
        name,ok = W.QInputDialog.getText(self,title,tr('视图名称','View name'),text=self.name or self.panel.items[self.root].name)
        name = name.strip()
        if not ok or not name:
            return
        if name in self.views() and W.QMessageBox.question(self,title,tr('替换同名视图？','Replace this view?'))!=W.QMessageBox.StandardButton.Yes:
            return
        points = json.dumps({token(k):v for k,v in self.positions().items()})
        self.panel.save(lambda db:db.execute('INSERT OR REPLACE INTO qc_map VALUES (?,?,?)',(name,token(self.root),points)))
        self.name = name
        self.setWindowTitle(tr('Memo 分析图 · ','Memo map · ')+name)

    def views(self):
        from .review_analysis import ready
        db = self.panel.p.conn
        return {name:(parse(root),data) for name,root,data in db.execute(
            'SELECT name,focus,positions FROM qc_map ORDER BY name') if parse(root) in self.panel.items} if ready(db) else {}

    def load(self):
        views = self.views()
        if not views:
            W.QMessageBox.information(self,'Memo',tr('暂无已保存的视图。','No saved views yet.'))
            return
        name,ok = W.QInputDialog.getItem(self,tr('打开视图','Open view'),tr('视图名称','View name'),list(views),0,False)
        if ok:
            root,data = views[name]
            points = {parse(k):v for k,v in json.loads(data).items()
                      if len(v)==2 and all(math.isfinite(i) for i in v)}
            points.setdefault(root,[0,0])
            self.root,self.name = root,name
            self.setWindowTitle(tr('Memo 分析图 · ','Memo map · ')+name)
            self.render_nodes(points)
            self.fit()

    def export(self):
        path,_ = W.QFileDialog.getSaveFileName(self,tr('导出分析图','Export map'),'Memo.png','PNG (*.png)')
        if path:
            if not self.image().save(path,'PNG'):
                raise OSError(tr('无法保存图片。','Could not save the image.'))

    def image(self):
        rect = self.scene.itemsBoundingRect().adjusted(-30,-30,30,30)
        factor = min(2,5000/max(rect.width(),rect.height()))
        img = G.QImage(max(1,int(rect.width()*factor)),max(1,int(rect.height()*factor)),G.QImage.Format.Format_RGB32)
        img.fill(G.QColor('#f3f7fa'))
        p = G.QPainter(img)
        try:
            p.setRenderHints(self.canvas.renderHints())
            self.scene.render(p,C.QRectF(img.rect()),rect)
        finally:
            p.end()
        return img
