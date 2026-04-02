"""
AI Voice Input - 系统托盘模块
使用 PyQt6 实现托盘图标和悬浮球
"""

import sys
import os
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QWidget
from PyQt6.QtCore import Qt, QTimer, QPoint, pyqtSignal
from PyQt6.QtGui import QIcon, QAction, QPainter, QColor, QFont, QMouseEvent


class TrayIcon:
    """系统托盘图标"""

    # 信号
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal()
    quit_requested = pyqtSignal()

    def __init__(self, app: QApplication):
        self.app = app
        self.is_recording = False

        # 创建托盘图标
        self.tray = QSystemTrayIcon()

        # 设置图标
        self.tray.setIcon(self._create_icon(is_recording=False))

        # 创建菜单
        menu = QMenu()

        self.status_action = QAction("🎤 就绪", self.app)
        self.status_action.setEnabled(False)
        menu.addAction(self.status_action)

        menu.addSeparator()

        self.toggle_action = QAction("▶️ 开始录音", self.app)
        self.toggle_action.triggered.connect(self._toggle_recording)
        menu.addAction(self.toggle_action)

        menu.addSeparator()

        quit_action = QAction("🚪 退出", self.app)
        quit_action.triggered.connect(self._quit)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)

        # 点击托盘图标
        self.tray.activated.connect(self._on_activated)

        # 状态更新定时器
        self._update_timer = QTimer()
        self._update_timer.timeout.connect(self._update_status)

    def _create_icon(self, is_recording: bool) -> QIcon:
        """创建图标"""
        from PyQt6.QtGui import QPixmap
        from PyQt6.QtCore import QSize

        size = 64
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 颜色
        if is_recording:
            color = QColor(220, 60, 60)  # 红色
        else:
            color = QColor(70, 130, 255)  # 蓝色

        # 画圆
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(4, 4, size - 8, size - 8)

        # 画麦克风符号
        painter.setFont(QFont("Apple Color Emoji", 24))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "🎤")

        painter.end()
        return QIcon(pixmap)

    def show(self) -> None:
        """显示托盘"""
        self.tray.show()
        self._update_timer.start(500)  # 每500ms更新状态

    def _toggle_recording(self) -> None:
        """切换录音状态"""
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self) -> None:
        """开始录音"""
        self.is_recording = True
        self.tray.setIcon(self._create_icon(is_recording=True))
        self.status_action.setText("🔴 录音中...")
        self.toggle_action.setText("⏹️ 停止录音")

        if TrayIcon.recording_started:
            TrayIcon.recording_started.emit()

    def stop_recording(self) -> None:
        """停止录音"""
        self.is_recording = False
        self.tray.setIcon(self._create_icon(is_recording=False))
        self.status_action.setText("🎤 就绪")
        self.toggle_action.setText("▶️ 开始录音")

        if TrayIcon.recording_stopped:
            TrayIcon.recording_stopped.emit()

    def _on_activated(self, reason) -> None:
        """托盘图标被点击"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._toggle_recording()

    def _update_status(self) -> None:
        """更新状态"""
        if self.is_recording:
            # 闪烁效果
            self.tray.setIcon(self._create_icon(is_recording=True))

    def _quit(self) -> None:
        """退出"""
        if TrayIcon.quit_requested:
            TrayIcon.quit_requested.emit()
        self.app.quit()

    def show_message(self, title: str, message: str) -> None:
        """显示消息"""
        self.tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 3000)


class FloatingBall(QWidget):
    """悬浮球（独立窗口）"""

    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.resize(80, 80)
        self._move_to_corner()

        self.is_recording = False
        self.dragging = False
        self.drag_position = QPoint()

        # 动画
        self.pulse_angle = 0
        self.pulse_timer = QTimer()
        self.pulse_timer.timeout.connect(self._pulse)

        self.setMouseTracking(True)

    def _move_to_corner(self) -> None:
        """移动到右下角"""
        screen = self.screen()
        if screen:
            geo = screen.geometry()
            x = geo.width() - self.width() - 20
            y = geo.height() - self.height() - 20
            self.move(x, y)

    def _pulse(self) -> None:
        """脉冲动画"""
        self.pulse_angle = (self.pulse_angle + 10) % 360
        self.update()

    def paintEvent(self, event) -> None:
        """绘制"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx = int(self.width() / 2)
        cy = int(self.height() / 2)
        radius = int(min(self.width(), self.height()) / 2 - 5)

        # 录音波纹
        if self.is_recording:
            for i in range(3):
                progress = (self.pulse_angle + i * 40) % 360 / 360
                wave_radius = int(radius + progress * 15)
                alpha = int(100 * (1 - progress))
                painter.setPen(QColor(220, 60, 60, alpha))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(cx - wave_radius, cy - wave_radius, wave_radius * 2, wave_radius * 2)

        # 阴影
        painter.setBrush(QColor(0, 0, 0, 60))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(cx - radius + 3, cy - radius + 3, radius * 2, radius * 2)

        # 主球体
        if self.is_recording:
            color = QColor(220, 60, 60)
        else:
            color = QColor(70, 130, 255)

        painter.setBrush(color)
        painter.drawEllipse(cx - radius, cy - radius, radius * 2, radius * 2)

        # 高光
        highlight = QColor(255, 255, 255, 40)
        painter.setBrush(highlight)
        painter.drawEllipse(cx - int(radius * 0.6), cy - int(radius * 0.6), int(radius * 0.4), int(radius * 0.4))

        # 图标文字 - 使用emoji
        painter.setFont(QFont("Apple Color Emoji", 28))
        painter.setPen(QColor(255, 255, 255))
        icon = "🔴" if self.is_recording else "🎤"
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, icon)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """鼠标按下"""
        if event.button() == Qt.MouseButton.LeftButton:
            # 点击主体区域，切换录音
            self._toggle_recording()
        elif event.button() == Qt.MouseButton.RightButton:
            # 右键菜单
            self._show_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """鼠标移动"""
        if self.dragging:
            self.move(event.globalPosition().toPoint() - self.drag_position)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """鼠标释放"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False

    def _toggle_recording(self) -> None:
        """切换录音"""
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self) -> None:
        """开始录音"""
        self.is_recording = True
        self.pulse_timer.start(50)
        self.update()

        if FloatingBall.recording_started:
            FloatingBall.recording_started.emit()

    def stop_recording(self) -> None:
        """停止录音"""
        self.is_recording = False
        self.pulse_timer.stop()
        self.update()

        if FloatingBall.recording_stopped:
            FloatingBall.recording_stopped.emit()

    def _show_menu(self, pos) -> None:
        """显示菜单"""
        from PyQt6.QtWidgets import QMenu

        menu = QMenu(self)

        if self.is_recording:
            action = QAction("停止录音", self)
            action.triggered.connect(self.stop_recording)
        else:
            action = QAction("开始录音", self)
            action.triggered.connect(self.start_recording)
        menu.addAction(action)

        menu.addSeparator()

        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.close)
        menu.addAction(quit_action)

        menu.exec(pos)

    def enterEvent(self, event) -> None:
        """鼠标进入"""
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def leaveEvent(self, event) -> None:
        """鼠标离开"""
        self.setCursor(Qt.CursorShape.ArrowCursor)


def create_tray(app: QApplication) -> TrayIcon:
    """创建托盘"""
    return TrayIcon(app)


def create_floating_ball() -> FloatingBall:
    """创建悬浮球"""
    return FloatingBall()
