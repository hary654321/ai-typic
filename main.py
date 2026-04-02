#!/usr/bin/env python3
"""
AI Voice Input - 智能语音输入法
Mac版 - 实时语音输入 + 悬浮球/托盘UI
"""

import sys
import os
import threading
import time
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.audio.recorder import create_recorder
from src.asr.whisper_engine import WhisperEngine
from src.correction.engine import CorrectionEngine
from src.input.keyboard import KeyboardSimulator
from pynput.keyboard import Listener, Key


class VoiceInputApp:
    def __init__(self, use_ui: bool = True):
        print("初始化语音输入法...")

        # 核心模块
        self.recorder = create_recorder()
        self.whisper = WhisperEngine("base", "zh")
        self.corrector = CorrectionEngine()
        self.keyboard = KeyboardSimulator()

        # 状态机
        self.is_recording = False
        self.last_ctrl_time = 0
        self.running = True

        # 识别状态
        self.inputted_length = 0
        self.last_phrase_text = ""  # 上一段的识别结果，避免重复输入

        # UI
        self.use_ui = use_ui
        self.ui = None
        self.app = None

        if self.use_ui:
            self._init_ui()

        print("初始化完成！")

    def _init_ui(self) -> None:
        """初始化UI"""
        try:
            from src.ui.voice_input_ui import create_ui
            self.app, self.ui = create_ui()
            self.ui.set_on_recording_started(self._on_ui_start_recording)
            self.ui.set_on_recording_stopped(self._on_ui_stop_recording)
            self.ui.set_on_quit(self._quit)
            print("UI已初始化")
        except Exception as e:
            print(f"UI初始化失败: {e}")
            self.use_ui = False

    def run(self) -> None:
        """运行主程序"""
        if self.use_ui and self.ui:
            self.ui.show()
            print("\n" + "=" * 40)
            print("AI语音输入法已启动")
            print("=" * 40)
            print("\n📌 使用方法:")
            print("   点击悬浮球或托盘图标开始说话")
            print("   说完停顿1秒自动识别输入")
            print("   停顿10秒自动停止")
            print()

        self._start_keyboard_listener()

        if not self.use_ui or not self.app:
            self._run_cli_loop()
        else:
            self.app.exec()

    def _start_keyboard_listener(self) -> None:
        """启动键盘监听"""
        self._keyboard_thread = threading.Thread(target=self._keyboard_listener_loop)
        self._keyboard_thread.daemon = True
        self._keyboard_thread.start()

    def _keyboard_listener_loop(self) -> None:
        """键盘监听循环"""
        listener = Listener(on_press=self._on_key_press, on_release=self._on_key_release)
        listener.start()
        print("快捷键监听已启动 (双击 Control)")

        while self.running:
            time.sleep(0.5)

    def _on_key_press(self, key) -> None:
        """按键按下"""
        try:
            if key == Key.ctrl_r or key == Key.ctrl_l:
                current_time = time.time()
                if current_time - self.last_ctrl_time < 0.3:
                    if self.is_recording:
                        self._stop_recording()
                    else:
                        self._start_recording()
                self.last_ctrl_time = current_time
        except Exception as e:
            print(f"按键处理错误: {e}")

    def _on_key_release(self, key) -> None:
        pass

    def _run_cli_loop(self) -> None:
        """CLI主循环"""
        print("\n" + "=" * 40)
        print("AI语音输入法已启动")
        print("=" * 40)
        print("\n📌 使用方法:")
        print("   双击 Control 键开始说话")
        print("   说完停顿1秒自动识别输入")
        print("   停顿3秒自动停止")
        print()

        try:
            while self.running:
                time.sleep(0.5)
        except KeyboardInterrupt:
            self._quit()

    def _on_ui_start_recording(self) -> None:
        """UI触发开始录音"""
        if not self.is_recording:
            self._start_recording()

    def _on_ui_stop_recording(self) -> None:
        """UI触发停止录音"""
        if self.is_recording:
            self._stop_recording()

    def _start_recording(self) -> None:
        """开始录音"""
        if self.is_recording:
            return

        self.is_recording = True
        self.inputted_length = 0
        self.last_phrase_text = ""

        print("\n" + "=" * 30)
        print("开始说话...")
        print("=" * 30)

        if self.use_ui and self.ui:
            self.ui.start_recording()

        # 设置VAD回调：一段话结束（静音超过0.5秒）
        self.recorder.on_phrase_end = self._on_phrase_end

        self.recorder.start_recording()

        # 启动监控线程：检测3秒静音自动停止
        self._monitor_thread = threading.Thread(target=self._monitor_silence)
        self._monitor_thread.daemon = True
        self._monitor_thread.start()

    def _monitor_silence(self) -> None:
        """监控静音，超过3秒自动停止"""
        while self.is_recording:
            time.sleep(0.1)

            if not self.is_recording:
                break

            silence_duration = self.recorder.get_silence_duration()

            # 10秒静音停止
            if silence_duration >= 10.0:
                print("\n检测到10秒静音，自动停止")
                self._stop_recording()
                break

    def _on_phrase_end(self, audio_data: bytes) -> None:
        """一段话结束时的回调"""
        if not audio_data or len(audio_data) < 2000:
            return

        # 在新线程中识别，不阻塞录音
        thread = threading.Thread(target=self._recognize_phrase, args=(audio_data,))
        thread.daemon = True
        thread.start()

    def _recognize_phrase(self, audio_data: bytes) -> None:
        """识别一段话"""
        text = self.whisper.transcribe(audio_data)
        if not text:
            return

        # 繁转简
        try:
            import opencc
            text = opencc.OpenCC('tw2s').convert(text)
        except:
            pass

        corrected = self.corrector.correct(text)

        if corrected and corrected != self.last_phrase_text:
            print(f"识别: {corrected}")
            self.keyboard.type_string(corrected, delay=0.01)
            self.last_phrase_text = corrected

    def _stop_recording(self) -> None:
        """停止录音"""
        if not self.is_recording:
            return

        print("\n停止录音")

        self.is_recording = False

        if self.use_ui and self.ui:
            self.ui.stop_recording()

        # 获取最后一段音频并识别
        audio_data = self.recorder.get_current_phrase_audio()
        if audio_data and len(audio_data) > 2000:
            self._recognize_phrase(audio_data)

        self.recorder.stop_recording()
        self.recorder.on_phrase_end = None

        print("完成！")

    def _quit(self) -> None:
        """退出程序"""
        print("\n退出程序")
        self.running = False
        if self.app:
            self.app.quit()


def main():
    parser = argparse.ArgumentParser(description="AI Voice Input - 智能语音输入法")
    parser.add_argument("--no-ui", action="store_true", help="不使用UI")
    args = parser.parse_args()

    app = VoiceInputApp(use_ui=not args.no_ui)
    app.run()


if __name__ == "__main__":
    main()
