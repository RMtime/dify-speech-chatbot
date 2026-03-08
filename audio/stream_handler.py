"""
音频流处理器
"""

import queue
import threading
from typing import Optional, Generator, Callable
import numpy as np


class AudioStreamHandler:
    """音频流处理器"""
    
    def __init__(
        self,
        sample_rate: int = 16000,
        chunk_size: int = 1024,
        buffer_size: int = 100,
    ):
        """
        初始化音频流处理器
        
        Args:
            sample_rate: 采样率
            chunk_size: 块大小
            buffer_size: 缓冲区大小
        """
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.buffer_size = buffer_size
        
        self.audio_queue: queue.Queue = queue.Queue(maxsize=buffer_size)
        self.is_recording = False
        self.is_playing = False
        
    def start_recording(self, device_index: Optional[int] = None) -> None:
        """
        开始录制
        
        Args:
            device_index: 音频设备索引
        """
        if self.is_recording:
            return
        
        self.is_recording = True
        
        try:
            import pyaudio
        except ImportError:
            raise ImportError("PyAudio is required for recording")
        
        self.p = pyaudio.PyAudio()
        
        def record_thread():
            try:
                stream = self.p.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=self.sample_rate,
                    input=True,
                    input_device_index=device_index,
                    frames_per_buffer=self.chunk_size,
                )
                
                while self.is_recording:
                    try:
                        data = stream.read(self.chunk_size, exception_on_overflow=False)
                        self.audio_queue.put(data, timeout=0.1)
                    except queue.Full:
                        pass
                
                stream.stop_stream()
                stream.close()
            
            finally:
                pass
        
        self.record_thread = threading.Thread(target=record_thread, daemon=True)
        self.record_thread.start()
    
    def stop_recording(self) -> None:
        """停止录制"""
        self.is_recording = False
        if hasattr(self, 'record_thread'):
            self.record_thread.join(timeout=1)
        if hasattr(self, 'p'):
            self.p.terminate()
    
    def get_audio_chunk(self, timeout: Optional[float] = 1.0) -> Optional[bytes]:
        """
        获取音频块
        
        Args:
            timeout: 超时时间
            
        Returns:
            音频数据块
        """
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def get_audio_stream(self) -> Generator[bytes, None, None]:
        """
        获取音频流
        
        Yields:
            音频数据块
        """
        while self.is_recording:
            chunk = self.get_audio_chunk()
            if chunk:
                yield chunk
    
    def get_all_audio(self, timeout: float = 2.0) -> bytes:
        """
        获取所有录制的音频
        
        Args:
            timeout: 等待超时时间
            
        Returns:
            完整音频数据
        """
        import time
        audio_chunks = []
        
        # 等待一小段时间确保有数据
        time.sleep(0.1)
        
        # 收集所有音频
        while True:
            try:
                chunk = self.audio_queue.get(timeout=0.1)
                audio_chunks.append(chunk)
            except queue.Empty:
                # 检查是否还有新数据
                if not self.is_recording:
                    break
                time.sleep(0.05)
                if self.audio_queue.empty():
                    break
        
        return b"".join(audio_chunks)
    
    def start_playback(self, device_index: Optional[int] = None) -> None:
        """
        开始播放
        
        Args:
            device_index: 音频设备索引
        """
        if self.is_playing:
            return
        
        self.is_playing = True
        
        try:
            import pyaudio
        except ImportError:
            raise ImportError("PyAudio is required for playback")
        
        self.play_p = pyaudio.PyAudio()
        
        def play_thread(audio_data: bytes):
            try:
                stream = self.play_p.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=self.sample_rate,
                    output=True,
                    output_device_index=device_index,
                )
                
                stream.write(audio_data)
                stream.stop_stream()
                stream.close()
            
            finally:
                self.is_playing = False
                self.play_p.terminate()
        
        self.play_thread = threading.Thread(target=play_thread, daemon=True)
    
    def play_audio(self, audio_data: bytes, device_index: Optional[int] = None) -> None:
        """
        播放音频
        
        Args:
            audio_data: 音频数据
            device_index: 音频设备索引
        """
        try:
            import pyaudio
        except ImportError:
            raise ImportError("PyAudio is required for playback")
        
        p = pyaudio.PyAudio()
        
        try:
            stream = p.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=self.sample_rate,
                output=True,
                output_device_index=device_index,
            )
            
            stream.write(audio_data)
            stream.stop_stream()
            stream.close()
        
        finally:
            p.terminate()
    
    def clear_buffer(self) -> None:
        """清空缓冲区"""
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break


class StreamingChatbot:
    """流式对话 chatbot"""
    
    def __init__(
        self,
        dashscope_client,
        dify_client,
        audio_processor,
    ):
        """
        初始化流式对话 chatbot
        
        Args:
            dashscope_client: Dashscope 客户端
            dify_client: Dify 客户端
            audio_processor: 音频处理器
        """
        self.dashscope = dashscope_client
        self.dify = dify_client
        self.audio = audio_processor
        
        self.stream_handler = AudioStreamHandler(
            sample_rate=16000,
            chunk_size=1024,
        )
        
        self.conversation_id: Optional[str] = None
        self.user_id = "default-user"
    
    def listen_and_respond(self) -> tuple[str, str, bytes]:
        """
        监听并回复
        
        Returns:
            (用户语音识别文本, AI 回复文本, AI 语音数据)
        """
        # 1. 录制音频
        print("🎙️ 正在录音...")
        self.stream_handler.start_recording()
        
        # 等待用户说话 (可以根据实际情况调整)
        import time
        time.sleep(3)  # 录制3秒
        
        audio_data = self.stream_handler.get_all_audio()
        self.stream_handler.stop_recording()
        
        if not audio_data:
            raise ValueError("No audio recorded")
        
        print("✅ 录音完成")
        
        # 2. 语音识别
        print("🔄 正在识别语音...")
        user_text = self.dashscope.speech_to_text(
            audio_data=audio_data,
            format="wav",
            sample_rate=16000,
        )
        print(f"👤 你说: {user_text}")
        
        # 3. 调用 Dify API
        print("🤖 正在思考...")
        ai_text = ""
        for chunk in self.dify.send_message_stream(
            query=user_text,
            user=self.user_id,
            conversation_id=self.conversation_id,
        ):
            if "answer" in chunk:
                ai_text += chunk["answer"]
        
        print(f"💬 AI: {ai_text}")
        
        # 4. 语音合成
        print("🔊 正在合成语音...")
        ai_audio = self.dashscope.text_to_speech(
            text=ai_text,
            format="wav",
        )
        
        # 5. 播放 AI 语音
        print("🔈 正在播放回复...")
        self.stream_handler.play_audio(ai_audio)
        
        return user_text, ai_text, ai_audio
    
    def chat_text(self, user_text: str) -> tuple[str, bytes]:
        """
        文本对话
        
        Args:
            user_text: 用户输入
            
        Returns:
            (AI 回复文本, AI 语音数据)
        """
        # 调用 Dify API
        ai_text = ""
        for chunk in self.dify.send_message_stream(
            query=user_text,
            user=self.user_id,
            conversation_id=self.conversation_id,
        ):
            if "answer" in chunk:
                ai_text += chunk["answer"]
        
        # 语音合成
        ai_audio = self.dashscope.text_to_speech(
            text=ai_text,
            format="wav",
        )
        
        return ai_text, ai_audio
    
    def reset_conversation(self) -> None:
        """重置对话"""
        self.conversation_id = None
