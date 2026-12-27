"""Compact menu bar for the main Review window. Dialogs keep their system frame."""
import os
import sys
from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W

Qt = C.Qt
Event = C.QEvent.Type
Style = W.QStyle.StandardPixmap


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
        self.title.setMargin(5)
        self.title.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        bar.setCornerWidget(self.title, Qt.Corner.TopLeftCorner)
        controls = W.QWidget(bar)
        row = W.QHBoxLayout(controls)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        def button(icon, text, callback):
            b = W.QToolButton(controls)
            b.setAutoRaise(True)
            b.setFixedSize(44, 31)
            b.setToolTip(text)
            b.setAccessibleName(text)
            b.setIcon(window.style().standardIcon(icon))
            b.clicked.connect(callback)
            row.addWidget(b)
            return b

        button(Style.SP_TitleBarMinButton, _('Minimise'), window.showMinimized)
        self.max_button = button(Style.SP_TitleBarMaxButton, _('Maximise'), self.toggle)
        close = button(Style.SP_TitleBarCloseButton, _('Close'), window.close)
        close.setStyleSheet('QToolButton:hover {background:#df3540}')
        bar.setCornerWidget(controls, Qt.Corner.TopRightCorner)
        bar.setMinimumHeight(31)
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
        self.sync()

    def toggle(self):
        if self.win.isMaximized():
            self.win.showNormal()
        else:
            self.win.showMaximized()

    def update_title(self):
        text = self.win.windowTitle()
        # QMenuBar caches the width of its left corner during resize. A stable
        # width keeps long project titles out of the click area of the first menu.
        width = 290
        self.title.setFixedWidth(width)
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setText(self.title.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, max(0, width - 12)))
        self.title.setToolTip(text)

    def sync(self):
        self.update_title()
        w, h = self.win.width(), self.win.height()
        maximised = self.win.isMaximized()
        icon = Style.SP_TitleBarNormalButton if maximised else Style.SP_TitleBarMaxButton
        self.max_button.setIcon(self.win.style().standardIcon(icon))
        name = _('Restore') if maximised else _('Maximise')
        self.max_button.setToolTip(name)
        self.max_button.setAccessibleName(name)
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
