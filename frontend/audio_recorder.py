import sys
import os
import wave
import threading
from datetime import datetime

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    pyaudio = None
    PYAUDIO_AVAILABLE = False

try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    sr = None
    SPEECH_RECOGNITION_AVAILABLE = False

class AudioRecorder:
    def __init__(self):
        self.chunk = 1024
        self.format = pyaudio.paInt16 if PYAUDIO_AVAILABLE else None
        self.channels = 1
        self.rate = 16000
        self.is_recording = False
        self.frames = []
        self.audio = pyaudio.PyAudio() if PYAUDIO_AVAILABLE else None
        self.stream = None
        self.record_thread = None
        self.recognizer = sr.Recognizer() if SPEECH_RECOGNITION_AVAILABLE else None
        self.temp_dir = "temp_audio"
        os.makedirs(self.temp_dir, exist_ok=True)
        self.error_message = ""
    
    def is_available(self):
        return PYAUDIO_AVAILABLE and SPEECH_RECOGNITION_AVAILABLE
    
    def get_error_message(self):
        if not PYAUDIO_AVAILABLE:
            return "PyAudio 未安装，请运行: pip install pyaudio"
        if not SPEECH_RECOGNITION_AVAILABLE:
            return "SpeechRecognition 未安装，请运行: pip install SpeechRecognition"
        return self.error_message
    
    def start_recording(self):
        if not self.is_available():
            self.error_message = self.get_error_message()
            return False
        
        if self.is_recording:
            return True
        
        self.is_recording = True
        self.frames = []
        self.error_message = ""
        
        try:
            self.stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.rate,
                input=True,
                frames_per_buffer=self.chunk
            )
            
            self.record_thread = threading.Thread(target=self._record_audio)
            self.record_thread.daemon = True
            self.record_thread.start()
            
            return True
        except Exception as e:
            self.error_message = f"开始录音失败: {str(e)}"
            self.is_recording = False
            return False
    
    def _record_audio(self):
        while self.is_recording:
            try:
                data = self.stream.read(self.chunk)
                self.frames.append(data)
            except Exception as e:
                self.error_message = f"录音中出错: {str(e)}"
                break
    
    def stop_recording(self):
        if not self.is_available():
            return None
        
        if not self.is_recording:
            return None
        
        self.is_recording = False
        
        if self.record_thread:
            self.record_thread.join(timeout=2)
        
        if self.stream:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except:
                pass
        
        if not self.frames:
            self.error_message = "未录制到音频数据"
            return None
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(self.temp_dir, f"recording_{timestamp}.wav")
            
            wf = wave.open(filename, 'wb')
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.audio.get_sample_size(self.format))
            wf.setframerate(self.rate)
            wf.writeframes(b''.join(self.frames))
            wf.close()
            
            return filename
        except Exception as e:
            self.error_message = f"保存音频文件失败: {str(e)}"
            return None
    
    def transcribe_audio(self, audio_file, language="zh-CN"):
        if not SPEECH_RECOGNITION_AVAILABLE:
            return "SpeechRecognition 库未安装"
        
        if not self.recognizer:
            self.recognizer = sr.Recognizer()
        
        try:
            with sr.AudioFile(audio_file) as source:
                audio_data = self.recognizer.record(source)
            
            try:
                text = self.recognizer.recognize_google(audio_data, language=language)
                return text
            except sr.UnknownValueError:
                return "无法识别语音内容，请确保录音清晰"
            except sr.RequestError as e:
                return f"语音识别服务错误（需要网络连接）: {e}"
        
        except Exception as e:
            return f"语音转文字失败: {str(e)}"
    
    def transcribe_audio_whisper(self, audio_file, language="zh"):
        try:
            import whisper
            
            model = whisper.load_model("base")
            result = model.transcribe(audio_file, language=language)
            return result["text"]
        except ImportError:
            return "Whisper 未安装，请运行: pip install openai-whisper"
        except Exception as e:
            return f"Whisper 识别失败: {str(e)}"
    
    def get_audio_devices(self):
        if not PYAUDIO_AVAILABLE or not self.audio:
            return []
        
        device_list = []
        try:
            for i in range(self.audio.get_device_count()):
                device_info = self.audio.get_device_info_by_index(i)
                if device_info['maxInputChannels'] > 0:
                    device_list.append({
                        'index': i,
                        'name': device_info['name'],
                        'channels': device_info['maxInputChannels']
                    })
        except:
            pass
        return device_list
    
    def __del__(self):
        if hasattr(self, 'stream') and self.stream:
            try:
                self.stream.close()
            except:
                pass
        if hasattr(self, 'audio') and self.audio:
            try:
                self.audio.terminate()
            except:
                pass
