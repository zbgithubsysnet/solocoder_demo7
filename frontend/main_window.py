import sys
import json
import asyncio
import websockets
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTextEdit, QPushButton, QLabel, 
                             QTableWidget, QTableWidgetItem, QSplitter, QFrame,
                             QProgressBar, QGroupBox, QComboBox, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QTextCursor, QTextCharFormat

LANGUAGE_COLORS = {
    'zh': QColor(255, 200, 200),
    'en': QColor(200, 255, 200),
    'ja': QColor(200, 200, 255),
    'ko': QColor(255, 255, 200),
    'fr': QColor(255, 200, 255),
    'de': QColor(200, 255, 255),
    'es': QColor(255, 220, 200),
    'pt': QColor(220, 255, 200),
    'it': QColor(200, 220, 255),
    'ru': QColor(255, 200, 220),
    'ar': QColor(220, 200, 255),
    'hi': QColor(200, 255, 220),
    'vi': QColor(255, 240, 200),
    'th': QColor(240, 255, 200),
    'unknown': QColor(240, 240, 240)
}

SPEECH_LANGUAGES = {
    '中文': 'zh-CN',
    'English': 'en-US',
    '日本語': 'ja-JP',
    '한국어': 'ko-KR',
    'Français': 'fr-FR',
    'Deutsch': 'de-DE',
    'Español': 'es-ES',
    'Português': 'pt-BR',
    'Italiano': 'it-IT',
    'Русский': 'ru-RU',
    'العربية': 'ar-SA',
    'हिन्दी': 'hi-IN',
    'Tiếng Việt': 'vi-VN',
    'ไทย': 'th-TH'
}

class WebSocketThread(QThread):
    data_received = pyqtSignal(dict)
    connected = pyqtSignal()
    disconnected = pyqtSignal()
    
    def __init__(self, url="ws://localhost:8000/ws/realtime"):
        super().__init__()
        self.url = url
        self.running = False
        self.message_queue = []
    
    async def connect(self):
        try:
            async with websockets.connect(self.url) as websocket:
                self.websocket = websocket
                self.connected.emit()
                self.running = True
                
                while self.running:
                    if self.message_queue:
                        message = self.message_queue.pop(0)
                        await websocket.send(json.dumps(message))
                    
                    try:
                        response = await asyncio.wait_for(websocket.recv(), timeout=0.1)
                        self.data_received.emit(json.loads(response))
                    except asyncio.TimeoutError:
                        continue
        except Exception as e:
            print(f"WebSocket 连接错误: {e}")
        finally:
            self.disconnected.emit()
    
    def send_message(self, text):
        self.message_queue.append({"text": text})
    
    def run(self):
        asyncio.run(self.connect())
    
    def stop(self):
        self.running = False
        self.wait()

