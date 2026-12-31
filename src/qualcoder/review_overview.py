"""A read-only projection of a single proposal batch, independent of project edges."""
from collections import defaultdict
from itertools import combinations
from html import escape
import hashlib
import json
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W
from .review_map import Canvas

POINT = C.QPointF
WIDE = 398
STEP = 46
INK = '#17334a'
STYLES = {
    'direct': ('#127b73', C.Qt.PenStyle.SolidLine),
    'shared': ('#7a59ac', C.Qt.PenStyle.DashLine),
    'compare': ('#b36516', C.Qt.PenStyle.DotLine),
    'copy': ('#647488', C.Qt.PenStyle.DashDotLine),
}


def metadata(file,raw):
    """Accept optional topic notes only for the exact batch they describe."""
    notes=file.parent/'themes'/file.name
    if not notes.is_file() or notes.is_symlink() or notes.stat().st_size>2000000:
        return {}
    try:
        extra=json.loads(notes.read_text(encoding='utf8'))
        if extra.get('digest')!=hashlib.sha256(raw).hexdigest():
            return {}
        for label,entries in extra['themes']:
            if not isinstance(label,str) or not all(type(k)==int and isinstance(s,str) for k,s in entries):
                return {}
        for a,b,why in extra.get('comparisons',[]):
            if type(a)!=int or type(b)!=int or not isinstance(why,str):
                return {}
        return extra
    except (OSError,ValueError,KeyError,AttributeError,TypeError,RecursionError):
        return {}


def topics(pack,rows):
    result={}
    for label,entries in pack.get('overview',{}).get('themes',[]):
        for key,short in entries:
            if key in rows:
                result[key]=(label,short)
    for key,row in rows.items():
        result.setdefault(key,(row.get('theme') or '未分主题',row['title']))
    return result


def links(pack,rows,refs,cross):
    """A single edge per pair. Co-citation alone is never treated as direct support."""
    edges={}
    sources=defaultdict(list)
    def add(a,b,mode,text,via=None):
        if a==b or a not in rows or b not in rows:
            return
        if not cross and refs[a]['fid']!=refs[b]['fid']:
            return
        edges.setdefault(tuple(sorted((a,b))),(a,b,mode,text,via))
    for a,row in rows.items():
        for b,kind,why in row['edges']:
            if b not in refs:
                continue
            if b in rows:
                same=all(refs[a][k]==refs[b][k] for k in ('fid','pos0','pos1'))
                add(a,b,'copy' if same else 'direct',why)
            elif cross or refs[b]['fid']==refs[a]['fid']:
                sources[b].append(a)
    for k,ids in sources.items():
        for a,b in combinations(ids,2):
            f=refs[k]
            add(a,b,'shared',f"共同引用 #{f['cid']} · 第 {f['line']} 行。两条追问可能有不同的解释。",k)
    if cross:
        for a,b,why in pack.get('overview',{}).get('comparisons',[]):
            add(a,b,'compare',why)
    return list(edges.values())


def label(parent,x,y,text,size,color=INK,bold=False,width=None):
    item=W.QGraphicsSimpleTextItem(parent)
    font=item.font()
    font.setPixelSize(size)
    font.setBold(bold)
    item.setFont(font)
    item.setBrush(G.QColor(color))
    if width:
        text=G.QFontMetrics(font).elidedText(text,C.Qt.TextElideMode.ElideRight,width)
    item.setText(text)
    item.setPos(x,y-item.boundingRect().height()/2)
    item.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton)
    return item


class Box(W.QGraphicsPathItem):
    def __init__(self,scene,x,y,w,h,color,radius=8,parent=None):
        path=G.QPainterPath()
        path.addRoundedRect(C.QRectF(0,0,w,h),radius,radius)
        super().__init__(path,parent)
        self.setPos(x,y)
        self.setPen(G.QPen(C.Qt.PenStyle.NoPen))
        self.setBrush(G.QColor(color))
        if parent is None:
            scene.addItem(self)
        self.setAcceptedMouseButtons(C.Qt.MouseButton.NoButton)


class Node(Box):
    def __init__(self,view,k,x,y):
        super().__init__(view.scene(),x,y,WIDE-88,38,'#ffffff',7)
        self.view,self.k=view,k
        self.setZValue(3)
        self.setAcceptedMouseButtons(C.Qt.MouseButton.LeftButton)
        self.setAcceptHoverEvents(True)
        self.setCursor(C.Qt.CursorShape.PointingHandCursor)
        owner=view.owner
        row,ref=owner.rows[k],owner.refs[k]
        self.setToolTip(escape(row['title']+'\n'+ref['codename']+' · 第 '+str(ref['line'])+' 行'))
        badge=Box(None,7,6,39,26,'#e8eff6',5,self)
        t=label(badge,0,13,ref['filename'].split('_')[0],13,'#385876',True,38)
        t.setX((39-t.boundingRect().width())/2)
        label(self,54,19,owner.topics[k][1],14,INK,False,200)
        label(self,258,19,f"#{ref['cid']}",12,'#5b6e81',True,49)
        self.highlight(False)

    def highlight(self,on):
        self.setPen(G.QPen(G.QColor('#13766e' if on else '#d4e1ec'),2 if on else 1))
        self.setBrush(G.QColor('#e3f6f1' if on else '#ffffff'))

    def hoverEnterEvent(self,event):
        self.view.highlight(self.k)

    def hoverLeaveEvent(self,event):
        self.view.highlight(None)

    def mousePressEvent(self,event):
        event.accept()
        self.view.owner.open_memo(self.k)


