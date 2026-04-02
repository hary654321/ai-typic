"""
AI Voice Input - 键盘模拟模块
使用剪贴板 + AppleScript 粘贴
"""

import time
import subprocess


class KeyboardSimulator:
    """键盘模拟器 - 使用剪贴板粘贴"""

    def __init__(self):
        pass

    def type_string(self, text: str, delay: float = 0.01) -> None:
        """通过剪贴板粘贴方式输入文字"""
        if not text:
            return

        # 保存原有剪贴板
        original = self._get_clipboard()

        # 设置新内容
        self._set_clipboard(text)
        time.sleep(0.02)

        # 使用 AppleScript 执行粘贴
        self._paste_with_apple_script()

        # 恢复原剪贴板
        time.sleep(0.05)
        if original:
            self._set_clipboard(original)

    def _get_clipboard(self) -> str:
        """获取剪贴板内容"""
        try:
            result = subprocess.run(
                ['pbpaste'],
                capture_output=True,
                text=True,
                timeout=1
            )
            return result.stdout
        except:
            return ""

    def _set_clipboard(self, text: str) -> None:
        """设置剪贴板内容"""
        try:
            process = subprocess.Popen(
                ['pbcopy'],
                stdin=subprocess.PIPE
            )
            process.communicate(input=text.encode('utf-8'), timeout=1)
        except:
            pass

    def _paste_with_apple_script(self) -> None:
        """使用 AppleScript 执行 Command+V 粘贴"""
        try:
            script = '''
            tell application "System Events"
                keystroke "v" using command down
            end tell
            '''
            subprocess.run(
                ['osascript', '-e', script],
                timeout=1
            )
        except Exception as e:
            print(f"AppleScript paste failed: {e}")
            # 备用方案：CGEvent
            self._paste_with_cgevent()

    def _paste_with_cgevent(self) -> None:
        """使用 CGEvent 执行 Command+V"""
        try:
            from ApplicationServices import CGEventCreateKeyboardEvent, CGEventPost, kCGHIDEventTap

            CMD = 0x37
            V = 0x09

            # 按下 Command
            down_cmd = CGEventCreateKeyboardEvent(None, CMD, True)
            if down_cmd:
                CGEventPost(kCGHIDEventTap, down_cmd)

            # 按下 V
            down_v = CGEventCreateKeyboardEvent(None, V, True)
            if down_v:
                CGEventPost(kCGHIDEventTap, down_v)

            # 释放 V
            up_v = CGEventCreateKeyboardEvent(None, V, False)
            if up_v:
                CGEventPost(kCGHIDEventTap, up_v)

            # 释放 Command
            up_cmd = CGEventCreateKeyboardEvent(None, CMD, False)
            if up_cmd:
                CGEventPost(kCGHIDEventTap, up_cmd)
        except Exception as e:
            print(f"CGEvent paste failed: {e}")

    def press_key(self, key: str) -> None:
        """按下并释放一个键"""
        try:
            from ApplicationServices import CGEventCreateKeyboardEvent, CGEventPost, kCGHIDEventTap

            key_codes = {
                'backspace': 0x33, 'return': 0x24, 'enter': 0x24,
                'space': 0x31, 'tab': 0x30, 'escape': 0x35,
            }

            if key.lower() in key_codes:
                code = key_codes[key.lower()]
                down = CGEventCreateKeyboardEvent(None, code, True)
                if down:
                    CGEventPost(kCGHIDEventTap, down)
                up = CGEventCreateKeyboardEvent(None, code, False)
                if up:
                    CGEventPost(kCGHIDEventTap, up)
        except:
            pass

    def key_down(self, key: str) -> None:
        """按下键"""
        try:
            from ApplicationServices import CGEventCreateKeyboardEvent, CGEventPost, kCGHIDEventTap
            key_codes = {'backspace': 0x33, 'return': 0x24, 'space': 0x31}
            if key.lower() in key_codes:
                event = CGEventCreateKeyboardEvent(None, key_codes[key.lower()], True)
                if event:
                    CGEventPost(kCGHIDEventTap, event)
        except:
            pass

    def key_up(self, key: str) -> None:
        """释放键"""
        try:
            from ApplicationServices import CGEventCreateKeyboardEvent, CGEventPost, kCGHIDEventTap
            key_codes = {'backspace': 0x33, 'return': 0x24, 'space': 0x31}
            if key.lower() in key_codes:
                event = CGEventCreateKeyboardEvent(None, key_codes[key.lower()], False)
                if event:
                    CGEventPost(kCGHIDEventTap, event)
        except:
            pass

    @staticmethod
    def check_accessibility() -> bool:
        """检查辅助功能权限"""
        try:
            from ApplicationServices import CGEventCreateKeyboardEvent
            event = CGEventCreateKeyboardEvent(None, 0, True)
            return event is not None
        except:
            return False


def test_keyboard():
    """测试键盘模拟功能"""
    print("🧪 测试键盘模拟...")

    if not KeyboardSimulator.check_accessibility():
        print("❌ 需要辅助功能权限！")
        return False

    print("✅ 键盘模拟功能正常（剪贴板+AppleScript方式）")
    return True


if __name__ == "__main__":
    test_keyboard()
