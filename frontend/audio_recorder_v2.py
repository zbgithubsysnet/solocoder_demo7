import sys
import os
import wave
import threading
import tempfile
from datetime import datetime
import json

AUDIO_BACKEND_NONE = 0
AUDIO_BACKEND_SOUNDDEVICE = 1
AUDIO_BACKEND_PYAUDIO = 2
AUDIO_BACKEND_WAVFILE = 3

class AudioRecorderBase:
    def __init__(self):
        self.is_recording = False
        self.record_thread = None
        self.temp_dir = "temp_audio"
        os.makedirs(self.temp_dir, exist_ok=True)
        self.error_message = ""
        self.audio_data = []
        self.sample_rate = 16000
        self.channels = 1
    
    def is_available(self):
        return False
    
    def get_error_message(self):
        return self.error_message
    
    def start_recording(self):
        return False
    
    def stop_recording(self):
        return None
    
    def get_devices(self):
        return []
    
    def transcribe_audio(self, audio_file, language="zh-CN"):
        return "语音识别功能未实现"

class SoundDeviceRecorder(AudioRecorderBase):
    def __init__(self):
        super().__init__()
        self.sd = None
        self.stream = None
        self._init_backend()
    
    def _init_backend(self):
        try:
            import sounddevice as sd
            self.sd = sd
            self.sample_rate = 16000
            print(f"SoundDevice 初始化成功，版本: {sd.__version__}")
        except ImportError as e:
            self.error_message = f"SoundDevice 未安装: {e}"
            print(self.error_message)
        except Exception as e:
            self.error_message = f"SoundDevice 初始化失败: {e}"
            print(self.error_message)
    
    def is_available(self):
        return self.sd is not None
    
    def get_devices(self):
        if not self.sd:
            return []
        try:
            devices = self.sd.query_devices()
            device_list = []
            for i, dev in enumerate(devices):
                if dev['max_input_channels'] > 0:
                    device_list.append({
                        'index': i,
                        'name': dev['name'],
                        'channels': dev['max_input_channels'],
                        'default_samplerate': dev['default_samplerate']
                    })
            return device_list
        except Exception as e:
            self.error_message = f"获取设备列表失败: {e}"
            return []
    
    def _audio_callback(self, indata, frames, time, status):
        if status:
            print(f"录音状态: {status}")
        self.audio_data.append(indata.copy())
    
    def start_recording(self):
        if not self.sd:
            self.error_message = "SoundDevice 不可用"
            return False
        
        try:
            self.audio_data = []
            self.stream = self.sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='int16',
                callback=self._audio_callback
            )
            self.stream.start()
            self.is_recording = True
            return True
        except Exception as e:
            self.error_message = f"开始录音失败: {str(e)}"
            print(f"SoundDevice 错误详情: {type(e).__name__}: {e}")
            return False
    
    def stop_recording(self):
        if not self.is_recording or not self.stream:
            return None
        
        try:
            self.stream.stop()
            self.stream.close()
            self.is_recording = False
            
            if not self.audio_data:
                self.error_message = "未录制到音频数据"
                return None
            
            import numpy as np
            recorded_audio = np.concatenate(self.audio_data, axis=0)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(self.temp_dir, f"recording_{timestamp}.wav")
            
            wf = wave.open(filename, 'wb')
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(recorded_audio.tobytes())
            wf.close()
            
            return filename
        except Exception as e:
            self.error_message = f"保存录音失败: {str(e)}"
            return None

