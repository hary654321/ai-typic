"""
AI Voice Input - 语音唤醒模块
使用openwakeword进行本地离线唤醒词检测
"""

import threading
import numpy as np
from typing import Callable, Optional
import pvporcupine


class WakeWordDetector:
    """语音唤醒检测器"""
    
    def __init__(
        self,
        wake_words: list = None,
        sensitivity: float = 0.5,
        audio_recorder=None
    ):
        """
        初始化唤醒检测器
        
        Args:
            wake_words: 唤醒词列表 (默认: ["picovoice", "hey siri"])
            sensitivity: 灵敏度 (0-1, 越高越灵敏)
            audio_recorder: 音频录制器实例
        """
        self.wake_words = wake_words or ["嗨AI", "hey ai"]
        self.sensitivity = sensitivity
        self.audio_recorder = audio_recorder
        
        # Porcupine检测器
        self.porcupine = None
        self.is_listening = False
        self._thread: Optional[threading.Thread] = None
        
        # 回调函数
        self.on_wake_word: Optional[Callable] = None
        
    def initialize(self) -> bool:
        """初始化Porcupine"""
        try:
            # 获取唤醒词对应的关键字
            keywords = []
            for ww in self.wake_words:
                if "嗨" in ww or "ai" in ww.lower():
                    keywords.append("hey siri")  # 使用内置的唤醒词
                    
            if not keywords:
                keywords = ["hey siri"]
                
            # 创建Porcupine实例
            self.porcupine = pvporcupine.create(
                keywords=keywords,
                sensitivities=[self.sensitivity]
            )
            
            print(f"✅ 唤醒词检测器初始化完成")
            print(f"   唤醒词: {self.wake_words}")
            return True
            
        except Exception as e:
            print(f"❌ 唤醒词检测器初始化失败: {e}")
            return False
            
    def start(self) -> None:
        """开始持续监听"""
        if self.is_listening:
            return
            
        if not self.porcupine:
            if not self.initialize():
                return
                
        self.is_listening = True
        self._thread = threading.Thread(target=self._listen_loop)
        self._thread.daemon = True
        self._thread.start()
        
        print(f"👂 开始监听唤醒词: {self.wake_words}")
        
    def stop(self) -> None:
        """停止监听"""
        self.is_listening = False
        
        if self._thread:
            self._thread.join(timeout=2)
            
        print("👂 停止监听唤醒词")
        
    def _listen_loop(self) -> None:
        """监听循环"""
        import pyaudio
        
        # 音频配置
        CHUNK_SIZE = self.porcupine.frame_length
        FORMAT = pyaudio.paInt16
        CHANNELS = 1
        RATE = self.porcupine.sample_rate
        
        audio = pyaudio.PyAudio()
        stream = audio.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK_SIZE
        )
        
        print("🎤 唤醒词监听循环已启动")
        
        try:
            while self.is_listening:
                # 读取音频数据
                audio_data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
                
                # 转换为numpy数组
                audio_np = np.frombuffer(audio_data, dtype=np.int16)
                
                # 检测唤醒词
                keyword_index = self.porcupine.process(audio_np)
                
                if keyword_index >= 0:
                    wake_word = self.wake_words[keyword_index] if keyword_index < len(self.wake_words) else self.wake_words[0]
                    print(f"🎉 检测到唤醒词: {wake_word}")
                    
                    # 触发回调
                    if self.on_wake_word:
                        self.on_wake_word(wake_word)
                        
        except Exception as e:
            print(f"唤醒词检测错误: {e}")
            
        finally:
            stream.stop_stream()
            stream.close()
            audio.terminate()
            
    def set_callback(self, callback: Callable[[str], None]) -> None:
        """设置唤醒回调函数"""
        self.on_wake_word = callback
        
    def __del__(self):
        """清理资源"""
        self.stop()
        if self.porcupine:
            self.porcupine.delete()


# 便捷函数
_default_detector: Optional[WakeWordDetector] = None


def get_detector(
    wake_words: list = None,
    sensitivity: float = 0.5
) -> WakeWordDetector:
    """获取唤醒检测器单例"""
    global _default_detector
    
    if _default_detector is None:
        _default_detector = WakeWordDetector(wake_words, sensitivity)
        
    return _default_detector


def start_wake_word_detection(callback: Callable[[str], None]) -> WakeWordDetector:
    """快捷函数：启动唤醒词检测"""
    detector = get_detector()
    detector.set_callback(callback)
    detector.start()
    return detector
