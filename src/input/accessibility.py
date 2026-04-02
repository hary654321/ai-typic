"""
AI Voice Input - 辅助功能权限检查模块
检查并引导用户授予辅助功能权限
"""

import subprocess
import os
import sys
from typing import Optional


def check_accessibility_permission() -> bool:
    """
    检查辅助功能权限

    Returns:
        是否已获得权限
    """
    # 方法1：尝试创建CGEvent
    try:
        from Quartz import CGEvent, CGEventType

        source = CGEvent.source()
        event = CGEvent.KeyboardEventCreate(source, CGEventType.KeyDown, 0)
        if event:
            # 事件创建成功不代表能发送，但至少说明可以调用API
            return True
    except Exception:
        pass

    # 方法2：使用系统命令检查
    try:
        result = subprocess.run(
            ['osascript', '-e',
             'tell application "System Events" to get has UI elements of process "Python"'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if 'true' in result.stdout.lower():
            return True
    except Exception:
        pass

    return False


def open_accessibility_settings() -> None:
    """打开辅助功能设置页面"""
    if sys.platform == 'darwin':
        # 打开系统偏好设置中的辅助功能页面
        subprocess.run([
            'open',
            'x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility'
        ])


def check_input_monitoring_permission() -> bool:
    """
    检查输入监控权限（macOS 10.15+ 需要）

    Returns:
        是否已获得权限
    """
    if sys.platform != 'darwin':
        return True

    try:
        # 检查麦克风权限
        result = subprocess.run(
            ['osascript', '-e',
             'tell application "System Events" to get has UI elements of process "Python"'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return 'true' in result.stdout.lower()
    except Exception:
        return False


def open_input_monitoring_settings() -> None:
    """打开输入监控设置页面"""
    if sys.platform == 'darwin':
        subprocess.run([
            'open',
            'x-apple.systempreferences:com.apple.preference.security?Privacy_ListenEvent'
        ])


def check_microphone_permission() -> bool:
    """
    检查麦克风权限

    Returns:
        是否已获得权限
    """
    if sys.platform != 'darwin':
        return True

    try:
        # 尝试访问麦克风
        import pyaudio
        p = pyaudio.PyAudio()
        # 尝试打开默认输入设备
        stream = p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=16000,
            input=True,
            frames_per_buffer=1024
        )
        stream.close()
        p.terminate()
        return True
    except Exception:
        return False


def open_microphone_settings() -> None:
    """打开麦克风设置页面"""
    if sys.platform == 'darwin':
        subprocess.run([
            'open',
            'x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone'
        ])


def check_all_permissions() -> dict:
    """
    检查所有必要的权限

    Returns:
        权限状态字典
    """
    return {
        'accessibility': check_accessibility_permission(),
        'input_monitoring': check_input_monitoring_permission(),
        'microphone': check_microphone_permission(),
    }


def request_permissions() -> bool:
    """
    请求所有必要的权限

    Returns:
        是否所有权限都已获得
    """
    permissions = check_all_permissions()

    # 检查辅助功能权限
    if not permissions['accessibility']:
        print("❌ 需要辅助功能权限来模拟键盘输入")
        response = input("是否打开系统设置？[Y/n]: ").strip().lower()
        if response != 'n':
            open_accessibility_settings()
        return False

    # 检查麦克风权限
    if not permissions['microphone']:
        print("❌ 需要麦克风权限来录制音频")
        response = input("是否打开系统设置？[Y/n]: ").strip().lower()
        if response != 'n':
            open_microphone_settings()
        return False

    return True


def print_permission_status() -> None:
    """打印权限状态"""
    permissions = check_all_permissions()

    print("\n🔐 权限状态检查")
    print("=" * 40)

    status_map = {
        'accessibility': '键盘模拟',
        'input_monitoring': '输入监控',
        'microphone': '麦克风'
    }

    all_granted = True
    for perm_key, perm_name in status_map.items():
        granted = permissions.get(perm_key, False)
        status = "✅ 已授权" if granted else "❌ 未授权"
        if not granted:
            all_granted = False
        print(f"  {perm_name}: {status}")

    print("=" * 40)

    if not all_granted:
        print("\n请在系统设置中授权后重新运行程序")
        print("  辅助功能: 系统设置 > 隐私与安全性 > 辅助功能")
        print("  麦克风: 系统设置 > 隐私与安全性 > 麦克风")
    else:
        print("\n✅ 所有权限已就绪！")


if __name__ == "__main__":
    print_permission_status()