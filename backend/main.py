from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from language_detector import LanguageDetector
import json
import os
import tempfile

app = FastAPI(title="实时会议多语言识别辅助工具")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

detector = LanguageDetector()

class TextRequest(BaseModel):
    text: str

class Segment(BaseModel):
    text: str
    timestamp: Optional[float] = None

class MeetingSummaryRequest(BaseModel):
    segments: List[Segment]

class AudioTranscriptionRequest(BaseModel):
    language: Optional[str] = "zh-CN"

@app.get("/")
async def root():
    return {"message": "实时会议多语言识别辅助工具 API"}

@app.post("/detect-language")
async def detect_language(request: TextRequest):
    lang_code, lang_name = detector.detect_language(request.text)
    return {
        "language_code": lang_code,
        "language_name": lang_name
    }

@app.post("/detect-word-level")
async def detect_word_level(request: TextRequest):
    results = detector.detect_word_level(request.text)
    statistics = detector.calculate_statistics(results)
    return {
        "words": results,
        "statistics": statistics
    }

@app.post("/calculate-statistics")
async def calculate_statistics(request: TextRequest):
    word_results = detector.detect_word_level(request.text)
    statistics = detector.calculate_statistics(word_results)
    return statistics

@app.post("/generate-meeting-summary")
async def generate_meeting_summary(request: MeetingSummaryRequest):
    segments = [{"text": s.text, "timestamp": s.timestamp} for s in request.segments]
    summary = detector.generate_meeting_summary(segments)
    return summary

@app.post("/transcribe-audio")
async def transcribe_audio(
    file: UploadFile = File(...),
    language: str = Form("zh-CN")
):
    try:
        import speech_recognition as sr
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
            temp_file.write(await file.read())
            temp_file_path = temp_file.name
        
        recognizer = sr.Recognizer()
        
        with sr.AudioFile(temp_file_path) as source:
            audio_data = recognizer.record(source)
        
        try:
            text = recognizer.recognize_google(audio_data, language=language)
            
            word_results = detector.detect_word_level(text)
            statistics = detector.calculate_statistics(word_results)
            
            os.unlink(temp_file_path)
            
            return {
                "success": True,
                "text": text,
                "words": word_results,
                "statistics": statistics
            }
        except sr.UnknownValueError:
            os.unlink(temp_file_path)
            return {"success": False, "error": "无法识别语音内容"}
        except sr.RequestError as e:
            os.unlink(temp_file_path)
            return {"success": False, "error": f"语音识别服务错误: {e}"}
    
    except Exception as e:
        return {"success": False, "error": f"语音转文字失败: {e}"}

@app.post("/transcribe-audio-full")
async def transcribe_audio_full(
    file: UploadFile = File(...),
    language: str = Form("zh")
):
    try:
        try:
            import whisper
            import torch
            
            device = "cuda" if torch.cuda.is_available() else "cpu"
            model = whisper.load_model("base", device=device)
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
                temp_file.write(await file.read())
                temp_file_path = temp_file.name
            
            result = model.transcribe(temp_file_path, language=language)
            text = result["text"]
            
            word_results = detector.detect_word_level(text)
            statistics = detector.calculate_statistics(word_results)
            
            os.unlink(temp_file_path)
            
            return {
                "success": True,
                "text": text,
                "words": word_results,
                "statistics": statistics,
                "engine": "whisper"
            }
        except ImportError:
            return {
                "success": False,
                "error": "Whisper 未安装，请使用 /transcribe-audio 端点"
            }
    
    except Exception as e:
        return {"success": False, "error": f"Whisper 识别失败: {e}"}

@app.websocket("/ws/realtime")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                text = message.get("text", "")
                
                word_results = detector.detect_word_level(text)
                statistics = detector.calculate_statistics(word_results)
                
                response = {
                    "words": word_results,
                    "statistics": statistics,
                    "original_text": text
                }
                
                await websocket.send_json(response)
            except json.JSONDecodeError:
                await websocket.send_json({"error": "Invalid JSON"})
    except WebSocketDisconnect:
        print("客户端断开连接")
    except Exception as e:
        print(f"WebSocket 错误: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