class Arc(W.QGraphicsPathItem):
    def __init__(self,view,edge):
        a,b,mode,why,via=edge
        self.edge,self.view=edge,view
        start,end=view.nodes[a].pos(),view.nodes[b].pos()
        right=mode in ('shared','compare')
        dx=WIDE-88 if right else 0
        s=start+POINT(dx,19)
        t=end+POINT(dx,19)
        path=G.QPainterPath(s)
        # Lanes for direct links on the left and comparison links on the right.
        if start.x()==end.x():
            reach=(1 if right else -1)*min(49,24+9*(abs(s.y()-t.y())/STEP-1))
            path.cubicTo(s+POINT(reach,0),t+POINT(reach,0),t)
        else:
            x=(s.x()+t.x())/2
            path.cubicTo(POINT(x,s.y()),POINT(x,t.y()),t)
        super().__init__(path)
        self.setToolTip(escape(view.owner.rows[a]['title']+' ↔ '+view.owner.rows[b]['title']+'\n'+why))
        self.setCursor(C.Qt.CursorShape.PointingHandCursor)
        self.setAcceptHoverEvents(True)
        self.setZValue(2)
        self.highlight(False)
        view.scene().addItem(self)

    def highlight(self,on):
        color,style=STYLES[self.edge[2]]
        self.setPen(G.QPen(G.QColor(color),3.6 if on else 2.3,style,C.Qt.PenCapStyle.RoundCap))

    def shape(self):
        stroke=G.QPainterPathStroker()
        stroke.setWidth(11)
        return stroke.createStroke(self.path())

    def hoverEnterEvent(self,event):
        self.view.highlight(None,self)

    def hoverLeaveEvent(self,event):
        self.view.highlight(None)

    def mousePressEvent(self,event):
        event.accept()
        a,b,mode,why,via=self.edge
        self.view.owner.open_memo(a,via or b)


class Overview(Canvas):
    def __init__(self,owner):
        super().__init__(W.QGraphicsScene(owner))
        self.owner=owner
        self.nodes,self.arcs={},[]
        self.setRenderHints(G.QPainter.RenderHint.Antialiasing|G.QPainter.RenderHint.TextAntialiasing)
        self.setBackgroundBrush(G.QColor('#edf3f7'))
        self.setDragMode(W.QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(W.QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setFrameShape(W.QFrame.Shape.NoFrame)

    def highlight(self,key,arc=None):
        selected=set()
        if key:
            selected.add(key)
        for item in self.arcs:
            a,b=item.edge[:2]
            active=item==arc or key in (a,b)
            item.highlight(active)
            if active:
                selected.update((a,b))
        for k,node in self.nodes.items():
            node.highlight(k in selected)

    def populate(self,keys,edges):
        self.nodes,self.arcs={},[]
        self.scene().clear()
        groups=defaultdict(list)
        for k,(name,_) in self.owner.topics.items():
            if k in keys:
                groups[name].append(k)
        if not groups:
            self.scene().addSimpleText('没有匹配的追问，请调整筛选条件。')
        cols=min(3,len(groups)) or 1
        panels=list(groups.items())
        y=12
        for start in range(0,len(panels),cols):
            chunk=panels[start:start+cols]
            height=56+STEP*max(len(ids) for name,ids in chunk)
            for col,(theme,ids) in enumerate(chunk):
                x=12+col*(WIDE+14)
                base=Box(self.scene(),x,y,WIDE,height,'#f9fbfd',12)
                base.setPen(G.QPen(G.QColor('#d5e0e9')))
                label(base,17,24,theme,16,INK,True,WIDE-95)
                label(base,WIDE-61,24,f'{len(ids)} 条',13,'#486678',True)
                for j,k in enumerate(ids):
                    self.nodes[k]=Node(self,k,x+44,y+46+j*STEP)
            y+=height+14
        for edge in edges:
            if edge[0] in keys and edge[1] in keys:
                self.arcs.append(Arc(self,edge))
        self.scene().setSceneRect(self.scene().itemsBoundingRect().adjusted(-10,-10,10,10))
        self.fit()

    def fit(self):
        self.resetTransform()
        rect=self.sceneRect()
        if rect.width() and rect.height():
            factor=min(1.25,(self.viewport().width()-4)/rect.width(),(self.viewport().height()-4)/rect.height())
            if factor>0:
                self.scale(factor,factor)
        self.centerOn(rect.center())

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.fit()
