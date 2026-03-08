"""
音频处理工具
"""

import io
import wave
import numpy as np
from typing import Optional, Union, Generator
import scipy.signal as signal


class AudioProcessor:
    """音频处理器"""
    
    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        chunk_size: int = 1024,
    ):
        """
        初始化音频处理器
        
        Args:
            sample_rate: 采样率
            channels: 声道数
            chunk_size: 块大小
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
    
    def bytes_to_numpy(
        self,
        audio_bytes: bytes,
        dtype: np.dtype = np.int16,
    ) -> np.ndarray:
        """
        将字节转换为 numpy 数组
        
        Args:
            audio_bytes: 音频字节数据
            dtype: 数据类型
            
        Returns:
            numpy 数组
        """
        return np.frombuffer(audio_bytes, dtype=dtype)
    
    def numpy_to_bytes(
        self,
        audio_array: np.ndarray,
        dtype: np.dtype = np.int16,
    ) -> bytes:
        """
        将 numpy 数组转换为字节
        
        Args:
            audio_array: numpy 数组
            dtype: 数据类型
            
        Returns:
            字节数据
        """
        return audio_array.astype(dtype).tobytes()
    
    def resample(
        self,
        audio_array: np.ndarray,
        orig_sr: int,
        target_sr: int,
    ) -> np.ndarray:
        """
        重采样
        
        Args:
            audio_array: 原始音频数据
            orig_sr: 原始采样率
            target_sr: 目标采样率
            
        Returns:
            重采样后的音频
        """
        if orig_sr == target_sr:
            return audio_array
        
        num_samples = int(len(audio_array) * target_sr / orig_sr)
        return signal.resample(audio_array, num_samples)
    
    def normalize(
        self,
        audio_array: np.ndarray,
        target_level: float = -20.0,
    ) -> np.ndarray:
        """
        归一化音频
        
        Args:
            audio_array: 音频数据
            target_level: 目标音量 (dB)
            
        Returns:
            归一化后的音频
        """
        # 计算当前 RMS
        rms = np.sqrt(np.mean(audio_array ** 2))
        if rms == 0:
            return audio_array
        
        # 计算需要的增益
        current_db = 20 * np.log10(rms)
        gain_db = target_level - current_db
        gain = 10 ** (gain_db / 20)
        
        return audio_array * gain
    
    def trim_silence(
        self,
        audio_array: np.ndarray,
        threshold: float = 0.01,
    ) -> np.ndarray:
        """
        去除静音
        
        Args:
            audio_array: 音频数据
            threshold: 静音阈值
            
        Returns:
            去除静音后的音频
        """
        # 计算能量
        energy = np.abs(audio_array)
        
        # 找到非静音的起始和结束位置
        non_silent = np.where(energy > threshold)[0]
        
        if len(non_silent) == 0:
            return audio_array
        
        start = non_silent[0]
        end = non_silent[-1]
        
        return audio_array[start:end + 1]
    
    def add_fade(
        self,
        audio_array: np.ndarray,
        fade_in: float = 0.1,
        fade_out: float = 0.1,
    ) -> np.ndarray:
        """
        添加淡入淡出
        
        Args:
            audio_array: 音频数据
            fade_in: 淡入时间 (秒)
            fade_out: 淡出时间 (秒)
            
        Returns:
            处理后的音频
        """
        length = len(audio_array)
        fade_in_samples = int(fade_in * self.sample_rate)
        fade_out_samples = int(fade_out * self.sample_rate)
        
        # 淡入
        if fade_in_samples > 0:
            fade_in_curve = np.linspace(0, 1, min(fade_in_samples, length))
            audio_array[:len(fade_in_curve)] *= fade_in_curve
        
        # 淡出
        if fade_out_samples > 0:
            fade_out_curve = np.linspace(1, 0, min(fade_out_samples, length))
            audio_array[-len(fade_out_curve):] *= fade_out_curve
        
        return audio_array
    
    def convert_stereo_to_mono(
        self,
        audio_array: np.ndarray,
    ) -> np.ndarray:
        """
        立体声转单声道
        
        Args:
            audio_array: 立体声音频
            
        Returns:
            单声道音频
        """
        if audio_array.ndim == 1:
            return audio_array
        
        # 取平均值
        return np.mean(audio_array, axis=1)
    
    def create_wav_bytes(
        self,
        audio_array: np.ndarray,
        sample_rate: Optional[int] = None,
        channels: int = 1,
        dtype: np.dtype = np.int16,
    ) -> bytes:
        """
        创建 WAV 格式字节
        
        Args:
            audio_array: 音频数据
            sample_rate: 采样率
            channels: 声道数
            dtype: 数据类型
            
        Returns:
            WAV 格式字节
        """
        sample_rate = sample_rate or self.sample_rate
        
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(sample_rate)
            wf.writeframes(audio_array.astype(dtype).tobytes())
        
        return buffer.getvalue()
    
    def read_wav_bytes(
        self,
        audio_bytes: bytes,
    ) -> tuple[int, np.ndarray]:
        """
        读取 WAV 格式字节
        
        Args:
            audio_bytes: WAV 字节
            
        Returns:
            (采样率, 音频数据)
        """
        buffer = io.BytesIO(audio_bytes)
        with wave.open(buffer, "rb") as wf:
            sample_rate = wf.getframpersec()
            frames = wf.readframes(wf.getnframes())
            audio_array = np.frombuffer(frames, dtype=np.int16)
        
        return sample_rate, audio_array
    
    def record_audio(
        self,
        duration: float,
        device_index: Optional[int] = None,
    ) -> np.ndarray:
        """
        录制音频 (需要 PyAudio)
        
        Args:
            duration: 录制时长 (秒)
            device_index: 设备索引
            
        Returns:
            录制的音频数据
        """
        try:
            import pyaudio
        except ImportError:
            raise ImportError("PyAudio is required for recording. Install with: pip install pyaudio")
        
        p = pyaudio.PyAudio()
        
        try:
            stream = p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=self.chunk_size,
            )
            
            frames = []
            for _ in range(int(self.sample_rate / self.chunk_size * duration)):
                data = stream.read(self.chunk_size)
                frames.append(data)
            
            stream.stop_stream()
            stream.close()
            
            audio_bytes = b"".join(frames)
            return self.bytes_to_numpy(audio_bytes)
        
        finally:
            p.terminate()
    
    def play_audio(
        self,
        audio_array: np.ndarray,
        device_index: Optional[int] = None,
    ) -> None:
        """
        播放音频 (需要 PyAudio)
        
        Args:
            audio_array: 音频数据
            device_index: 设备索引
        """
        try:
            import pyaudio
        except ImportError:
            raise ImportError("PyAudio is required for playback. Install with: pip install pyaudio")
        
        p = pyaudio.PyAudio()
        
        try:
            stream = p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                output=True,
                output_device_index=device_index,
            )
            
            audio_bytes = self.numpy_to_bytes(audio_array)
            stream.write(audio_bytes)
            
            stream.stop_stream()
            stream.close()
        
        finally:
            p.terminate()


# 便捷函数
def get_processor(
    sample_rate: int = 16000,
    channels: int = 1,
    chunk_size: int = 1024,
) -> AudioProcessor:
    """获取音频处理器实例"""
    return AudioProcessor(
        sample_rate=sample_rate,
        channels=channels,
        chunk_size=chunk_size,
    )
