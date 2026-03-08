"""
Dify Speech Chatbot - Streamlit Web UI
"""

import streamlit as st
import os
import io
import base64
import json
from pathlib import Path

from utils import get_dashscope_client, get_dify_client, get_audio_processor
from audio import AudioStreamHandler

# Page config
st.set_page_config(
    page_title="Dify Speech Chatbot",
    page_icon="🤖",
    layout="wide",
)

# Custom CSS
st.markdown("""
<style>
    .stButton > button {
        width: 100%;
        border-radius: 10px;
        height: 50px;
        font-size: 16px;
    }
    .chat-message {
        padding: 15px;
        border-radius: 10px;
        margin-bottom: 10px;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .ai-message {
        background-color: #f3e5f5;
        border-left: 4px solid #9c27b0;
    }
    .status-indicator {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        margin-right: 5px;
    }
    .status-recording {
        background-color: #f44336;
        animation: pulse 1s infinite;
    }
    .status-idle {
        background-color: #4caf50;
    }
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.5; }
        100% { opacity: 1; }
    }
</style>
""", unsafe_allow_html=True)


class ChatbotUI:
    """Chatbot Web UI"""
    
    def __init__(self):
        self._init_clients()
        self._init_session_state()
        self.audio_handler = AudioStreamHandler(sample_rate=16000)
    
    def _init_clients(self):
        """初始化客户端"""
        # 获取 API Keys
        self.dashscope_api_key = os.getenv("DASHSCOPE_API_KEY", "")
        self.dify_api_key = os.getenv("DIFY_API_KEY", "")
        self.dify_base_url = os.getenv("DIFY_BASE_URL", "https://api.dify.ai/v1")
        self.dify_app_id = os.getenv("DIFY_APP_ID", "")
        
        # 检查是否已配置
        self.is_configured = all([
            self.dashscope_api_key,
            self.dify_api_key,
            self.dify_app_id,
        ])
    
    def _init_session_state(self):
        """初始化会话状态"""
        if "messages" not in st.session_state:
            st.session_state.messages = []
        
        if "is_recording" not in st.session_state:
            st.session_state.is_recording = False
        
        if "audio_data" not in st.session_state:
            st.session_state.audio_data = None
    
    def _setup_sidebar(self):
        """设置侧边栏"""
        with st.sidebar:
            st.title("⚙️ 配置")
            
            # API 配置
            st.subheader("API Keys")
            
            dashscope_key = st.text_input(
                "Dashscope API Key",
                value=self.dashscope_api_key,
                type="password",
                help="从阿里云 Dashscope 控制台获取"
            )
            
            dify_key = st.text_input(
                "Dify API Key",
                value=self.dify_api_key,
                type="password",
                help="从 Dify 控制台获取"
            )
            
            dify_url = st.text_input(
                "Dify Base URL",
                value=self.dify_base_url,
                help="Dify API 地址"
            )
            
            dify_app = st.text_input(
                "Dify App ID",
                value=self.dify_app_id,
                help="Dify 应用 ID"
            )
            
            # 保存配置
            if st.button("💾 保存配置"):
                os.environ["DASHSCOPE_API_KEY"] = dashscope_key
                os.environ["DIFY_API_KEY"] = dify_key
                os.environ["DIFY_BASE_URL"] = dify_url
                os.environ["DIFY_APP_ID"] = dify_app
                st.success("✅ 配置已保存!")
                st.rerun()
            
            st.divider()
            
            # 语音设置
            st.subheader("🎤 语音设置")
            
            tts_voice = st.selectbox(
                "TTS 音色",
                [
                    "azure_male_shaanxi",
                    "azure_female_shaanxi",
                    "xiaoyan",
                    "xiaoyun",
                ],
                index=0,
            )
            
            st.session_state.tts_voice = tts_voice
            
            st.divider()
            
            # 操作
            st.subheader("🗑️ 操作")
            
            if st.button("清空对话历史"):
                st.session_state.messages = []
                st.rerun()
            
            if st.button("重置配置"):
                st.session_state.is_recording = False
                st.rerun()
    
    def _render_chat_messages(self):
        """渲染聊天消息"""
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                
                # 如果有音频，播放按钮
                if "audio" in msg and msg["audio"]:
                    audio_bytes = msg["audio"]
                    st.audio(audio_bytes, format="audio/wav")
    
    def _handle_voice_input(self):
        """处理语音输入"""
        col1, col2 = st.columns([1, 1])
        
        with col1:
            if st.session_state.is_recording:
                if st.button("🛑 停止录音", type="primary"):
                    st.session_state.is_recording = False
                    st.rerun()
            else:
                if st.button("🎙️ 开始录音"):
                    st.session_state.is_recording = True
                    st.rerun()
        
        with col2:
            # 录音状态指示
            if st.session_state.is_recording:
                st.markdown(
                    '<span class="status-indicator status-recording"></span> 正在录音...',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<span class="status-indicator status-idle"></span> 等待录音',
                    unsafe_allow_html=True,
                )
    
    def _handle_text_input(self):
        """处理文本输入"""
        if prompt := st.chat_input("输入消息..."):
            # 添加用户消息
            st.session_state.messages.append({
                "role": "user",
                "content": prompt,
            })
            
            # 获取 AI 回复
            with st.spinner("🤖 AI 思考中..."):
                try:
                    # 调用 Dify API
                    ai_text = ""
                    client = get_dashscope_client()
                    dify = get_dify_client()
                    
                    for chunk in dify.send_message_stream(
                        query=prompt,
                        user="streamlit-user",
                    ):
                        if "answer" in chunk:
                            ai_text += chunk["answer"]
                    
                    # 语音合成
                    if ai_text:
                        ai_audio = client.text_to_speech(
                            text=ai_text,
                            voice=st.session_state.get("tts_voice", "azure_male_shaanxi"),
                        )
                    else:
                        ai_audio = None
                    
                    # 添加 AI 消息
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": ai_text,
                        "audio": ai_audio,
                    })
                    
                except Exception as e:
                    st.error(f"❌ 错误: {str(e)}")
            
            st.rerun()
    
    def _render_main(self):
        """渲染主界面"""
        st.title("🤖 Dify Speech Chatbot")
        st.markdown("实时语音对话机器人 | 基于 Dashscope + Dify")
        
        if not self.is_configured:
            st.warning("⚠️ 请先在侧边栏配置 API Keys")
            self._setup_sidebar()
            return
        
        # 聊天消息
        self._render_chat_messages()
        
        st.divider()
        
        # 语音输入
        self._handle_voice_input()
        
        st.divider()
        
        # 文本输入
        self._handle_text_input()
    
    def run(self):
        """运行应用"""
        self._setup_sidebar()
        self._render_main()


def main():
    """主函数"""
    ui = ChatbotUI()
    ui.run()


if __name__ == "__main__":
    main()
