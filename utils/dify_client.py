"""
Dify API 客户端
"""

import os
import json
import requests
from typing import Optional, Generator, Dict, Any, Union
from urllib.parse import urljoin


class DifyClient:
    """Dify API 客户端"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://api.dify.ai/v1",
        app_id: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
    ):
        """
        初始化 Dify 客户端
        
        Args:
            api_key: Dify API Key
            base_url: Dify API 基础 URL
            app_id: Dify 应用 ID
            timeout: 请求超时时间 (秒)
            max_retries: 最大重试次数
        """
        self.api_key = api_key or os.getenv("DIFY_API_KEY")
        if not self.api_key:
            raise ValueError("DIFY_API_KEY is required")
        
        self.base_url = base_url or os.getenv("DIFY_BASE_URL", "https://api.dify.ai/v1")
        self.app_id = app_id or os.getenv("DIFY_APP_ID")
        self.timeout = timeout
        self.max_retries = max_retries
        
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        })
    
    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        stream: bool = False,
    ) -> Union[requests.Response, Generator[str, None, None]]:
        """
        发送 HTTP 请求
        
        Args:
            method: HTTP 方法
            endpoint: API 端点
            params: URL 参数
            json_data: JSON 请求体
            stream: 是否使用流式响应
            
        Returns:
            响应对象或流式生成器
        """
        url = urljoin(self.base_url, endpoint)
        
        if stream:
            # 流式请求
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=json_data,
                stream=True,
                timeout=None,  # 流式请求不使用超时
            )
            response.raise_for_status()
            
            def generate():
                for line in response.iter_lines():
                    if line:
                        line = line.decode("utf-8")
                        if line.startswith("data: "):
                            data = line[6:]  # 去掉 "data: " 前缀
                            if data == "[DONE]":
                                break
                            try:
                                yield json.loads(data)
                            except json.JSONDecodeError:
                                continue
            
            return generate()
        else:
            # 普通请求
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=json_data,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response
    
    def send_message(
        self,
        query: str,
        user: str = "default-user",
        inputs: Optional[Dict] = None,
        files: Optional[list] = None,
        conversation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        发送消息 (非流式)
        
        Args:
            query: 用户输入
            user: 用户标识
            inputs: 额外的输入参数
            files: 上传的文件
            conversation_id: 对话 ID
            
        Returns:
            响应数据
        """
        endpoint = f"/chat-messages"
        
        payload = {
            "inputs": inputs or {},
            "query": query,
            "response_mode": "blocking",
            "user": user,
        }
        
        if conversation_id:
            payload["conversation_id"] = conversation_id
        
        if files:
            # 文件上传需要使用 multipart/form-data
            files_payload = [("files", (f["name"], f["content"], f.get("type", "application/octet-stream"))) for f in files]
            response = self.session.post(
                urljoin(self.base_url, endpoint),
                data={"inputs": json.dumps(payload["inputs"]), "query": query, "response_mode": "blocking", "user": user},
                files=files_payload,
            )
            response.raise_for_status()
            return response.json()
        
        response = self._request("POST", endpoint, json_data=payload)
        return response.json()
    
    def send_message_stream(
        self,
        query: str,
        user: str = "default-user",
        inputs: Optional[Dict] = None,
        files: Optional[list] = None,
        conversation_id: Optional[str] = None,
    ) -> Generator[Dict[str, None], None, None]:
        """
        发送消息 (流式)
        
        Args:
            query: 用户输入
            user: 用户标识
            inputs: 额外的输入参数
            files: 上传的文件
            conversation_id: 对话 ID
            
        Yields:
            流式响应数据块
        """
        endpoint = f"/chat-messages"
        
        payload = {
            "inputs": inputs or {},
            "query": query,
            "response_mode": "streaming",
            "user": user,
        }
        
        if conversation_id:
            payload["conversation_id"] = conversation_id
        
        if files:
            # 文件上传需要使用 multipart/form-data
            files_payload = [("files", (f["name"], f["content"], f.get("type", "application/octet-stream"))) for f in files]
            response = self.session.post(
                urljoin(self.base_url, endpoint),
                data={"inputs": json.dumps(payload["inputs"]), "query": query, "response_mode": "streaming", "user": user},
                files=files_payload,
                stream=True,
            )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            yield json.loads(data)
                        except json.JSONDecodeError:
                            continue
        else:
            generator = self._request("POST", endpoint, json_data=payload, stream=True)
            yield from generator
    
    def get_conversation_history(
        self,
        conversation_id: str,
        user: str = "default-user",
        limit: int = 20,
    ) -> Dict[str, Any]:
        """
        获取对话历史
        
        Args:
            conversation_id: 对话 ID
            user: 用户标识
            limit: 返回数量限制
            
        Returns:
            对话历史
        """
        endpoint = f"/conversations/{conversation_id}/messages"
        
        params = {
            "user": user,
            "limit": limit,
        }
        
        response = self._request("GET", endpoint, params=params)
        return response.json()
    
    def list_conversations(
        self,
        user: str = "default-user",
        limit: int = 20,
        first_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        获取对话列表
        
        Args:
            user: 用户标识
            limit: 返回数量限制
            first_id: 游标 (用于分页)
            
        Returns:
            对话列表
        """
        endpoint = "/conversations"
        
        params = {
            "user": user,
            "limit": limit,
        }
        
        if first_id:
            params["first_id"] = first_id
        
        response = self._request("GET", endpoint, params=params)
        return response.json()
    
    def delete_conversation(
        self,
        conversation_id: str,
        user: str = "default-user",
    ) -> Dict[str, Any]:
        """
        删除对话
        
        Args:
            conversation_id: 对话 ID
            user: 用户标识
            
        Returns:
            删除结果
        """
        endpoint = f"/conversations/{conversation_id}"
        
        params = {"user": user}
        
        response = self._request("DELETE", endpoint, params=params)
        return response.json()
    
    def get_app_info(self) -> Dict[str, Any]:
        """
        获取应用信息
        
        Returns:
            应用信息
        """
        if not self.app_id:
            raise ValueError("APP_ID is required")
        
        endpoint = f"/info"
        
        params = {"app_id": self.app_id}
        
        response = self._request("GET", endpoint, params=params)
        return response.json()
    
    def get_app_parameters(self) -> Dict[str, Any]:
        """
        获取应用参数配置
        
        Returns:
            应用参数
        """
        if not self.app_id:
            raise ValueError("APP_ID is required")
        
        endpoint = f"/parameters"
        
        params = {"app_id": self.app_id}
        
        response = self._request("GET", endpoint, params=params)
        return response.json()


# 便捷函数
def get_client(
    api_key: Optional[str] = None,
    base_url: str = "https://api.dify.ai/v1",
    app_id: Optional[str] = None,
) -> DifyClient:
    """获取 Dify 客户端实例"""
    return DifyClient(
        api_key=api_key,
        base_url=base_url,
        app_id=app_id,
    )
