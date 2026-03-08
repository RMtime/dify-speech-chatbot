"""
测试 - Dashscope 客户端
"""

import os
import pytest
from unittest.mock import Mock, patch, MagicMock

# 设置测试环境变量
os.environ["DASHSCOPE_API_KEY"] = "test-key"


class TestDashscopeClient:
    """测试 Dashscope 客户端"""
    
    def test_init_without_api_key(self):
        """测试无 API Key 初始化"""
        with pytest.raises(ValueError):
            with patch.dict(os.environ, {"DASHSCOPE_API_KEY": ""}):
                from utils.dashscope_client import DashscopeClient
                DashscopeClient()
    
    def test_init_with_api_key(self):
        """测试带 API Key 初始化"""
        with patch("dashscope.api_key", create=True):
            from utils.dashscope_client import DashscopeClient
            client = DashscopeClient(api_key="test-key")
            assert client.api_key == "test-key"
            assert client.stt_model == "paraformer-v2"
            assert client.tts_model == "cosyvoice-v2"
    
    def test_get_available_voices(self):
        """测试获取可用音色"""
        from utils.dashscope_client import DashscopeClient
        client = DashscopeClient(api_key="test-key")
        voices = client.get_available_voices()
        assert isinstance(voices, list)
        assert "azure_male_shaanxi" in voices
    
    def test_get_supported_formats(self):
        """测试获取支持的格式"""
        from utils.dashscope_client import DashscopeClient
        client = DashscopeClient(api_key="test-key")
        formats = client.get_supported_formats()
        assert "stt" in formats
        assert "tts" in formats
