# Dify Speech Chatbot 🤖🎙️

实时语音对话机器人 (Real-time Speech-to-Speech Chatbot)

## 功能特性 (Features)

- **Speech-to-Text (STT)**: 使用阿里云 Dashscope Paraformer 模型
- **Text-to-Speech (TTS)**: 使用阿里云 Dashscope CosyVoice 模型
- **AI 对话**: 集成 Dify API 实现智能对话
- **实时交互**: 支持实时语音流处理
- **Web UI**: 简洁的网页界面

## 技术栈

- **Python 3.9+**
- **Dashscope SDK**: 阿里云语音模型
- **Dify API**: LLM 应用平台
- **WebSocket**: 实时通信
- **Streamlit / Flask**: Web 界面

## 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/yourusername/dify-speech-chatbot.git
cd dify-speech-chatbot
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 API Keys
```

### 4. 运行应用

```bash
# 方式一: 使用 Streamlit (推荐)
streamlit run app/streamlit_app.py

# 方式二: 使用 Flask
python app/main.py
```

## 配置说明

### 环境变量

| 变量名 | 说明 | 必填 |
|--------|------|------|
| `DASHSCOPE_API_KEY` | 阿里云 Dashscope API Key | ✅ |
| `DIFY_API_KEY` | Dify API Key | ✅ |
| `DIFY_BASE_URL` | Dify API 基础 URL | ✅ |
| `DIFY_APP_ID` | Dify 应用 ID | ✅ |

### Dify 配置

1. 访问 [Dify](https://dify.ai/) 创建应用
2. 获取 API Key 和 App ID
3. 确保应用支持 API 调用

## 项目结构

```
dify-speech-chatbot/
├── app/
│   ├── __init__.py
│   ├── main.py              # Flask 主程序
│   ├── streamlit_app.py     # Streamlit UI
│   ├── client.py            # WebSocket 客户端
│   └── routes.py            # API 路由
├── utils/
│   ├── __init__.py
│   ├── dashscope_client.py  # Dashscope 客户端
│   ├── dify_client.py      # Dify API 客户端
│   └── audio_processor.py  # 音频处理
├── audio/
│   ├── __init__.py
│   └── stream_handler.py    # 流式音频处理
├── tests/
│   ├── test_dashscope.py
│   ├── test_dify.py
│   └── test_integration.py
├── docs/
│   └── API.md
├── .env.example
├── requirements.txt
├── config.yaml.example
├── README.md
└── LICENSE
```

## 使用方式

### 1. 启动服务

```bash
streamlit run app/streamlit_app.py
```

### 2. 打开浏览器

访问 `http://localhost:8501`

### 3. 开始对话

1. 点击 "开始录音" 按钮
2. 说话
3. 等待语音识别和 AI 回复
4. 播放 AI 语音回复

## 核心模块

### Dashscope 客户端

```python
from utils.dashscope_client import DashscopeClient

# 语音识别
client = DashscopeClient()
text = client.speech_to_text(audio_data)

# 语音合成
audio_data = client.text_to_speech("你好，我是 AI 助手")
```

### Dify 客户端

```python
from utils.dify_client import DifyClient

client = DifyClient(api_key="your-api-key", app_id="your-app-id")

# 发送消息
response = client.send_message("你好")

# 流式响应
for chunk in client.send_message_stream("你好"):
    print(chunk)
```

## 开发

### 运行测试

```bash
pytest tests/
```

### 代码规范

```bash
ruff check .
ruff format .
```

## 常见问题

### Q: 语音识别不准确怎么办？
A: 检查音频采样率是否为 16kHz，可调整 `audio/sample_rate` 配置。

### Q: Dify API 调用失败？
A: 确认 API Key 和 App ID 正确，检查 Dify 服务状态。

### Q: 语音合成速度慢？
A: 可尝试使用更短的文本或调整模型参数。

## 参考文档

- [Dashscope 文档](https://help.aliyun.com/document_detail/2710390.html)
- [Dify 文档](https://docs.dify.ai/)
- [Paraformer 模型](https://help.aliyun.com/document_detail/2710390.html)
- [CosyVoice 模型](https://help.aliyun.com/document_detail/2797241.html)

## License

MIT License
