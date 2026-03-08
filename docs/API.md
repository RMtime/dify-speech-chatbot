# API Documentation

## Dify Speech Chatbot API

### 概述

Dify Speech Chatbot 提供 REST API 和 WebSocket 两种接口方式。

### REST API

#### 1. 文本聊天

**端点:** `POST /api/chat`

**请求头:**
```
Content-Type: application/json
```

**请求体:**
```json
{
  "query": "你好",
  "user": "user-123"
}
```

**响应:**
```json
{
  "text": "你好，很高兴见到你！",
  "audio": "UklGRiQAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQAAAAA="
}
```

#### 2. 语音识别

**端点:** `POST /api/speech-to-text`

**请求头:**
```
Content-Type: multipart/form-data
```

**请求体:**
```
audio: <audio file>
```

**响应:**
```json
{
  "text": "你好"
}
```

#### 3. 语音合成

**端点:** `POST /api/text-to-speech`

**请求头:**
```
Content-Type: application/json
```

**请求体:**
```json
{
  "text": "你好，很高兴见到你！",
  "voice": "azure_male_shaanxi"
}
```

**响应:**
```
Content-Type: audio/wav
Content-Disposition: attachment; filename=output.wav

<binary audio data>
```

### WebSocket API

#### 连接

```
ws://localhost:5000/socket.io/
```

#### 事件

##### 1. 开始录音

**客户端发送:**
```json
{
  "event": "start_recording"
}
```

**服务端响应:**
```json
{
  "event": "recording_started"
}
```

##### 2. 停止录音

**客户端发送:**
```json
{
  "event": "stop_recording"
}
```

**服务端响应:**
```json
{
  "event": "recording_stopped",
  "audio": "<audio data>"
}
```

##### 3. 发送音频数据

**客户端发送:**
```json
{
  "event": "audio_data",
  "audio": "<audio bytes>"
}
```

**服务端响应:**
```json
{
  "event": "ai_response",
  "text": "你好"
}
```

```json
{
  "event": "ai_audio",
  "audio": "<audio bytes>"
}
```

### Python SDK

#### 初始化客户端

```python
from utils import get_dashscope_client, get_dify_client

# 初始化 Dashscope 客户端
dashscope = get_dashscope_client()

# 初始化 Dify 客户端
dify = get_dify_client()
```

#### 语音识别

```python
# 从文件
with open("audio.wav", "rb") as f:
    text = dashscope.speech_to_text(f.read())

# 从字节
text = dashscope.speech_to_text(audio_bytes)
```

#### 语音合成

```python
# 文本转语音
audio = dashscope.text_to_speech("你好")

# 指定音色
audio = dashscope.text_to_speech(
    text="你好",
    voice="azure_male_shaanxi",
    speed_ratio=1.0,
)
```

#### 文本对话

```python
# 非流式
response = dify.send_message("你好")
print(response["answer"])

# 流式
for chunk in dify.send_message_stream("你好"):
    if "answer" in chunk:
        print(chunk["answer"], end="")
```

### 错误处理

所有 API 可能返回以下错误：

```json
{
  "error": "Error message"
}
```

常见错误代码：

- `400`: 请求参数错误
- `401`: API Key 无效
- `429`: 请求频率超限
- `500`: 服务器内部错误
