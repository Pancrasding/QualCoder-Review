"""Compact menu bar for the main Review window. Dialogs keep their system frame."""
import os
import sys
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W

Qt = C.Qt
Event = C.QEvent.Type


class CaptionButton(W.QToolButton):
    """Borderless Windows caption symbols, aligned to physical pixels at any DPI."""
    def __init__(self, parent, symbol, label):
        super().__init__(parent)
        self.setFixedSize(46, 32)
        self.setAutoRaise(True)
        self.setSymbol(symbol, label)

    def setSymbol(self, symbol, label):
        self.symbol = symbol
        self.setToolTip(label)
        self.setAccessibleName(label)
        self.update()

    def paintEvent(self, event):
        painter = G.QPainter(self)
        ink = self.palette().color(G.QPalette.ColorRole.WindowText)
        if self.underMouse() or self.isDown() or self.hasFocus():
            if self.symbol == 'close' and (self.underMouse() or self.isDown()):
                painter.fillRect(self.rect(), G.QColor('#b50d1b' if self.isDown() else '#c42b1c'))
                ink = G.QColor('white')
            else:
                tint = G.QColor(ink)
                tint.setAlpha(42 if self.isDown() else 24)
                painter.fillRect(self.rect(), tint)
        scale = self.devicePixelRatioF()
        painter.scale(1 / scale, 1 / scale)
        size = round(10 * scale)
        stroke = max(1, round(scale))
        painter.translate(round((self.width() * scale - size) / 2),
                          round((self.height() * scale - size) / 2))

        def outline(x, y, width):
            painter.fillRect(x, y, width, stroke, ink)
            painter.fillRect(x, y + width - stroke, width, stroke, ink)
            painter.fillRect(x, y, stroke, width, ink)
            painter.fillRect(x + width - stroke, y, stroke, width, ink)

        if self.symbol == 'minimize':
            painter.fillRect(0, (size - stroke) // 2, size, stroke, ink)
        elif self.symbol == 'maximize':
            outline(0, 0, size)
        elif self.symbol == 'restore':
            offset = round(2 * scale)
            side = size - offset
            outline(0, offset, side)
            painter.fillRect(offset, 0, side, stroke, ink)
            painter.fillRect(size - stroke, 0, stroke, side, ink)
            painter.fillRect(offset, 0, stroke, offset, ink)
            painter.fillRect(side, side - stroke, offset, stroke, ink)
        else:
            painter.setRenderHint(G.QPainter.RenderHint.Antialiasing)
            pen = G.QPen(ink, scale)
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            painter.setPen(pen)
            painter.drawLine(0, 0, size, size)
            painter.drawLine(size, 0, 0, size)
        painter.end()


def install(window, ui):
    ui.horizontalLayout.setContentsMargins(5, 3, 5, 3)
    bar = ui.menubar
    if sys.platform == 'darwin':
        bar.setNativeMenuBar(True)
    elif sys.platform == 'win32' and not os.getenv('QUALCODER_NATIVE_FRAME'):
        window.review_header = WindowHeader(window, bar)


class WindowHeader(C.QObject):
    """Use the existing menu and actions, preserving their shortcuts and state."""
    def __init__(self, window, bar):
        super().__init__(window)
        self.win, self.bar = window, bar
        window.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        bar.setNativeMenuBar(False)
        self.title = W.QLabel(bar)
        from .review_version import VERSION
        self.title.setText('QC Review ' + VERSION)
        self.title.setContentsMargins(8, 0, 12, 0)
        self.project = W.QLabel(bar)
        self.project.setTextFormat(Qt.TextFormat.PlainText)
        self.project.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.project.installEventFilter(self)
        self.title.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        bar.setCornerWidget(self.title, Qt.Corner.TopLeftCorner)
        controls = W.QWidget(bar)
        row = W.QHBoxLayout(controls)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        def button(symbol, text, callback):
            b = CaptionButton(controls, symbol, text)
            b.clicked.connect(callback)
            row.addWidget(b)
            return b

        button('minimize', _('Minimise'), window.showMinimized)
        self.max_button = button('maximize', _('Maximise'), self.toggle)
        button('close', _('Close'), window.close)
        bar.setCornerWidget(controls, Qt.Corner.TopRightCorner)
        bar.setMinimumHeight(32)
        self.controls = controls
        window.windowTitleChanged.connect(self.update_title)
        self.grips = []
        for dx, dy in ((-1,-1),(0,-1),(1,-1),(-1,0),(1,0),(-1,1),(0,1),(1,1)):
            grip = W.QWidget(window)
            grip.edges = Qt.Edge(0)
            if dx:
                grip.edges |= Qt.Edge.LeftEdge if dx < 0 else Qt.Edge.RightEdge
            if dy:
                grip.edges |= Qt.Edge.TopEdge if dy < 0 else Qt.Edge.BottomEdge
            grip.setCursor((Qt.CursorShape.SizeFDiagCursor if dx == dy else Qt.CursorShape.SizeBDiagCursor)
                           if dx and dy else (Qt.CursorShape.SizeHorCursor if dx else Qt.CursorShape.SizeVerCursor))
            grip.installEventFilter(self)
            self.grips.append((grip, dx, dy))
        window.installEventFilter(self)
        self.title.installEventFilter(self)
        bar.installEventFilter(self)
        self.align_menu()
        self.sync()

    def align_menu(self):
        # Qt anchors menu items to the top, even when the caption buttons
        # make the bar taller. Fill the row using the current font metrics.
        pad = max(3, (self.max_button.height() - self.bar.fontMetrics().height() + 1) // 2)
        if getattr(self, '_menu_pad', None) == pad:
            return
        self._menu_pad = pad
        self.bar.setStyleSheet(
            'QMenuBar::item { padding: %dpx 8px; border: none; background: transparent; }'
            'QMenuBar::item:selected, QMenuBar::item:pressed {'
            ' background: palette(highlight); color: palette(highlighted-text); }' % pad)

    def toggle(self):
        if self.win.isMaximized():
            self.win.showNormal()
        else:
            self.win.showMaximized()

    def update_title(self):
        text = self.win.windowTitle()
        self.title.setToolTip(text)
        name = text.partition(' · ')[2]
        # Centre on the whole window, moving only when a menu would overlap.
        edge = max([self.title.width()] + [self.bar.actionGeometry(a).right()
                                          for a in self.bar.actions() if a.isVisible()]) + 12
        right = self.bar.width() - self.controls.sizeHint().width() - 12
        metrics = self.project.fontMetrics()
        width = max(0, min(right - edge, metrics.horizontalAdvance(name) + 12))
        x = max(edge, min((self.bar.width() - width) // 2, right - width))
        self.project.setGeometry(x, 0, width, self.bar.height())
        self.project.setText(metrics.elidedText(name, Qt.TextElideMode.ElideMiddle, max(0, width - 6)))
        self.project.setToolTip(name)
        self.project.setVisible(bool(name) and width >= 32)

    def sync(self):
        self.update_title()
        w, h = self.win.width(), self.win.height()
        maximised = self.win.isMaximized()
        self.max_button.setSymbol('restore' if maximised else 'maximize',
                                  _('Restore') if maximised else _('Maximise'))
        for grip, dx, dy in self.grips:
            size = 7 if dx and dy else 3
            grip.setGeometry(7 if not dx else (0 if dx < 0 else w-size),
                             7 if not dy else (0 if dy < 0 else h-size),
                             size if dx else w-14, size if dy else h-14)
            grip.setVisible(not maximised and not self.win.isFullScreen())
            grip.raise_()

    def eventFilter(self, obj, event):
        kind = event.type()
        if obj is self.win:
            if kind in (Event.Resize, Event.Show, Event.WindowStateChange):
                self.sync()
        elif obj is self.bar and kind in (Event.Resize, Event.Show, Event.FontChange, Event.ActionChanged):
            if kind in (Event.FontChange, Event.Show):
                self.align_menu()
            self.update_title()
        elif kind in (Event.MouseButtonPress, Event.MouseButtonDblClick) and event.button() == Qt.MouseButton.LeftButton:
            handle = self.win.windowHandle()
            if not handle:
                return False
            if hasattr(obj, 'edges'):
                return handle.startSystemResize(obj.edges)
            if obj is self.bar and self.bar.actionAt(event.position().toPoint()):
                return False
            if kind == Event.MouseButtonDblClick:
                self.toggle()
                return True
            return handle.startSystemMove()
        return False
