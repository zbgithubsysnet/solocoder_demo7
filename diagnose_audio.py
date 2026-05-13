#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
import os

def print_header(title):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)

def check_python_version():
    print_header("Python 版本")
    print(f"  Python 版本: {sys.version}")
    return sys.version_info >= (3, 7)

def check_import(module_name, friendly_name):
    try:
        __import__(module_name)
        print(f"  ✓ {friendly_name} 已安装")
        return True
    except ImportError as e:
        print(f"  ✗ {friendly_name} 未安装: {e}")
        return False

def check_dependencies():
    print_header("依赖检查")
    
    deps = [
        ('numpy', 'NumPy (数值计算)'),
        ('sounddevice', 'SoundDevice (音频录制 - 推荐)'),
        ('soundfile', 'SoundFile (音频文件处理)'),
        ('speech_recognition', 'SpeechRecognition (语音识别)'),
        ('pyaudio', 'PyAudio (音频录制 - 备选)'),
    ]
    
    results = {}
    for module, friendly in deps:
        results[module] = check_import(module, friendly)
    
    return results

def test_sounddevice():
    print_header("SoundDevice 功能测试")
    
    try:
        import sounddevice as sd
        
        print(f"  版本: {sd.__version__}")
        
        print("\n  可用设备:")
        devices = sd.query_devices()
        input_devices = []
        
        for i, dev in enumerate(devices):
            if dev['max_input_channels'] > 0:
                input_devices.append((i, dev))
                print(f"    [{i}] {dev['name']} ({dev['max_input_channels']} 通道)")
        
        if not input_devices:
            print("  ! 未检测到音频输入设备")
            return False
        
        print(f"\n  默认输入设备: {sd.default.device[0]}")
        
        print("\n  测试录音功能 (3秒)...")
        import numpy as np
        
        try:
            fs = 16000
            duration = 3
            print("  请开始说话...")
            recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
            sd.wait()
            
            print(f"  录音完成，数据形状: {recording.shape}")
            print(f"  最大值: {np.max(np.abs(recording))}")
            
            if np.max(np.abs(recording)) > 10:
                print("  ✓ 录音测试成功，检测到声音信号")
                return True
            else:
                print("  ? 录音完成，但声音信号很弱，请检查麦克风")
                return True
        except Exception as e:
            print(f"  ✗ 录音测试失败: {e}")
            return False
            
    except Exception as e:
        print(f"  ✗ SoundDevice 测试失败: {e}")
        return False

def test_speech_recognition():
    print_header("语音识别功能测试")
    
    try:
        import speech_recognition as sr
        
        print(f"  SpeechRecognition 版本: {sr.__version__}")
        
        print("\n  可用麦克风:")
        try:
            mics = sr.Microphone.list_microphone_names()
            for i, mic in enumerate(mics[:5]):
                print(f"    [{i}] {mic}")
            if len(mics) > 5:
                print(f"    ... 还有 {len(mics) - 5} 个设备")
        except Exception as e:
            print(f"    获取麦克风列表失败: {e}")
        
        print("\n  测试 Google 语音识别...")
        print("  注意: 需要网络连接")
        
        recognizer = sr.Recognizer()
        
        test_file = os.path.join(os.path.dirname(__file__), 'test_audio.wav')
        if os.path.exists(test_file):
            print(f"  发现测试文件: {test_file}")
            try:
                with sr.AudioFile(test_file) as source:
                    audio = recognizer.record(source)
                
                print("  正在识别...")
                try:
                    text = recognizer.recognize_google(audio, language="zh-CN")
                    print(f"  ✓ 识别成功: {text}")
                    return True
                except sr.UnknownValueError:
                    print("  ? 无法识别语音内容")
                    return True
                except sr.RequestError as e:
                    print(f"  ! API 请求错误: {e}")
                    print("    请检查网络连接")
                    return False
            except Exception as e:
                print(f"  ✗ 处理测试文件失败: {e}")
        else:
            print("  ! 未找到测试文件，跳过文件识别测试")
            print("  提示: 录音功能将在应用中实时测试")
        
        return True
        
    except Exception as e:
        print(f"  ✗ 语音识别测试失败: {e}")
        return False

def test_backend_api():
    print_header("后端 API 测试")
    
    try:
        import requests
        
        print("  测试健康检查接口...")
        try:
            response = requests.get("http://localhost:8000/", timeout=3)
            if response.status_code == 200:
                print("  ✓ 后端服务运行正常")
                return True
            else:
                print(f"  ! 后端状态异常: {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            print("  ! 无法连接到后端服务")
            print("    请确保已运行: python start_backend.py")
            return False
        except Exception as e:
            print(f"  ! 后端测试失败: {e}")
            return False
    except ImportError:
        print("  ! requests 库未安装，跳过后端测试")
        return None

def main():
    print("\n")
    print("╔══════════════════════════════════════════════════════════════════════╗")
    print("║           实时会议多语言识别系统 - 音频功能诊断工具 v2.0              ║")
    print("╚══════════════════════════════════════════════════════════════════════╝")
    
    results = {}
    
    results['python'] = check_python_version()
    results['deps'] = check_dependencies()
    
    if results['deps'].get('sounddevice'):
        results['sounddevice'] = test_sounddevice()
    else:
        print_header("SoundDevice 测试")
        print("  ! SoundDevice 未安装，跳过测试")
        print("  建议安装: pip install sounddevice soundfile")
        results['sounddevice'] = False
    
    if results['deps'].get('speech_recognition'):
        results['speech'] = test_speech_recognition()
    else:
        print_header("语音识别测试")
        print("  ! SpeechRecognition 未安装，跳过测试")
        print("  请运行: pip install SpeechRecognition")
        results['speech'] = False
    
    results['backend'] = test_backend_api()
    
    print_header("总结")
    
    print("\n  推荐安装的依赖:")
    print("    pip install numpy sounddevice soundfile SpeechRecognition")
    
    print("\n  如果 SoundDevice 有问题，可尝试安装 PyAudio:")
    print("    pip install pyaudio")
    print("    (Windows 上如果安装失败，可下载预编译包)")
    
    print("\n  运行步骤:")
    print("    1. 首先启动后端: python start_backend.py")
    print("    2. 然后启动前端: python start_frontend_v2.py")
    
    print("\n  系统状态:")
    if results.get('sounddevice') or results['deps'].get('pyaudio'):
        print("    ✓ 至少有一个录音后端可用")
    else:
        print("    ✗ 没有可用的录音后端")
    
    if results.get('speech'):
        print("    ✓ 语音识别功能可用")
    else:
        print("    ✗ 语音识别功能不可用")
    
    if results.get('backend'):
        print("    ✓ 后端服务运行正常")
    elif results.get('backend') is None:
        print("    ? 后端状态未知")
    else:
        print("    ✗ 后端服务未启动")
    
    print("\n" + "=" * 70)
    print("  v2.0 新功能:")
    print("  - SoundDevice 作为首选录音后端（更可靠）")
    print("  - PyAudio 作为备选录音后端")
    print("  - 自动故障转移，一个后端失败时尝试另一个")
    print("  - 更详细的状态反馈和错误信息")
    print("  - 音频文件识别功能")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    main()