class TranscriptionThread(QThread):
    transcription_done = pyqtSignal(str, str)
    
    def __init__(self, audio_file, language_code, use_whisper=False):
        super().__init__()
        self.audio_file = audio_file
        self.language_code = language_code
        self.use_whisper = use_whisper
    
    def run(self):
        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            
            with sr.AudioFile(self.audio_file) as source:
                audio_data = recognizer.record(source)
            
            try:
                text = recognizer.recognize_google(audio_data, language=self.language_code)
                self.transcription_done.emit("success", text)
            except sr.UnknownValueError:
                self.transcription_done.emit("error", "无法识别语音内容，请确保录音清晰")
            except sr.RequestError as e:
                self.transcription_done.emit("error", f"语音识别服务错误（需要网络连接）: {e}")
        except ImportError:
            self.transcription_done.emit("error", "SpeechRecognition 库未安装，请运行: pip install SpeechRecognition")
        except Exception as e:
            self.transcription_done.emit("error", f"语音转文字失败: {str(e)}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("实时会议多语言识别辅助工具")
        self.setGeometry(100, 100, 1400, 900)
        
        self.ws_thread = None
        self.meeting_segments = []
        self.audio_recorder = None
        self.is_recording = False
        self.recording_timer = None
        self.recording_seconds = 0
        
        self.init_ui()
        self.connect_websocket()
        self.init_audio_recorder()
    
    def init_audio_recorder(self):
        try:
            from frontend.audio_recorder import AudioRecorder
            self.audio_recorder = AudioRecorder()
            
            if not self.audio_recorder.is_available():
                error_msg = self.audio_recorder.get_error_message()
                self.record_btn.setEnabled(False)
                self.record_btn.setText("录音功能不可用")
                self.audio_status_label.setText(f"录音状态: {error_msg}")
                self.audio_status_label.setStyleSheet("color: red;")
            else:
                devices = self.audio_recorder.get_audio_devices()
                if not devices:
                    self.audio_status_label.setText("录音状态: 未检测到麦克风设备")
                    self.audio_status_label.setStyleSheet("color: orange;")
                else:
                    self.audio_status_label.setText(f"录音状态: 就绪 (检测到 {len(devices)} 个录音设备)")
                    self.audio_status_label.setStyleSheet("color: green;")
                    
        except Exception as e:
            error_msg = str(e)
            print(f"初始化音频录制器失败: {error_msg}")
            self.record_btn.setEnabled(False)
            self.record_btn.setText("录音功能不可用")
            self.audio_status_label.setText(f"录音状态: 初始化失败 - {error_msg}")
            self.audio_status_label.setStyleSheet("color: red;")
    
    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        
        left_panel = self.create_left_panel()
        right_panel = self.create_right_panel()
        
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([800, 600])
        
        main_layout.addWidget(splitter)
    
    def create_left_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        title_label = QLabel("实时会议字幕")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(title_label)
        
        self.subtitle_display = QTextEdit()
        self.subtitle_display.setReadOnly(True)
        self.subtitle_display.setFont(QFont("Microsoft YaHei", 12))
        self.subtitle_display.setStyleSheet("background-color: #f5f5f5;")
        layout.addWidget(self.subtitle_display)
        
        audio_group = QGroupBox("录音控制")
        audio_layout = QVBoxLayout(audio_group)
        
        audio_control_layout = QHBoxLayout()
        
        self.record_btn = QPushButton("开始录音")
        self.record_btn.clicked.connect(self.toggle_recording)
        self.record_btn.setStyleSheet("background-color: #2196F3; color: white; padding: 10px; font-size: 12px;")
        self.record_btn.setMinimumHeight(50)
        audio_control_layout.addWidget(self.record_btn)
        
        self.recording_time_label = QLabel("录音时长: 00:00")
        self.recording_time_label.setFont(QFont("Arial", 12, QFont.Bold))
        audio_control_layout.addWidget(self.recording_time_label)
        
        language_layout = QHBoxLayout()
        language_layout.addWidget(QLabel("识别语言:"))
        
        self.language_combo = QComboBox()
        for lang_name in SPEECH_LANGUAGES.keys():
            self.language_combo.addItem(lang_name)
        self.language_combo.setCurrentText("中文")
        language_layout.addWidget(self.language_combo)
        
        audio_control_layout.addLayout(language_layout)
        audio_layout.addLayout(audio_control_layout)
        
        self.audio_status_label = QLabel("录音状态: 就绪")
        audio_layout.addWidget(self.audio_status_label)
        
        layout.addWidget(audio_group)
        
        input_group = QGroupBox("手动输入文本")
        input_layout = QVBoxLayout(input_group)
        
        self.text_input = QTextEdit()
        self.text_input.setMaximumHeight(80)
        self.text_input.setPlaceholderText("在此输入会议文本进行实时语言识别...")
        input_layout.addWidget(self.text_input)
        
        button_layout = QHBoxLayout()
        
        self.analyze_btn = QPushButton("分析文本")
        self.analyze_btn.clicked.connect(self.analyze_text)
        self.analyze_btn.setStyleSheet("background-color: #4CAF50; color: white; padding: 8px;")
        button_layout.addWidget(self.analyze_btn)
        
        self.clear_btn = QPushButton("清除")
        self.clear_btn.clicked.connect(self.clear_display)
        self.clear_btn.setStyleSheet("background-color: #f44336; color: white; padding: 8px;")
        button_layout.addWidget(self.clear_btn)
        
        input_layout.addLayout(button_layout)
        layout.addWidget(input_group)
        
        audio_file_layout = QHBoxLayout()
        self.transcribe_file_btn = QPushButton("识别音频文件")
        self.transcribe_file_btn.clicked.connect(self.transcribe_audio_file)
        self.transcribe_file_btn.setStyleSheet("background-color: #FF9800; color: white; padding: 8px;")
        audio_file_layout.addWidget(self.transcribe_file_btn)
        
        self.audio_file_label = QLabel("支持 WAV 格式")
        self.audio_file_label.setStyleSheet("color: gray; font-size: 10px;")
        audio_file_layout.addWidget(self.audio_file_label)
        
        input_layout.addLayout(audio_file_layout)
        
        self.connection_status = QLabel("状态: 连接中...")
        self.connection_status.setStyleSheet("color: orange;")
        layout.addWidget(self.connection_status)
        
        return panel
    
    def create_right_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        stats_group = QGroupBox("语言统计")
        stats_layout = QVBoxLayout(stats_group)
        
        self.stats_table = QTableWidget()
        self.stats_table.setColumnCount(3)
        self.stats_table.setHorizontalHeaderLabels(["语言", "词数", "占比"])
        self.stats_table.horizontalHeader().setStretchLastSection(True)
        stats_layout.addWidget(self.stats_table)
        
        self.total_words_label = QLabel("总词数: 0")
        stats_layout.addWidget(self.total_words_label)
        
        layout.addWidget(stats_group)
        
        summary_group = QGroupBox("会议纪要")
        summary_layout = QVBoxLayout(summary_group)
        
        self.summary_display = QTextEdit()
        self.summary_display.setReadOnly(True)
        self.summary_display.setFont(QFont("Microsoft YaHei", 10))
        summary_layout.addWidget(self.summary_display)
        
        self.generate_summary_btn = QPushButton("生成会议纪要")
        self.generate_summary_btn.clicked.connect(self.generate_summary)
        self.generate_summary_btn.setStyleSheet("background-color: #9C27B0; color: white; padding: 8px;")
        summary_layout.addWidget(self.generate_summary_btn)
        
        layout.addWidget(summary_group)
        
        legend_group = QGroupBox("颜色图例")
        legend_layout = QVBoxLayout(legend_group)
        
        legend_text = QLabel()
        legend_html = self.create_legend_html()
        legend_text.setText(legend_html)
        legend_layout.addWidget(legend_text)
        
        layout.addWidget(legend_group)
        
        return panel
    
    def create_legend_html(self):
        html = "<table style='font-size: 9px;'>"
        langs = list(LANGUAGE_COLORS.items())[:8]
        for i in range(0, len(langs), 2):
            html += "<tr>"
            for j in range(2):
                if i + j < len(langs):
                    lang_code, color = langs[i + j]
                    hex_color = color.name()
                    html += f"<td><div style='background-color:{hex_color};width:20px;height:15px;display:inline-block;'></div> {lang_code}</td>"
            html += "</tr>"
        html += "</table>"
        return html
    
    def toggle_recording(self):
        if not self.audio_recorder:
            QMessageBox.warning(self, "警告", "音频录制器未初始化")
            return
        
        if not self.is_recording:
            self.start_recording()
        else:
            self.stop_recording()
    
    def start_recording(self):
        if not self.audio_recorder:
            QMessageBox.warning(self, "警告", "音频录制器未初始化")
            return
        
        success = self.audio_recorder.start_recording()
        if success:
            self.is_recording = True
            self.record_btn.setText("停止录音")
            self.record_btn.setStyleSheet("background-color: #f44336; color: white; padding: 10px; font-size: 12px;")
            self.audio_status_label.setText("录音状态: 正在录音...")
            self.audio_status_label.setStyleSheet("color: blue;")
            self.recording_seconds = 0
            self.recording_timer = QTimer()
            self.recording_timer.timeout.connect(self.update_recording_time)
            self.recording_timer.start(1000)
        else:
            error_msg = self.audio_recorder.get_error_message()
            QMessageBox.critical(self, "录音失败", f"无法开始录音: {error_msg}")
            self.audio_status_label.setText(f"录音状态: 开始失败 - {error_msg}")
            self.audio_status_label.setStyleSheet("color: red;")
    
    def stop_recording(self):
        if self.recording_timer:
            self.recording_timer.stop()
        
        self.is_recording = False
        self.record_btn.setText("开始录音")
        self.record_btn.setStyleSheet("background-color: #2196F3; color: white; padding: 10px; font-size: 12px;")
        self.audio_status_label.setText("录音状态: 正在识别...")
        self.audio_status_label.setStyleSheet("color: orange;")
        
        audio_file = self.audio_recorder.stop_recording()
        
        if audio_file:
            self.process_audio(audio_file)
        else:
            error_msg = self.audio_recorder.get_error_message()
            if error_msg:
                self.audio_status_label.setText(f"录音状态: {error_msg}")
            else:
                self.audio_status_label.setText("录音状态: 录制失败，无音频数据")
            self.audio_status_label.setStyleSheet("color: red;")
    
    def update_recording_time(self):
        self.recording_seconds += 1
        minutes = self.recording_seconds // 60
        seconds = self.recording_seconds % 60
        self.recording_time_label.setText(f"录音时长: {minutes:02d}:{seconds:02d}")
    
    def process_audio(self, audio_file):
        lang_name = self.language_combo.currentText()
        lang_code = SPEECH_LANGUAGES.get(lang_name, "zh-CN")
        
        self.transcription_thread = TranscriptionThread(audio_file, lang_code)
        self.transcription_thread.transcription_done.connect(self.on_transcription_done)
        self.transcription_thread.start()
    
    def on_transcription_done(self, status, text):
        if status == "success":
            if text.strip():
                self.audio_status_label.setText(f"录音状态: 识别完成 - {len(text)} 字符")
                self.audio_status_label.setStyleSheet("color: green;")
                
                if self.ws_thread:
                    self.ws_thread.send_message(text)
                else:
                    self.audio_status_label.setText("录音状态: 识别成功，但未连接到后端服务")
                    self.audio_status_label.setStyleSheet("color: orange;")
                    
                    cursor = self.subtitle_display.textCursor()
                    cursor.movePosition(QTextCursor.End)
                    cursor.insertText(f"[离线识别] {text}\n")
                    self.subtitle_display.setTextCursor(cursor)
            else:
                self.audio_status_label.setText("录音状态: 识别完成，但无有效内容")
                self.audio_status_label.setStyleSheet("color: orange;")
        else:
            self.audio_status_label.setText(f"录音状态: {text}")
            self.audio_status_label.setStyleSheet("color: red;")
            QMessageBox.warning(self, "语音识别失败", text)
    
    def connect_websocket(self):
        self.ws_thread = WebSocketThread()
        self.ws_thread.connected.connect(self.on_connected)
        self.ws_thread.disconnected.connect(self.on_disconnected)
        self.ws_thread.data_received.connect(self.on_data_received)
        self.ws_thread.start()
    
    def on_connected(self):
        self.connection_status.setText("状态: 已连接")
        self.connection_status.setStyleSheet("color: green;")
    
    def on_disconnected(self):
        self.connection_status.setText("状态: 已断开")
        self.connection_status.setStyleSheet("color: red;")
    
    def on_data_received(self, data):
        words = data.get("words", [])
        statistics = data.get("statistics", {})
        
        self.display_colored_text(words)
        self.update_statistics(statistics)
        
        if data.get("original_text"):
            self.meeting_segments.append({
                "text": data["original_text"],
                "timestamp": len(self.meeting_segments)
            })
    
    def display_colored_text(self, words):
        cursor = self.subtitle_display.textCursor()
        cursor.movePosition(QTextCursor.End)
        
        for word_info in words:
            word = word_info["word"]
            lang_code = word_info["language_code"]
            
            format = QTextCharFormat()
            color = LANGUAGE_COLORS.get(lang_code, LANGUAGE_COLORS['unknown'])
            format.setBackground(color)
            format.setToolTip(f"{word_info['language_name']} ({lang_code})")
            
            cursor.insertText(word + " ", format)
        
        cursor.insertText("\n")
        self.subtitle_display.setTextCursor(cursor)
        self.subtitle_display.ensureCursorVisible()
    
    def update_statistics(self, statistics):
        self.stats_table.setRowCount(0)
        
        languages = statistics.get("languages", {})
        total_words = statistics.get("total_words", 0)
        
        for lang_code, stats in languages.items():
            row = self.stats_table.rowCount()
            self.stats_table.insertRow(row)
            
            self.stats_table.setItem(row, 0, QTableWidgetItem(stats["name"]))
            self.stats_table.setItem(row, 1, QTableWidgetItem(str(stats["count"])))
            self.stats_table.setItem(row, 2, QTableWidgetItem(f"{stats['percentage']}%"))
        
        self.total_words_label.setText(f"总词数: {total_words}")
    
    def analyze_text(self):
        text = self.text_input.toPlainText().strip()
        if text and self.ws_thread:
            self.ws_thread.send_message(text)
            self.text_input.clear()
    
    def clear_display(self):
        self.subtitle_display.clear()
        self.meeting_segments = []
        self.stats_table.setRowCount(0)
        self.total_words_label.setText("总词数: 0")
    
    def generate_summary(self):
        if not self.meeting_segments:
            self.summary_display.setText("没有会议数据可生成纪要")
            return
        
        import requests
        try:
            response = requests.post(
                "http://localhost:8000/generate-meeting-summary",
                json={"segments": self.meeting_segments}
            )
            if response.status_code == 200:
                summary_data = response.json()
                self.display_summary(summary_data)
        except Exception as e:
            self.summary_display.setText(f"生成纪要失败: {e}")
    
    def display_summary(self, summary_data):
        paragraphs = summary_data.get("paragraphs", [])
        statistics = summary_data.get("statistics", {})
        
        html = "<h3>会议纪要</h3>"
        html += "<p><b>语言统计:</b></p><ul>"
        
        for lang_code, stats in statistics.get("languages", {}).items():
            html += f"<li>{stats['name']}: {stats['count']} 词 ({stats['percentage']}%)</li>"
        html += "</ul>"
        
        html += "<p><b>按语言分段的内容:</b></p>"
        
        for para in paragraphs:
            color = LANGUAGE_COLORS.get(para['language_code'], LANGUAGE_COLORS['unknown'])
            hex_color = color.name()
            html += f"<div style='background-color:{hex_color}; padding: 8px; margin: 5px 0; border-radius: 4px;'>"
            html += f"<small>[{para['language_name']}]</small><br>"
            html += para['text']
            html += "</div>"
        
        self.summary_display.setHtml(html)
    
    def transcribe_audio_file(self):
        if not self.audio_recorder or not self.audio_recorder.is_available():
            QMessageBox.warning(self, "警告", "语音识别功能不可用，请安装必要的依赖库")
            return
        
        from PyQt5.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "选择音频文件", 
            "", 
            "音频文件 (*.wav *.flac *.aiff);;所有文件 (*.*)"
        )
        
        if file_path:
            self.audio_status_label.setText("录音状态: 正在识别文件...")
            self.audio_status_label.setStyleSheet("color: orange;")
            
            lang_name = self.language_combo.currentText()
            lang_code = SPEECH_LANGUAGES.get(lang_name, "zh-CN")
            
            self.transcription_thread = TranscriptionThread(file_path, lang_code)
            self.transcription_thread.transcription_done.connect(self.on_transcription_done)
            self.transcription_thread.start()
    
    def closeEvent(self, event):
        if self.is_recording and self.audio_recorder:
            self.audio_recorder.stop_recording()
        
        if self.recording_timer:
            self.recording_timer.stop()
        
        if self.ws_thread:
            self.ws_thread.stop()
        
        event.accept()

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