class PyAudioRecorder(AudioRecorderBase):
    def __init__(self):
        super().__init__()
        self.pyaudio = None
        self.audio = None
        self.stream = None
        self.chunk = 1024
        self._init_backend()
    
    def _init_backend(self):
        try:
            import pyaudio
            self.pyaudio = pyaudio
            self.audio = pyaudio.PyAudio()
            print(f"PyAudio 初始化成功")
        except ImportError as e:
            self.error_message = f"PyAudio 未安装: {e}"
        except Exception as e:
            self.error_message = f"PyAudio 初始化失败: {e}"
    
    def is_available(self):
        return self.pyaudio is not None and self.audio is not None
    
    def get_devices(self):
        if not self.audio:
            return []
        try:
            device_list = []
            for i in range(self.audio.get_device_count()):
                device_info = self.audio.get_device_info_by_index(i)
                if device_info['maxInputChannels'] > 0:
                    device_list.append({
                        'index': i,
                        'name': device_info['name'],
                        'channels': device_info['maxInputChannels']
                    })
            return device_list
        except Exception as e:
            self.error_message = f"获取设备列表失败: {e}"
            return []
    
    def _record_thread(self):
        try:
            self.stream = self.audio.open(
                format=self.pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk
            )
            
            while self.is_recording:
                try:
                    data = self.stream.read(self.chunk, exception_on_overflow=False)
                    self.audio_data.append(data)
                except Exception as e:
                    print(f"录制中出错: {e}")
                    break
        except Exception as e:
            self.error_message = f"录音线程出错: {str(e)}"
            print(f"PyAudio 录音错误: {e}")
    
    def start_recording(self):
        if not self.is_available():
            self.error_message = "PyAudio 不可用"
            return False
        
        try:
            self.audio_data = []
            self.is_recording = True
            self.record_thread = threading.Thread(target=self._record_thread)
            self.record_thread.daemon = True
            self.record_thread.start()
            return True
        except Exception as e:
            self.error_message = f"开始录音失败: {str(e)}"
            self.is_recording = False
            return False
    
    def stop_recording(self):
        if not self.is_recording:
            return None
        
        self.is_recording = False
        
        if self.record_thread:
            self.record_thread.join(timeout=3)
        
        if self.stream:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except:
                pass
        
        if not self.audio_data:
            self.error_message = "未录制到音频数据"
            return None
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(self.temp_dir, f"recording_{timestamp}.wav")
            
            wf = wave.open(filename, 'wb')
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.audio.get_sample_size(self.pyaudio.paInt16))
            wf.setframerate(self.sample_rate)
            wf.writeframes(b''.join(self.audio_data))
            wf.close()
            
            return filename
        except Exception as e:
            self.error_message = f"保存音频文件失败: {str(e)}"
            return None

class UniversalAudioRecorder:
    def __init__(self):
        self.backends = []
        self.active_backend = None
        self.error_messages = []
        self._init_backends()
    
    def _init_backends(self):
        print("正在初始化音频后端...")
        
        sd_recorder = SoundDeviceRecorder()
        if sd_recorder.is_available():
            self.backends.append(('sounddevice', sd_recorder))
            print(f"✓ SoundDevice 后端可用，设备数: {len(sd_recorder.get_devices())}")
        
        pa_recorder = PyAudioRecorder()
        if pa_recorder.is_available():
            self.backends.append(('pyaudio', pa_recorder))
            print(f"✓ PyAudio 后端可用，设备数: {len(pa_recorder.get_devices())}")
        
        if not self.backends:
            print("✗ 没有可用的音频后端")
            self.error_messages.append("未找到可用的音频录制后端")
            self.error_messages.append("请安装: pip install sounddevice numpy")
            self.error_messages.append("或: pip install pyaudio")
        else:
            self.active_backend = self.backends[0][1]
            print(f"使用默认后端: {self.backends[0][0]}")
    
    def is_available(self):
        return len(self.backends) > 0
    
    def get_error_message(self):
        if self.active_backend:
            return self.active_backend.get_error_message()
        return "\n".join(self.error_messages)
    
    def get_available_backends(self):
        return [name for name, _ in self.backends]
    
    def set_backend(self, backend_name):
        for name, backend in self.backends:
            if name == backend_name:
                self.active_backend = backend
                return True
        return False
    
    def get_devices(self):
        if self.active_backend:
            return self.active_backend.get_devices()
        return []
    
    def start_recording(self):
        if not self.active_backend:
            return False
        
        success = self.active_backend.start_recording()
        
        if not success and len(self.backends) > 1:
            print(f"当前后端失败，尝试其他后端...")
            for name, backend in self.backends:
                if backend != self.active_backend:
                    print(f"尝试后端: {name}")
                    success = backend.start_recording()
                    if success:
                        self.active_backend = backend
                        break
        
        return success
    
    def stop_recording(self):
        if self.active_backend:
            return self.active_backend.stop_recording()
        return None
    
    def is_recording(self):
        if self.active_backend:
            return self.active_backend.is_recording
        return False

