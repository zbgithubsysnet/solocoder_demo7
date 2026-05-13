# 实时会议多语言识别辅助工具 v2.0

基于 Python + FastAPI + langid/langdetect + PyQt5 + SpeechRecognition 开发的实时会议多语言识别辅助系统，支持100+语种的实时识别，支持录音和语音转文字功能。

## v2.0 新特性

### 🔊 音频系统重写

1. **双后端录音支持**：
   - **SoundDevice**（推荐）：更可靠，兼容性更好
   - **PyAudio**（备选）：传统方案
   - **自动故障转移**：一个后端失败时自动尝试另一个

2. **更详细的状态反馈**：
   - 实时显示可用后端和录音设备
   - 录音过程详细日志
   - 错误信息显示具体原因和解决方案

3. **音频文件识别**：
   - 支持 WAV/FLAC/AIFF 格式音频文件
   - 可直接导入录音文件进行识别
   - 适合处理预录制的会议音频

### 🎛️ 界面优化

- 重新设计控制面板，更直观易用
- 更大的录音按钮，更明显的状态指示
- 实时录音时长显示（分:秒格式）
- 详细的录音信息日志区域
- 语言选择下拉框，支持14种语言

## 功能特性

1. **实时语言识别**：支持100+语种的实时识别，包括中文、英文、日文、韩文、法文、德文、西班牙文等
2. **词级语言标记**：在会议字幕中为每个词标记所属语种，通过不同背景色区分
3. **语种统计**：实时统计会议中各语种出现的词数和占比
4. **会议纪要生成**：自动生成按语言分段的会议纪要，并标注跨语言段落
5. **录音功能**：支持实时录音，录制会议音频（双后端支持）
6. **语音转文字**：支持多语言语音转文字（Google Speech Recognition，14种语言）
7. **实时处理**：录音完成后自动进行语音识别和语言检测
8. **音频文件导入**：支持导入 WAV/FLAC/AIFF 格式音频文件进行识别

## 技术栈

- **后端**：Python 3.x + FastAPI + WebSocket
- **语言检测**：langid + langdetect (双重检测，提高准确率)
- **语音识别**：SpeechRecognition + Google Speech API
- **音频处理**：SoundDevice（推荐）/ PyAudio（备选） + SoundFile + Wave
- **前端**：PyQt5（v2.0 全新界面）
- **实时通信**：WebSocket

## 安装步骤

1. 克隆或下载项目到本地

2. 安装系统依赖（Windows）：
   - PyAudio 在 Windows 上可能需要单独安装，建议使用 pip 安装

3. 安装 Python 依赖：
```bash
pip install -r requirements.txt
```

## 运行方式

### 方式一：一键启动（推荐）

```bash
python start_all.py
```

这将同时启动后端服务和前端界面。

### 方式二：分别启动

1. 启动后端服务：
```bash
python start_backend.py
```

后端服务将在 `http://localhost:8000` 启动

2. 启动前端界面（新终端）：
```bash
python start_frontend.py
```

## 项目结构

```
solocoder_demo7/
├── backend/
│   ├── __init__.py
│   ├── language_detector.py    # 语言检测核心类
│   └── main.py                 # FastAPI 后端服务
├── frontend/
│   ├── __init__.py
│   ├── audio_recorder.py       # 旧版音频模块（保留）
│   ├── audio_recorder_v2.py    # v2.0 新版音频模块（双后端支持）
│   ├── main_window.py          # 旧版界面
│   └── main_window_v2.py       # v2.0 新版界面（推荐）
├── temp_audio/                 # 临时音频文件存储目录（自动创建）
├── requirements.txt            # 依赖包列表
├── start_all.py                # 旧版一键启动脚本
├── start_backend.py            # 后端启动脚本
├── start_frontend.py           # 旧版前端启动脚本
├── start_frontend_v2.py        # v2.0 新版前端启动脚本
├── test_backend.py             # 后端测试脚本
├── diagnose_audio.py           # 音频系统诊断工具（v2.0 新增）
├── AUDIO_SETUP_GUIDE.md        # 音频功能详细安装指南
└── README.md                   # 项目文档
```

## API 接口

- `GET /` - 健康检查
- `POST /detect-language` - 检测文本语言
- `POST /detect-word-level` - 词级语言检测
- `POST /calculate-statistics` - 计算语言统计
- `POST /generate-meeting-summary` - 生成会议纪要
- `POST /transcribe-audio` - 音频转文字（Google Speech API）
- `POST /transcribe-audio-full` - 音频转文字（Whisper，可选）
- `WebSocket /ws/realtime` - 实时语言识别 WebSocket

## 使用说明

### 录音功能使用

1. **选择识别语言**：在录音控制面板的下拉菜单中选择要识别的语言（支持14+种语言）
2. **开始录音**：点击"开始录音"按钮，按钮变为红色，开始录制音频
3. **录音计时**：界面会实时显示录音时长
4. **停止录音**：点击"停止录音"按钮，系统会自动进行语音转文字
5. **自动处理**：识别后的文本会自动进行语言检测，并显示在会议字幕中

### 手动输入文本

1. **输入文本**：在底部输入框输入会议文本
2. **分析文本**：点击"分析文本"按钮进行语言检测
3. **查看识别结果**：识别后的文本会在上方显示，不同语言用不同背景色标记
4. **查看统计**：右侧面板实时显示各种语言的词数和占比
5. **生成会议纪要**：点击"生成会议纪要"按钮，系统会自动按语言分段生成纪要
6. **颜色图例**：右下角显示各语言对应的颜色代码

## 支持的主要语言

### 语音识别语言（14种）
- 中文 (zh-CN)
- 英文 (en-US)
- 日文 (ja-JP)
- 韩文 (ko-KR)
- 法文 (fr-FR)
- 德文 (de-DE)
- 西班牙文 (es-ES)
- 葡萄牙文 (pt-BR)
- 意大利文 (it-IT)
- 俄文 (ru-RU)
- 阿拉伯文 (ar-SA)
- 印地文 (hi-IN)
- 越南文 (vi-VN)
- 泰文 (th-TH)

### 语言检测语言（100+种）
- 上述所有语言以及其他100+种语言

## 注意事项

1. **麦克风权限**：首次使用录音功能时，请确保已授予应用麦克风访问权限
2. **网络连接**：语音识别需要联网（使用 Google Speech API）
3. **启动顺序**：确保在启动前端之前，后端服务已经正常启动
4. **音频质量**：为获得更好的识别效果，请确保环境安静，语音清晰
5. **临时文件**：录音文件会保存在 temp_audio 目录中，可定期清理
6. **Whisper 支持**：如需更高精度的语音识别，可安装 openai-whisper 库使用 Whisper 模型
7. **混合语言**：对于混合语言文本，系统会自动进行词级识别

## 故障排除

### 录音功能不可用
- 检查是否安装了 PyAudio：`pip install pyaudio`
- 检查麦克风设备是否正常连接
- 检查是否有其他程序占用麦克风

### 语音识别失败
- 检查网络连接是否正常
- 确认选择了正确的识别语言
- 尝试在安静环境下重新录音

### 依赖安装问题
- 如 PyAudio 安装失败，可尝试下载预编译的 whl 文件安装
- 对于 Conda 环境：`conda install pyaudio`
