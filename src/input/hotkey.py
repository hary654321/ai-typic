"""
AI Voice Input - 全局快捷键模块
使用 pynput 实现全局快捷键，支持录音触发
"""

import threading
from typing import Callable, Optional
from pynput import keyboard
from pynput.keyboard import Key, KeyCode, Listener


class GlobalHotkey:
    """全局快捷键管理器"""

    def __init__(self):
        self._listener: Optional[Listener] = None
        self._is_listening = False
        self._hotkeys: dict = {}

        # 当前按下的修饰键状态
        self._current_modifiers = set()

        # 回调函数
        self.on_hotkey_activated: Optional[Callable[[str], None]] = None

    def register(
        self,
        key: str,
        modifiers: list = None,
        callback: Callable = None
    ) -> bool:
        """
        注册快捷键

        Args:
            key: 触发键（如 'v', 'space', 'return'）
            modifiers: 修饰键列表（如 ['ctrl', 'shift']）
            callback: 回调函数

        Returns:
            是否注册成功
        """
        modifiers = modifiers or []
        hotkey_id = self._make_hotkey_id(key, modifiers)

        self._hotkeys[hotkey_id] = {
            'key': key.lower(),
            'modifiers': [m.lower() for m in modifiers],
            'callback': callback
        }

        return True

    def _make_hotkey_id(self, key: str, modifiers: list) -> str:
        """生成快捷键唯一ID"""
        mods = '+'.join(sorted(m.lower() for m in modifiers))
        return f"{mods}+{key.lower()}" if mods else key.lower()

    def start(self) -> bool:
        """开始监听快捷键"""
        if self._is_listening:
            return True

        try:
            self._listener = Listener(
                on_press=self._on_press,
                on_release=self._on_release
            )
            self._listener.start()
            self._is_listening = True
            print(f"✅ 全局快捷键监听已启动")
            return True
        except Exception as e:
            print(f"❌ 快捷键监听启动失败: {e}")
            return False

    def stop(self) -> None:
        """停止监听"""
        if self._listener:
            self._listener.stop()
            self._listener = None
        self._is_listening = False
        print("🔇 全局快捷键监听已停止")

    def _on_press(self, key) -> None:
        """按键按下处理"""
        try:
            # 获取按下的键
            key_name = self._get_key_name(key)

            # 更新修饰键状态
            if isinstance(key, (keyboard.Key, keyboard.KeyCode)):
                if key in [keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r]:
                    self._current_modifiers.add('ctrl')
                elif key in [keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r]:
                    self._current_modifiers.add('shift')
                elif key in [keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r]:
                    self._current_modifiers.add('alt')
                elif key in [keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r]:
                    self._current_modifiers.add('cmd')

            # 检查是否匹配快捷键
            self._check_hotkey_match(key_name)

        except Exception as e:
            pass

    def _on_release(self, key) -> None:
        """按键释放处理"""
        try:
            key_name = self._get_key_name(key)

            # 更新修饰键状态
            if isinstance(key, (keyboard.Key, keyboard.KeyCode)):
                if key in [keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r]:
                    self._current_modifiers.discard('ctrl')
                elif key in [keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r]:
                    self._current_modifiers.discard('shift')
                elif key in [keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r]:
                    self._current_modifiers.discard('alt')
                elif key in [keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r]:
                    self._current_modifiers.discard('cmd')
        except Exception:
            pass

    def _get_key_name(self, key) -> str:
        """获取按键名称"""
        if isinstance(key, keyboard.KeyCode):
            return key.char.lower() if key.char else ''
        elif hasattr(key, 'name'):
            return key.name.lower()
        return ''

    def _check_hotkey_match(self, key_name: str) -> None:
        """检查是否匹配注册的快捷键"""
        if not key_name:
            return

        current_mods = set(self._current_modifiers)

        for hotkey_id, hotkey_info in self._hotkeys.items():
            if key_name == hotkey_info['key']:
                # 检查修饰键
                required_mods = set(hotkey_info['modifiers'])
                if current_mods == required_mods:
                    # 匹配成功
                    print(f"🎹 快捷键触发: {hotkey_id}")
                    if hotkey_info['callback']:
                        hotkey_info['callback']()
                    if self.on_hotkey_activated:
                        self.on_hotkey_activated(hotkey_id)

    def __del__(self) -> None:
        """析构时停止监听"""
        self.stop()


# 默认全局快捷键实例
_default_hotkey: Optional[GlobalHotkey] = None


def get_hotkey_manager() -> GlobalHotkey:
    """获取全局快捷键管理器单例"""
    global _default_hotkey
    if _default_hotkey is None:
        _default_hotkey = GlobalHotkey()
    return _default_hotkey


def register_global_hotkey(
    key: str,
    modifiers: list = None,
    callback: Callable = None
) -> bool:
    """快捷函数：注册全局快捷键"""
    manager = get_hotkey_manager()
    result = manager.register(key, modifiers, callback)
    return result


def start_hotkey_listener() -> bool:
    """启动快捷键监听"""
    return get_hotkey_manager().start()


def stop_hotkey_listener() -> None:
    """停止快捷键监听"""
    get_hotkey_manager().stop()


# 预定义的快捷键
class Hotkeys:
    """常用快捷键定义"""
    VOICE_INPUT = ('v', ['ctrl', 'shift'])  # Ctrl+Shift+V 语音输入
    TOGGLE_LISTENING = ('space', ['ctrl', 'shift'])  # Ctrl+Shift+Space 开关监听
    STOP_RECORDING = ('escape', ['ctrl'])  # Ctrl+Escape 停止录音


# 测试代码
if __name__ == "__main__":
    print("🧪 全局快捷键测试")
    print("按 Ctrl+Shift+V 触发语音输入")
    print("按 Ctrl+C 退出")
    print()

    def on_voice_input():
        print("🎤 语音输入快捷键触发!")

    manager = GlobalHotkey()
    manager.register('v', ['ctrl', 'shift'], on_voice_input)
    manager.start()

    # 保持运行
    import time
    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        manager.stop()
        print("测试结束")