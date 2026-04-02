#!/usr/bin/env python3
"""
AI Voice Input - UI启动器
启动托盘图标和悬浮球
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from PyQt6.QtWidgets import QApplication
from src.ui.tray_manager import create_tray, create_floating_ball


class VoiceInputUI:
    def __init__(self, app: QApplication):
        self.app = app

        # 创建托盘
        self.tray = create_tray(app)

        # 创建悬浮球
        self.ball = create_floating_ball()

    def show(self) -> None:
        """显示UI"""
        self.tray.show()
        self.ball.show()

    def start_recording(self) -> None:
        """开始录音"""
        self.tray.start_recording()
        self.ball.start_recording()

    def stop_recording(self) -> None:
        """停止录音"""
        self.tray.stop_recording()
        self.ball.stop_recording()

    def set_on_recording_started(self, callback) -> None:
        """设置开始录音回调"""
        from src.ui.tray_manager import TrayIcon, FloatingBall
        TrayIcon.recording_started.connect(callback)
        FloatingBall.recording_started.connect(callback)

    def set_on_recording_stopped(self, callback) -> None:
        """设置停止录音回调"""
        from src.ui.tray_manager import TrayIcon, FloatingBall
        TrayIcon.recording_stopped.connect(callback)
        FloatingBall.recording_stopped.connect(callback)

    def set_on_quit(self, callback) -> None:
        """设置退出回调"""
        from src.ui.tray_manager import TrayIcon
        TrayIcon.quit_requested.connect(callback)


def create_ui() -> tuple:
    """创建UI并返回"""
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # 关闭最后一个窗口时不退出

    ui = VoiceInputUI(app)

    return app, ui