class SpeechRecognizer:
    def __init__(self):
        self.sr = None
        self.error_message = ""
        self._init_recognizer()
    
    def _init_recognizer(self):
        try:
            import speech_recognition as sr
            self.sr = sr
            print("SpeechRecognition 初始化成功")
        except ImportError as e:
            self.error_message = f"SpeechRecognition 未安装: {e}"
        except Exception as e:
            self.error_message = f"SpeechRecognition 初始化失败: {e}"
    
    def is_available(self):
        return self.sr is not None
    
    def get_error_message(self):
        return self.error_message
    
    def recognize_file(self, audio_file, language="zh-CN"):
        if not self.sr:
            return False, "语音识别库不可用"
        
        try:
            recognizer = self.sr.Recognizer()
            
            with self.sr.AudioFile(audio_file) as source:
                recognizer.adjust_for_ambient_noise(source)
                audio_data = recognizer.record(source)
            
            try:
                text = recognizer.recognize_google(audio_data, language=language)
                return True, text
            except self.sr.UnknownValueError:
                return False, "无法识别语音内容，请确保录音清晰"
            except self.sr.RequestError as e:
                return False, f"语音识别服务错误（需要网络连接）: {str(e)}"
        
        except Exception as e:
            return False, f"语音识别失败: {str(e)}"
    
    def test_microphone(self, duration=3):
        if not self.sr:
            return False, "语音识别库不可用"
        
        try:
            recognizer = self.sr.Recognizer()
            mic = self.sr.Microphone()
            
            print(f"请说话（测试录音 {duration} 秒）...")
            with mic as source:
                recognizer.adjust_for_ambient_noise(source)
                audio = recognizer.listen(source, timeout=duration + 2)
            
            print("正在识别...")
            try:
                text = recognizer.recognize_google(audio, language="zh-CN")
                return True, f"测试成功！识别到: {text}"
            except:
                return True, "麦克风测试成功（但未能识别语音内容）"
                
        except Exception as e:
            return False, f"麦克风测试失败: {str(e)}"

def get_audio_system_status():
    status = {
        'recorder_available': False,
        'recognition_available': False,
        'backends': [],
        'devices': [],
        'errors': []
    }
    
    recorder = UniversalAudioRecorder()
    recognizer = SpeechRecognizer()
    
    status['recorder_available'] = recorder.is_available()
    status['recognition_available'] = recognizer.is_available()
    status['backends'] = recorder.get_available_backends()
    status['devices'] = recorder.get_devices()
    
    if not recorder.is_available():
        status['errors'].append(recorder.get_error_message())
    if not recognizer.is_available():
        status['errors'].append(recognizer.get_error_message())
    
    return status

if __name__ == "__main__":
    print("=" * 60)
    print("音频系统诊断")
    print("=" * 60)
    
    status = get_audio_system_status()
    
    print(f"\n录音功能可用: {'是' if status['recorder_available'] else '否'}")
    print(f"语音识别可用: {'是' if status['recognition_available'] else '否'}")
    print(f"可用后端: {status['backends']}")
    
    print(f"\n检测到 {len(status['devices'])} 个录音设备:")
    for dev in status['devices']:
        print(f"  [{dev['index']}] {dev['name']} ({dev['channels']} 通道)")
    
    if status['errors']:
        print("\n错误信息:")
        for err in status['errors']:
            print(f"  - {err}")
    
    print("\n" + "=" * 60)
