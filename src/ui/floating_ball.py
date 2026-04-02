"""
AI Voice Input - 悬浮球UI模块 (PyQt6)
支持点击录音、双击设置、右键菜单、系统托盘
"""

import os
import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QMenu,
    QSystemTrayIcon, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, QPoint, QTimer, QRect, pyqtSignal
from PyQt6.QtGui import (
    QPainter, QColor, QFont, QMouseEvent, QAction, QIcon, QPen, QBrush, QPainterPath
)
from typing import Callable, Optional


class FloatingBall(QWidget):
    """悬浮球控件"""

    # 信号定义
    recording_started = pyqtSignal()  # 录音开始信号
    recording_stopped = pyqtSignal()  # 录音停止信号
    settings_requested = pyqtSignal()  # 设置请求信号
    quit_requested = pyqtSignal()  # 退出请求信号

    def __init__(self):
        super().__init__()

        # 窗口设置
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # 尺寸和位置
        self.resize(80, 80)
        self.move_to_corner()

        # 状态
        self.is_recording = False
        self.dragging = False
        self.drag_position = QPoint()
        self.was_maximized = False

        # 动画定时器
        self.pulse_timer = QTimer()
        self.pulse_timer.timeout.connect(self._pulse_update)
        self.pulse_angle = 0
        self.pulse_radius = 0

        # 鼠标跟踪
        self.setMouseTracking(True)

        # 拖拽时鼠标样式
        self._drag_cursor = False

        # 初始化
        self._init_actions()

    def _init_actions(self) -> None:
        """初始化右键菜单动作"""
        # 这些会在有外部回调时设置
        pass

    def move_to_corner(self) -> None:
        """移动到屏幕右下角"""
        screen = QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.geometry()
            x = screen_geometry.width() - self.width() - 20
            y = screen_geometry.height() - self.height() - 20
            self.move(x, y)

    def paintEvent(self, event) -> None:
        """绘制悬浮球"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        center_x = self.width() / 2
        center_y = self.height() / 2
        radius = min(self.width(), self.height()) / 2 - 5

        # 录音波纹动画
        if self.is_recording and self.pulse_timer.isActive():
            self._draw_recording_waves(painter, center_x, center_y, radius)

        # 绘制阴影
        shadow_color = QColor(0, 0, 0, 60)
        painter.setBrush(shadow_color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(
            center_x - radius + 3,
            center_y - radius + 3,
            radius * 2,
            radius * 2
        )

        # 主球体
        if self.is_recording:
            # 录音中 - 渐变红色
            gradient_color = QColor(220, 60, 60)
        else:
            # 待机中 - 渐变蓝色
            gradient_color = QColor(70, 130, 255)

        painter.setBrush(gradient_color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(
            center_x - radius,
            center_y - radius,
            radius * 2,
            radius * 2
        )

        # 内阴影/高光
        highlight = QColor(255, 255, 255, 50)
        painter.setBrush(highlight)
        painter.drawEllipse(
            center_x - radius * 0.7,
            center_y - radius * 0.7,
            radius * 0.5,
            radius * 0.5
        )

        # 麦克风图标
        painter.setFont(QFont("SF Pro Display", 24, QFont.Weight.Bold))
        painter.setPen(QColor(255, 255, 255))
        icon_text = "🎤" if not self.is_recording else "⬤"
        painter.drawText(
            self.rect(),
            Qt.AlignmentFlag.AlignCenter,
            icon_text
        )

    def _draw_recording_waves(self, painter: QPainter, cx: float, cy: float, radius: float) -> None:
        """绘制录音波纹"""
        # 绘制同心圆波纹
        max_waves = 3
        for i in range(max_waves):
            wave_progress = (self.pulse_angle + i * 30) % 360 / 360
            wave_radius = radius + wave_progress * 20
            alpha = int(100 * (1 - wave_progress))

            pen = QPen(QColor(220, 60, 60, alpha))
            pen.setWidth(2)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(
                cx - wave_radius,
                cy - wave_radius,
                wave_radius * 2,
                wave_radius * 2
            )

    def _pulse_update(self) -> None:
        """脉冲动画更新"""
        self.pulse_angle = (self.pulse_angle + 5) % 360
        self.pulse_radius = (self.pulse_radius + 1) % 20
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """鼠标按下"""
        if event.button() == Qt.MouseButton.LeftButton:
            # 左键点击 - 开始/停止录音
            if event.position().y() < self.height() * 0.3:
                # 点击顶部区域，开始拖拽
                self.dragging = True
                self.drag_position = event.globalPosition().toPoint() - self.pos()
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
            else:
                # 点击主体区域，切换录音状态
                self._toggle_recording()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            # 右键菜单
            self._show_context_menu(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """鼠标移动"""
        if self.dragging:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """鼠标释放"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        """双击打开设置"""
        if event.button() == Qt.MouseButton.LeftButton:
            self._open_settings()
            event.accept()

    def _toggle_recording(self) -> None:
        """切换录音状态"""
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self) -> None:
        """开始录音状态"""
        self.is_recording = True
        self.pulse_timer.start(50)  # 每50ms更新一次
        self.update()

        # 发送信号
        if FloatingBall.recording_started:
            FloatingBall.recording_started.emit()

    def stop_recording(self) -> None:
        """停止录音状态"""
        self.is_recording = False
        self.pulse_timer.stop()
        self.update()

        # 发送信号
        if FloatingBall.recording_stopped:
            FloatingBall.recording_stopped.emit()

    def _show_context_menu(self, pos: QPoint) -> None:
        """显示右键菜单"""
        menu = QMenu(self)

        # 录音/停止动作
        if self.is_recording:
            stop_action = QAction("停止录音", self)
            stop_action.triggered.connect(self.stop_recording)
            menu.addAction(stop_action)
        else:
            start_action = QAction("开始录音", self)
            start_action.triggered.connect(self.start_recording)
            menu.addAction(start_action)

        menu.addSeparator()

        # 设置动作
        settings_action = QAction("设置...", self)
        settings_action.triggered.connect(self._open_settings)
        menu.addAction(settings_action)

        menu.addSeparator()

        # 退出动作
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self._quit_app)
        menu.addAction(quit_action)

        menu.exec(pos)

    def _open_settings(self) -> None:
        """打开设置面板"""
        if FloatingBall.settings_requested:
            FloatingBall.settings_requested.emit()

    def _quit_app(self) -> None:
        """退出应用"""
        if FloatingBall.quit_requested:
            FloatingBall.quit_requested.emit()

    def enterEvent(self, event) -> None:
        """鼠标进入"""
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def leaveEvent(self, event) -> None:
        """鼠标离开"""
        if not self.dragging:
            self.setCursor(Qt.CursorShape.ArrowCursor)


class SystemTray:
    """系统托盘管理器"""

    def __init__(self, parent: QWidget = None):
        self.app = QApplication.instance()
        self.tray: Optional[QSystemTrayIcon] = None
        self.parent = parent

        # 信号回调
        self.on_show_ball: Optional[Callable] = None
        self.on_quit: Optional[Callable] = None

    def create(self, icon_path: str = None) -> QSystemTrayIcon:
        """创建系统托盘"""
        self.tray = QSystemTrayIcon(self.parent)

        # 设置图标
        if icon_path and os.path.exists(icon_path):
            self.tray.setIcon(QIcon(icon_path))
        else:
            # 使用默认图标
            self.tray.setIcon(self._create_default_icon())

        # 创建托盘菜单
        menu = QMenu()

        show_action = QAction("显示悬浮球", self.parent)
        show_action.triggered.connect(self._show_floating_ball)
        menu.addAction(show_action)

        menu.addSeparator()

        quit_action = QAction("退出", self.parent)
        quit_action.triggered.connect(self._quit_app)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)

        # 点击托盘图标
        self.tray.activated.connect(self._on_tray_activated)

        self.tray.show()
        return self.tray

    def _create_default_icon(self) -> QIcon:
        """创建默认图标"""
        from PyQt6.QtGui import QPixmap, QPainter

        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 绘制圆形
        painter.setBrush(QColor(70, 130, 255))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(8, 8, 48, 48)

        # 绘制麦克风符号
        painter.setFont(QFont("SF Pro Display", 20))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "🎤")

        painter.end()
        return QIcon(pixmap)

    def _on_tray_activated(self, reason) -> None:
        """托盘图标被点击"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_floating_ball()
        elif reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._show_floating_ball()

    def _show_floating_ball(self) -> None:
        """显示悬浮球"""
        if self.on_show_ball:
            self.on_show_ball()

    def _quit_app(self) -> None:
        """退出应用"""
        if self.on_quit:
            self.on_quit()

    def show_message(self, title: str, message: str) -> None:
        """显示托盘消息"""
        if self.tray:
            self.tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 3000)

    def set_tooltip(self, tooltip: str) -> None:
        """设置托盘提示"""
        if self.tray:
            self.tray.setToolTip(tooltip)


def create_floating_ball() -> FloatingBall:
    """创建悬浮球"""
    ball = FloatingBall()
    ball.show()
    return ball


def create_tray(parent: QWidget = None) -> SystemTray:
    """创建系统托盘"""
    return SystemTray(parent)


# 测试代码
if __name__ == "__main__":
    app = QApplication(sys.argv)

    ball = create_floating_ball()

    print("🧪 悬浮球测试")
    print("  单击: 开始/停止录音")
    print("  双击: 打开设置")
    print("  右键: 菜单")
    print("  拖拽顶部: 移动位置")
    print("\n关闭窗口退出测试")

    sys.exit(app.exec())