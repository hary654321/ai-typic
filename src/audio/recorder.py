"""
AI Voice Input - 音频录制模块
支持流式录音和语音活动检测
"""

import pyaudio
import wave
import numpy as np
from typing import Optional, Callable
import threading
import time
import io


class VoiceActivityDetector:
    """语音活动检测"""

    def __init__(
        self,
        threshold: float = 0.02,
        chunk_size: int = 1024,
        sample_rate: int = 16000
    ):
        self.threshold = threshold
        self.chunk_size = chunk_size
        self.sample_rate = sample_rate

        # 静音检测参数
        self.silence_duration = 0.5  # 超过0.5秒静音认为是一段话的结束
        self.speech_ended = False
        self._last_speech_time = time.time()
        self._is_speech = False

    def is_speech(self, audio_chunk: bytes) -> bool:
        """检测是否是语音"""
        audio_data = np.frombuffer(audio_chunk, dtype=np.int16)
        audio_data = audio_data.astype(np.float32) / 32768.0
        rms = np.sqrt(np.mean(audio_data ** 2))
        return rms > self.threshold

    def update(self, audio_chunk: bytes) -> bool:
        """
        更新VAD状态
        返回: True 表示检测到语音结束（超过silence_duration的静音）
        """
        speech = self.is_speech(audio_chunk)

        if speech:
            self._last_speech_time = time.time()
            self._is_speech = True
            self.speech_ended = False
        else:
            silence_time = time.time() - self._last_speech_time
            # 只有在检测到过语音且静音超时时才触发phrase_ended
            if self._is_speech and silence_time >= self.silence_duration:
                self.speech_ended = True
                self._is_speech = False
            else:
                self.speech_ended = False

        return self.speech_ended

    def get_silence_duration(self) -> float:
        """获取当前静音时长"""
        if self._is_speech:
            return 0.0
        return time.time() - self._last_speech_time

    def reset(self) -> None:
        """重置状态"""
        self._last_speech_time = time.time()
        self._is_speech = False
        self.speech_ended = False


class AudioRecorder:
    """音频录制器 - 支持流式录音"""

    def __init__(
        self,
        rate: int = 16000,
        channels: int = 1,
        chunk_size: int = 1024,
        format: int = pyaudio.paInt16,
        vad: Optional[VoiceActivityDetector] = None,
        max_recording_duration: float = 60.0
    ):
        self.rate = rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.format = format
        self.max_recording_duration = max_recording_duration

        self.vad = vad
        if self.vad:
            self.vad.chunk_size = chunk_size
            self.vad.sample_rate = rate

        self.audio: Optional[pyaudio.PyAudio] = None
        self.stream: Optional[pyaudio.Stream] = None
        self.is_recording = False
        self.frames = []
        self._thread: Optional[threading.Thread] = None
        self._recording_start_time: Optional[float] = None
        self._stop_event = threading.Event()

        # 回调：检测到一段话结束（静音超过阈值）
        self.on_phrase_end: Optional[Callable[[bytes], None]] = None

        # 当前缓冲区（一段话）
        self.current_phrase_frames = []
        self.last_phrase_time = 0

    def start_recording(self) -> None:
        """开始录制"""
        if self.is_recording:
            return

        self.audio = pyaudio.PyAudio()
        self.frames = []
        self.current_phrase_frames = []
        self._stop_event.clear()
        self._recording_start_time = time.time()

        if self.vad:
            self.vad.reset()

        self.stream = self.audio.open(
            format=self.format,
            channels=self.channels,
            rate=self.rate,
            input=True,
            frames_per_buffer=self.chunk_size
        )

        self.is_recording = True
        self._thread = threading.Thread(target=self._record_loop)
        self._thread.start()

    def _record_loop(self) -> None:
        """录制循环"""
        while self.is_recording:
            try:
                if time.time() - self._recording_start_time >= self.max_recording_duration:
                    print("录音超时")
                    break

                data = self.stream.read(self.chunk_size, exception_on_overflow=False)

                # VAD检测 - 检测是否一句话结束
                if self.vad:
                    phrase_ended = self.vad.update(data)
                    if phrase_ended:
                        self.last_phrase_time = time.time()
                        # 触发回调（一段话结束）
                        if self.on_phrase_end:
                            phrase_audio = b''.join(self.current_phrase_frames)
                            phrase_wav = self._make_wav(phrase_audio)
                            self.on_phrase_end(phrase_wav)
                        self.current_phrase_frames = []

                self.frames.append(data)
                self.current_phrase_frames.append(data)

            except Exception as e:
                print(f"录制错误: {e}")
                break

    def stop_recording(self) -> bytes:
        """停止录制并返回所有音频"""
        if not self.is_recording:
            return b''

        self.is_recording = False

        if self._thread and self._thread.is_alive():
            current_thread = threading.current_thread()
            if self._thread != current_thread:
                self._thread.join(timeout=1)

        if self.stream:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except Exception:
                pass

        if self.audio:
            try:
                self.audio.terminate()
            except Exception:
                pass

        audio_data = b''.join(self.frames)
        return self._make_wav(audio_data)

    def get_current_phrase_audio(self) -> bytes:
        """获取当前 phrase 的音频（用于实时识别）"""
        audio_data = b''.join(self.current_phrase_frames)
        return self._make_wav(audio_data)

    def _make_wav(self, audio_data: bytes) -> bytes:
        """转换为WAV格式"""
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)
            wf.setframerate(self.rate)
            wf.writeframes(audio_data)
        wav_buffer.seek(0)
        return wav_buffer.read()

    def is_actively_recording(self) -> bool:
        return self.is_recording

    def get_silence_duration(self) -> float:
        """获取静音时长"""
        if self.vad:
            return self.vad.get_silence_duration()
        return 0.0

    def save_to_wav(self, filepath: str) -> None:
        """保存为WAV文件"""
        audio_data = self.stop_recording()
        with open(filepath, 'wb') as f:
            f.write(audio_data)


def create_recorder() -> AudioRecorder:
    """创建录音器"""
    vad = VoiceActivityDetector(
        threshold=0.02,
        chunk_size=1024,
        sample_rate=16000
    )
    return AudioRecorder(vad=vad, max_recording_duration=60.0)
