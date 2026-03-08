"""
集成测试
"""

import os
import pytest
from unittest.mock import Mock, patch, MagicMock

# 设置测试环境变量
os.environ["DASHSCOPE_API_KEY"] = "test-key"
os.environ["DIFY_API_KEY"] = "test-key"
os.environ["DIFY_APP_ID"] = "test-app-id"


class TestIntegration:
    """集成测试"""
    
    def test_client_initialization(self):
        """测试客户端初始化"""
        from utils import get_dashscope_client, get_dify_client, get_audio_processor
        
        dashscope = get_dashscope_client()
        assert dashscope is not None
        
        dify = get_dify_client()
        assert dify is not None
        
        audio = get_audio_processor()
        assert audio is not None
    
    def test_audio_processor(self):
        """测试音频处理器"""
        from utils import get_audio_processor
        
        audio = get_audio_processor()
        
        # 测试 bytes 转 numpy
        test_bytes = b"\x00\x01\x02\x03"
        arr = audio.bytes_to_numpy(test_bytes)
        assert len(arr) == 4
        
        # 测试 numpy 转 bytes
        back_bytes = audio.numpy_to_bytes(arr)
        assert back_bytes == test_bytes
    
    def test_resample(self):
        """测试重采样"""
        from utils import get_audio_processor
        import numpy as np
        
        audio = get_audio_processor()
        
        # 原始音频 (1秒，16kHz)
        orig_sr = 16000
        original = np.random.randn(orig_sr)
        
        # 重采样到 8kHz
        resampled = audio.resample(original, orig_sr, 8000)
        
        # 8kHz 1秒应该是 8000 个样本
        assert len(resampled) == 8000
    
    def test_normalize(self):
        """测试归一化"""
        from utils import get_audio_processor
        import numpy as np
        
        audio = get_audio_processor()
        
        # 创建测试音频
        test_audio = np.random.randn(16000) * 0.1
        
        # 归一化
        normalized = audio.normalize(test_audio, target_level=-20.0)
        
        # 验证归一化有效
        assert normalized.max() <= 1.0
    
    def test_create_wav_bytes(self):
        """测试创建 WAV 字节"""
        from utils import get_audio_processor
        import numpy as np
        
        audio = get_audio_processor()
        
        # 创建测试音频
        test_audio = np.random.randint(-32768, 32767, 16000, dtype=np.int16)
        
        # 创建 WAV
        wav_bytes = audio.create_wav_bytes(test_audio, sample_rate=16000)
        
        # 验证 WAV 头
        assert wav_bytes[:4] == b"RIFF"
        assert wav_bytes[8:12] == b"WAVE"


class TestStreamingChatbot:
    """测试流式 Chatbot"""
    
    def test_init_streaming_chatbot(self):
        """测试初始化流式 Chatbot"""
        from utils import get_dashscope_client, get_dify_client, get_audio_processor
        from audio import StreamingChatbot
        
        dashscope = get_dashscope_client()
        dify = get_dify_client()
        audio = get_audio_processor()
        
        chatbot = StreamingChatbot(dashscope, dify, audio)
        
        assert chatbot.dashscope is not None
        assert chatbot.dify is not None
        assert chatbot.audio is not None
        assert chatbot.user_id == "default-user"
    
    def test_reset_conversation(self):
        """测试重置对话"""
        from utils import get_dashscope_client, get_dify_client, get_audio_processor
        from audio import StreamingChatbot
        
        dashscope = get_dashscope_client()
        dify = get_dify_client()
        audio = get_audio_processor()
        
        chatbot = StreamingChatbot(dashscope, dify, audio)
        
        # 设置 conversation_id
        chatbot.conversation_id = "test-id"
        
        # 重置
        chatbot.reset_conversation()
        
        assert chatbot.conversation_id is None
