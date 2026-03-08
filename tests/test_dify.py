"""
测试 - Dify 客户端
"""

import os
import pytest
from unittest.mock import Mock, patch, MagicMock

# 设置测试环境变量
os.environ["DIFY_API_KEY"] = "test-key"
os.environ["DIFY_BASE_URL"] = "https://api.dify.ai/v1"
os.environ["DIFY_APP_ID"] = "test-app-id"


class TestDifyClient:
    """测试 Dify 客户端"""
    
    def test_init_without_api_key(self):
        """测试无 API Key 初始化"""
        with pytest.raises(ValueError):
            with patch.dict(os.environ, {"DIFY_API_KEY": ""}):
                from utils.dify_client import DifyClient
                DifyClient()
    
    def test_init_with_api_key(self):
        """测试带 API Key 初始化"""
        from utils.dify_client import DifyClient
        client = DifyClient(api_key="test-key")
        assert client.api_key == "test-key"
        assert client.base_url == "https://api.dify.ai/v1"
        assert client.timeout == 30
    
    def test_init_with_custom_params(self):
        """测试带自定义参数初始化"""
        from utils.dify_client import DifyClient
        client = DifyClient(
            api_key="custom-key",
            base_url="https://custom.dify.ai/v1",
            app_id="custom-app",
            timeout=60,
        )
        assert client.api_key == "custom-key"
        assert client.base_url == "https://custom.dify.ai/v1"
        assert client.app_id == "custom-app"
        assert client.timeout == 60
    
    @patch("requests.Session.request")
    def test_send_message(self, mock_request):
        """测试发送消息"""
        from utils.dify_client import DifyClient
        
        # Mock 响应
        mock_response = Mock()
        mock_response.json.return_value = {
            "answer": "Hello, world!",
            "conversation_id": "test-conv-id",
        }
        mock_response.raise_for_status = Mock()
        mock_request.return_value = mock_response
        
        client = DifyClient(api_key="test-key", app_id="test-app")
        result = client.send_message("Hello")
        
        assert result["answer"] == "Hello, world!"
        assert result["conversation_id"] == "test-conv-id"
    
    @patch("requests.Session.request")
    def test_send_message_stream(self, mock_request):
        """测试发送消息（流式）"""
        from utils.dify_client import DifyClient
        
        # Mock 响应生成器
        def mock_iter_lines():
            yield b'data: {"answer": "Hello"}'
            yield b'data: {"answer": " World"}'
            yield b'data: [DONE]'
        
        mock_response = Mock()
        mock_response.iter_lines = mock_iter_lines
        mock_response.raise_for_status = Mock()
        mock_request.return_value = mock_response
        
        client = DifyClient(api_key="test-key", app_id="test-app")
        chunks = list(client.send_message_stream("Hello"))
        
        assert len(chunks) == 2
    
    def test_get_app_info_without_app_id(self):
        """测试获取应用信息（无 App ID）"""
        from utils.dify_client import DifyClient
        client = DifyClient(api_key="test-key")
        
        with pytest.raises(ValueError):
            client.get_app_info()
