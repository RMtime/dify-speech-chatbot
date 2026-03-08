"""
Dashscope 客户端 - 统一管理 STT 和 TTS
"""

import os
import io
import base64
from typing import Optional, Generator, Union
import numpy as np

import dashscope
from dashscope import SpeechRecognition, SpeechSynthesizer
from dashscope.api_entities.dashscope_response import SpeechRecognitionResponse, SpeechSynthesisResponse


class DashscopeClient:
    """阿里云 Dashscope 语音服务客户端"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        stt_model: str = "paraformer-v2",
        tts_model: str = "cosyvoice-v2",
        tts_voice: str = "azure_male_shaanxi",
    ):
        """
        初始化 Dashscope 客户端
        
        Args:
            api_key: Dashscope API Key (默认从环境变量读取)
            stt_model: 语音识别模型
            tts_model: 语音合成模型
            tts_voice: 语音合成音色
        """
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY")
        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY is required")
        
        dashscope.api_key = self.api_key
        
        self.stt_model = stt_model
        self.tts_model = tts_model
        self.tts_voice = tts_voice
        
    def speech_to_text(
        self,
        audio_data: Union[bytes, np.ndarray, str],
        format: str = "wav",
        sample_rate: int = 16000,
        language_hints: Optional[list] = None,
    ) -> str:
        """
        语音识别 (Speech-to-Text)
        
        Args:
            audio_data: 音频数据 (bytes, numpy array, 或文件路径)
            format: 音频格式 (wav, mp3, pcm, etc.)
            sample_rate: 采样率
            language_hints: 语言提示
            
        Returns:
            识别出的文本
        """
        if language_hints is None:
            language_hints = ["zh", "en"]
            
        # 如果是文件路径，读取文件
        if isinstance(audio_data, str):
            with open(audio_data, "rb") as f:
                audio_data = f.read()
        
        # 如果是 numpy array，转换为 bytes
        if isinstance(audio_data, np.ndarray):
            import scipy.io.wavfile as wavfile
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                wavfile.write(tmp.name, sample_rate, audio_data)
                with open(tmp.name, "rb") as f:
                    audio_data = f.read()
        
        # 调用 Dashscope API
        response: SpeechRecognitionResponse = SpeechRecognition.call(
            model=self.stt_model,
            format=format,
            sample_rate=sample_rate,
            language_hints=language_hints,
            audio=audio_data,
        )
        
        if response.status_code == 200:
            return response.output["text"]["transcription"]
        else:
            raise Exception(f"STT Error: {response.code} - {response.message}")
    
    def speech_to_text_stream(
        self,
        audio_stream: Generator[bytes, None, None],
        format: str = "wav",
        sample_rate: int = 16000,
        language_hints: Optional[list] = None,
    ) -> Generator[str, None, None]:
        """
        流式语音识别
        
        Args:
            audio_stream: 音频流生成器
            format: 音频格式
            sample_rate: 采样率
            language_hints: 语言提示
            
        Yields:
            识别出的文本片段
        """
        # 收集所有音频数据
        full_audio = b""
        for chunk in audio_stream:
            full_audio += chunk
        
        # 调用非流式 API (Dashscope 暂不支持流式 STT)
        result = self.speech_to_text(
            audio_data=full_audio,
            format=format,
            sample_rate=sample_rate,
            language_hints=language_hints,
        )
        yield result
    
    def text_to_speech(
        self,
        text: str,
        voice: Optional[str] = None,
        speed_ratio: float = 1.0,
        pitch_ratio: float = 1.0,
        volume_ratio: float = 1.0,
        sample_rate: int = 22050,
        format: str = "wav",
    ) -> bytes:
        """
        语音合成 (Text-to-Speech)
        
        Args:
            text: 要合成的文本
            voice: 音色 (默认使用初始化时的音色)
            speed_ratio: 语速
            pitch_ratio: 音调
            volume_ratio: 音量
            sample_rate: 采样率
            format: 输出格式 (mp3, wav, pcm)
            
        Returns:
            音频数据 (bytes)
        """
        voice = voice or self.tts_voice
        
        response: SpeechSynthesisResponse = SpeechSynthesizer.call(
            model=self.tts_model,
            text=text,
            voice=voice,
            speed_ratio=speed_ratio,
            pitch_ratio=pitch_ratio,
            volume_ratio=volume_ratio,
            sample_rate=sample_rate,
            format=format,
        )
        
        if response.status_code == 200:
            # 返回 base64 编码的音频数据
            audio_data = response.output["audio"]["data"]
            return base64.b64decode(audio_data)
        else:
            raise Exception(f"TTS Error: {response.code} - {response.message}")
    
    def text_to_speech_stream(
        self,
        text: str,
        voice: Optional[str] = None,
        speed_ratio: float = 1.0,
        pitch_ratio: float = 1.0,
        sample_rate: int = 22050,
        format: str = "wav",
    ) -> Generator[bytes, None, None]:
        """
        流式语音合成
        
        Args:
            text: 要合成的文本
            voice: 音色
            speed_ratio: 语速
            pitch_ratio: 音调
            sample_rate: 采样率
            format: 输出格式
            
        Yields:
            音频数据块
        """
        # 简化实现：返回完整音频
        audio_data = self.text_to_speech(
            text=text,
            voice=voice,
            speed_ratio=speed_ratio,
            pitch_ratio=pitch_ratio,
            sample_rate=sample_rate,
            format=format,
        )
        yield audio_data
    
    def get_available_voices(self) -> list:
        """获取可用的音色列表"""
        # CosyVoice 可用音色
        return [
            "azure_female_shaanxi",
            "azure_male_shaanxi",
            "azure_female_shaanxi_emo",
            "azure_male_shaanxi_emo",
            "xiaoyan",
            "xiaoyun",
            "xiaogang",
        ]
    
    def get_supported_formats(self) -> dict:
        """获取支持的音频格式"""
        return {
            "stt": ["wav", "mp3", "pcm", "flac", "ogg", "m4a"],
            "tts": ["mp3", "wav", "pcm"],
        }


# 便捷函数
def get_client(
    api_key: Optional[str] = None,
    stt_model: str = "paraformer-v2",
    tts_model: str = "cosyvoice-v2",
    tts_voice: str = "azure_male_shaanxi",
) -> DashscopeClient:
    """获取 Dashscope 客户端实例"""
    return DashscopeClient(
        api_key=api_key,
        stt_model=stt_model,
        tts_model=tts_model,
        tts_voice=tts_voice,
    )
