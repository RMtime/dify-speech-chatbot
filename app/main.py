"""
Flask Web Server
"""

import os
import json
from flask import Flask, render_template, request, jsonify, send_file
from flask_socketio import SocketIO, emit
import io

from utils import get_dashscope_client, get_dify_client, get_audio_processor
from audio import AudioStreamHandler

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dify-speech-chatbot-secret")
socketio = SocketIO(app, cors_allowed_origins="*")

# 全局客户端
dashscope_client = None
dify_client = None
audio_processor = None
audio_handler = None


def init_clients():
    """初始化客户端"""
    global dashscope_client, dify_client, audio_processor, audio_handler
    
    dashscope_client = get_dashscope_client()
    dify_client = get_dify_client()
    audio_processor = get_audio_processor()
    audio_handler = AudioStreamHandler(sample_rate=16000)


@app.route("/")
def index():
    """首页"""
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    """文本聊天 API"""
    data = request.json
    query = data.get("query", "")
    user = data.get("user", "default-user")
    
    if not query:
        return jsonify({"error": "Query is required"}), 400
    
    try:
        # 调用 Dify API
        ai_text = ""
        for chunk in dify_client.send_message_stream(
            query=query,
            user=user,
        ):
            if "answer" in chunk:
                ai_text += chunk["answer"]
        
        # 语音合成
        ai_audio = dashscope_client.text_to_speech(text=ai_text)
        
        # 转换为 base64
        audio_b64 = io.BytesIO(ai_audio).getvalue()
        audio_b64 = audio_b64.encode("base64").decode("utf-8")
        
        return jsonify({
            "text": ai_text,
            "audio": audio_b64,
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/speech-to-text", methods=["POST"])
def speech_to_text():
    """语音识别 API"""
    if "audio" not in request.files:
        return jsonify({"error": "Audio file is required"}), 400
    
    try:
        audio_file = request.files["audio"]
        audio_data = audio_file.read()
        
        # 语音识别
        text = dashscope_client.speech_to_text(audio_data=audio_data)
        
        return jsonify({"text": text})
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/text-to-speech", methods=["POST"])
def text_to_speech():
    """语音合成 API"""
    data = request.json
    text = data.get("text", "")
    
    if not text:
        return jsonify({"error": "Text is required"}), 400
    
    try:
        # 语音合成
        audio_data = dashscope_client.text_to_speech(text=text)
        
        # 返回音频文件
        return send_file(
            io.BytesIO(audio_data),
            mimetype="audio/wav",
            as_attachment=True,
            download_name="output.wav",
        )
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@socketio.on("connect")
def handle_connect():
    """WebSocket 连接"""
    print("Client connected")
    emit("status", {"message": "Connected to server"})


@socketio.on("disconnect")
def handle_disconnect():
    """WebSocket 断开"""
    print("Client disconnected")


@socketio.on("audio_data")
def handle_audio_data(data):
    """处理音频数据"""
    try:
        audio_bytes = data["audio"]
        
        # 语音识别
        text = dashscope_client.speech_to_text(audio_bytes)
        
        # 调用 Dify API
        ai_text = ""
        for chunk in dify_client.send_message_stream(query=text):
            if "answer" in chunk:
                ai_text += chunk["answer"]
                emit("ai_response", {"text": ai_text, "delta": chunk["answer"]})
        
        # 语音合成
        ai_audio = dashscope_client.text_to_speech(text=ai_text)
        
        # 发送音频
        emit("ai_audio", {"audio": ai_audio})
        
    except Exception as e:
        emit("error", {"message": str(e)})


@socketio.on("start_recording")
def handle_start_recording():
    """开始录音"""
    try:
        audio_handler.start_recording()
        emit("recording_started")
    except Exception as e:
        emit("error", {"message": str(e)})


@socketio.on("stop_recording")
def handle_stop_recording():
    """停止录音"""
    try:
        audio_handler.stop_recording()
        audio_data = audio_handler.get_all_audio()
        emit("recording_stopped", {"audio": audio_data})
    except Exception as e:
        emit("error", {"message": str(e)})


if __name__ == "__main__":
    # 初始化客户端
    init_clients()
    
    # 启动服务器
    port = int(os.getenv("PORT", 5000))
    socketio.run(app, host="0.0.0.0", port=port, debug=True)
