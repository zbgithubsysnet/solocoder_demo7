import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'frontend'))

def test_audio_recorder_import():
    print("测试音频录制模块导入...")
    try:
        from audio_recorder import AudioRecorder
        print("✓ 音频录制模块导入成功")
        return True
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return False

def test_speech_recognition_import():
    print("\n测试语音识别模块导入...")
    try:
        import speech_recognition as sr
        print(f"✓ SpeechRecognition 版本: {sr.__version__}")
        return True
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return False

def test_pyaudio_import():
    print("\n测试 PyAudio 模块导入...")
    try:
        import pyaudio
        p = pyaudio.PyAudio()
        print(f"✓ PyAudio 版本: {pyaudio.__version__}")
        print(f"✓ 可用音频设备数: {p.get_device_count()}")
        
        input_devices = []
        for i in range(p.get_device_count()):
            device_info = p.get_device_info_by_index(i)
            if device_info['maxInputChannels'] > 0:
                input_devices.append((i, device_info['name']))
        
        if input_devices:
            print(f"✓ 找到 {len(input_devices)} 个录音设备:")
            for idx, name in input_devices:
                print(f"    [{idx}] {name}")
        else:
            print("✗ 未找到录音设备")
        
        p.terminate()
        return True
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return False

def test_temp_dir():
    print("\n测试临时音频目录...")
    try:
        temp_dir = "temp_audio"
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)
            print(f"✓ 创建临时目录: {temp_dir}")
        else:
            print(f"✓ 临时目录已存在: {temp_dir}")
        return True
    except Exception as e:
        print(f"✗ 创建目录失败: {e}")
        return False

def main():
    print("=" * 50)
    print("实时会议多语言识别辅助工具 - 音频功能测试")
    print("=" * 50)
    
    results = []
    results.append(("音频录制模块", test_audio_recorder_import()))
    results.append(("语音识别模块", test_speech_recognition_import()))
    results.append(("PyAudio 模块", test_pyaudio_import()))
    results.append(("临时目录", test_temp_dir()))
    
    print("\n" + "=" * 50)
    print("测试结果汇总:")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name}: {status}")
    
    print(f"\n总计: {passed}/{total} 项通过")
    
    if passed == total:
        print("\n✓ 所有音频功能测试通过!")
        print("\n提示:")
        print("- 录音功能需要麦克风设备")
        print("- 语音识别需要网络连接 (Google API)")
        print("- 首次使用可能需要几秒钟加载模型")
    else:
        print("\n! 部分功能未通过测试，请检查依赖安装")

if __name__ == "__main__":
    main()
