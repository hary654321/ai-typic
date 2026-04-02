"""
AI Voice Input - Whisper语音识别引擎
支持多种模型，异常处理完善
"""

import whisper
import torch
from typing import Optional
import numpy as np
import io
import wave


class WhisperEngine:
    """Whisper语音识别引擎"""

    def __init__(
        self,
        model_name: str = "base",
        language: str = "zh",
        device: Optional[str] = None
    ):
        """
        初始化Whisper引擎

        Args:
            model_name: 模型大小 (tiny/base/small/medium/large)
            language: 识别语言
            device: 设备 (cuda/cpu)，None则自动检测
        """
        self.model_name = model_name
        self.language = language

        # 自动选择设备
        if device is None:
            if torch.cuda.is_available():
                self.device = "cuda"
                print(f"🚀 使用GPU加速")
            else:
                self.device = "cpu"
                print(f"💻 使用CPU运行")
        else:
            self.device = device

        # 加载模型
        self._load_model()

        # 初始化配置
        self.options = {
            "language": language,
            "task": "transcribe",
            "beam_size": 5,
            "best_of": 5,
            "temperature": 0.0,
        }

    def _load_model(self) -> None:
        """加载Whisper模型"""
        try:
            print(f"🔊 加载Whisper {self.model_name} 模型 (设备: {self.device})...")
            self.model = whisper.load_model(self.model_name, device=self.device)
            print(f"✅ 模型加载成功")
        except Exception as e:
            raise RuntimeError(f"❌ 模型加载失败: {e}")

    def transcribe(self, audio_data: bytes) -> str:
        """
        识别音频数据并返回文字

        Args:
            audio_data: WAV格式音频字节数据

        Returns:
            识别的文字，识别失败返回空字符串
        """
        try:
            audio_np = self._bytes_to_audio(audio_data)

            if len(audio_np) == 0:
                print("⚠️ 音频数据为空")
                return ""

            # 检查音频时长
            duration = len(audio_np) / 16000
            if duration < 0.1:
                print("⚠️ 音频太短（<0.1秒）")
                return ""
            if duration > 300:  # 5分钟
                print("⚠️ 音频太长（>5分钟），将截断")
                audio_np = audio_np[:16000 * 300]

            # 执行识别
            result = self.model.transcribe(audio_np, **self.options)
            return result["text"].strip()

        except wave.Error as e:
            print(f"❌ WAV格式错误: {e}")
            return ""
        except Exception as e:
            print(f"❌ 识别失败: {e}")
            return ""

    def transcribe_file(self, filepath: str) -> str:
        """从文件识别音频"""
        try:
            result = self.model.transcribe(filepath, **self.options)
            return result["text"].strip()
        except FileNotFoundError:
            print(f"❌ 文件不存在: {filepath}")
            return ""
        except Exception as e:
            print(f"❌ 文件识别失败: {e}")
            return ""

    def _bytes_to_audio(self, audio_data: bytes) -> np.ndarray:
        """将WAV字节数据转换为numpy音频数组"""
        # 检查WAV文件头
        if len(audio_data) < 44:
            raise wave.Error("数据太短，不是有效的WAV文件")

        wav_file = wave.open(io.BytesIO(audio_data), 'rb')

        # 验证格式
        if wav_file.getnchannels() != 1:
            # 转换为单声道
            print(f"⚠️ 音频为{wav_file.getnchannels()}声道，转换为单声道")
            raise wave.Error("仅支持单声道音频")

        if wav_file.getsampwidth() != 2:
            raise wave.Error("仅支持16位音频")

        sample_rate = wav_file.getframerate()
        if sample_rate != 16000:
            print(f"⚠️ 音频采样率为{sample_rate}，Whisper需要16kHz")

        # 读取所有帧
        frames = wav_file.readframes(wav_file.getnframes())
        audio_np = np.frombuffer(frames, dtype=np.int16)

        # 归一化到[-1, 1]
        audio_np = audio_np.astype(np.float32) / 32768.0

        wav_file.close()
        return audio_np

    @staticmethod
    def get_available_models() -> list:
        """获取可用模型列表"""
        return ["tiny", "base", "small", "medium", "large"]

    @staticmethod
    def get_model_size_mb(model_name: str) -> int:
        """获取模型大小（MB）"""
        sizes = {
            "tiny": 75,
            "base": 140,
            "small": 470,
            "medium": 1536,
            "large": 2900,
        }
        return sizes.get(model_name, 0)

    @staticmethod
    def check_device() -> dict:
        """检查可用设备"""
        info = {
            "cuda_available": torch.cuda.is_available(),
            "cuda_device_count": torch.cuda.device_count() if torch.cuda.is_available() else 0,
        }
        if torch.cuda.is_available():
            info["cuda_device_name"] = torch.cuda.get_device_name(0)
        return info


# 预训练模型缓存（单例）
_engine_instance: Optional[WhisperEngine] = None


def get_engine(
    model_name: str = "base",
    language: str = "zh"
) -> WhisperEngine:
    """获取Whisper引擎单例"""
    global _engine_instance

    if _engine_instance is None:
        _engine_instance = WhisperEngine(model_name, language)

    return _engine_instance


def reset_engine() -> None:
    """重置引擎单例（用于切换模型）"""
    global _engine_instance
    _engine_instance = None