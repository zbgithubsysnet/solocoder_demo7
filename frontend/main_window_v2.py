import sys
import os
import json
import asyncio
import websockets
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTextEdit, QPushButton, QLabel, 
                             QTableWidget, QTableWidgetItem, QSplitter, QGroupBox,
                             QComboBox, QMessageBox, QTabWidget, QProgressBar,
                             QListWidget, QListWidgetItem)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QTextCursor, QTextCharFormat

SPEECH_LANGUAGES = {
    "中文 (普通话)": "zh-CN",
    "English (US)": "en-US",
    "日本語": "ja-JP",
    "한국어": "ko-KR",
    "Français": "fr-FR",
    "Deutsch": "de-DE",
    "Español": "es-ES",
    "Português": "pt-BR",
    "Italiano": "it-IT",
    "Русский": "ru-RU",
    "العربية": "ar-SA",
    "हिन्दी": "hi-IN",
    "Tiếng Việt": "vi-VN",
    "ไทย": "th-TH"
}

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
    transcription_done = pyqtSignal(bool, str)
    
    def __init__(self, audio_file, language_code):
        super().__init__()
        self.audio_file = audio_file
        self.language_code = language_code
    
    def run(self):
        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            
            with sr.AudioFile(self.audio_file) as source:
                recognizer.adjust_for_ambient_noise(source)
                audio_data = recognizer.record(source)
            
            try:
                text = recognizer.recognize_google(audio_data, language=self.language_code)
                self.transcription_done.emit(True, text)
            except sr.UnknownValueError:
                self.transcription_done.emit(False, "无法识别语音内容，请确保录音清晰")
            except sr.RequestError as e:
                self.transcription_done.emit(False, f"语音识别服务错误（需要网络连接）: {str(e)}")
        except ImportError:
            self.transcription_done.emit(False, "SpeechRecognition 库未安装")
        except Exception as e:
            self.transcription_done.emit(False, f"语音转文字失败: {str(e)}")

class AudioControlPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.recorder = None
        self.recognizer = None
        self.is_recording = False
        self.recording_seconds = 0
        self.timer = None
        
        self.init_ui()
        self.init_audio_system()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        status_group = QGroupBox("音频系统状态")
        status_layout = QVBoxLayout(status_group)
        
        self.status_label = QLabel("正在初始化音频系统...")
        self.status_label.setStyleSheet("color: orange; font-weight: bold;")
        status_layout.addWidget(self.status_label)
        
        self.backend_label = QLabel("可用后端: 检测中...")
        status_layout.addWidget(self.backend_label)
        
        self.devices_label = QLabel("录音设备: 检测中...")
        status_layout.addWidget(self.devices_label)
        
        layout.addWidget(status_group)
        
        control_group = QGroupBox("录音控制")
        control_layout = QVBoxLayout(control_group)
        
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("录音时长:"))
        self.time_display = QLabel("00:00")
        self.time_display.setFont(QFont("Arial", 16, QFont.Bold))
        time_layout.addWidget(self.time_display)
        control_layout.addLayout(time_layout)
        
        btn_layout = QHBoxLayout()
        
        self.record_btn = QPushButton("开始录音")
        self.record_btn.setMinimumHeight(50)
        self.record_btn.setStyleSheet("background-color: #4CAF50; color: white; font-size: 14px; font-weight: bold;")
        self.record_btn.clicked.connect(self.toggle_recording)
        btn_layout.addWidget(self.record_btn)
        
        self.test_btn = QPushButton("测试麦克风")
        self.test_btn.setMinimumHeight(50)
        self.test_btn.setStyleSheet("background-color: #2196F3; color: white; font-size: 14px; font-weight: bold;")
        self.test_btn.clicked.connect(self.test_microphone)
        btn_layout.addWidget(self.test_btn)
        
        control_layout.addLayout(btn_layout)
        
        lang_layout = QHBoxLayout()
        lang_layout.addWidget(QLabel("识别语言:"))
        self.language_combo = QComboBox()
        for lang_name in SPEECH_LANGUAGES.keys():
            self.language_combo.addItem(lang_name)
        self.language_combo.setCurrentIndex(0)
        lang_layout.addWidget(self.language_combo)
        control_layout.addLayout(lang_layout)
        
        layout.addWidget(control_group)
        
        info_group = QGroupBox("录音信息")
        info_layout = QVBoxLayout(info_group)
        
        self.audio_info = QTextEdit()
        self.audio_info.setMaximumHeight(100)
        self.audio_info.setReadOnly(True)
        info_layout.addWidget(self.audio_info)
        
        layout.addWidget(info_group)
        
        self.file_btn = QPushButton("选择音频文件识别")
        self.file_btn.setStyleSheet("background-color: #FF9800; color: white; padding: 8px;")
        self.file_btn.clicked.connect(self.select_audio_file)
        layout.addWidget(self.file_btn)
    
    def init_audio_system(self):
        try:
            from frontend.audio_recorder_v2 import UniversalAudioRecorder, SpeechRecognizer
            
            self.recorder = UniversalAudioRecorder()
            self.recognizer = SpeechRecognizer()
            
            backends = self.recorder.get_available_backends()
            devices = self.recorder.get_devices()
            
            self.backend_label.setText(f"可用后端: {', '.join(backends) if backends else '无'}")
            self.devices_label.setText(f"录音设备: {len(devices)} 个可用")
            
            if self.recorder.is_available() and self.recognizer.is_available():
                self.status_label.setText("✓ 音频系统就绪")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
                self.audio_info.append("音频系统初始化成功！")
                for dev in devices:
                    self.audio_info.append(f"- {dev['name']}")
            else:
                self.status_label.setText("✗ 音频系统不可用")
                self.status_label.setStyleSheet("color: red; font-weight: bold;")
                self.record_btn.setEnabled(False)
                self.test_btn.setEnabled(False)
                self.file_btn.setEnabled(False)
                
                errors = []
                if not self.recorder.is_available():
                    errors.append(self.recorder.get_error_message())
                if not self.recognizer.is_available():
                    errors.append(self.recognizer.get_error_message())
                
                self.audio_info.append("\n".join(errors))
                
        except Exception as e:
            self.status_label.setText(f"✗ 初始化失败: {str(e)}")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            self.record_btn.setEnabled(False)
            self.test_btn.setEnabled(False)
            self.file_btn.setEnabled(False)
            print(f"音频系统初始化错误: {e}")
    
    def toggle_recording(self):
        if not self.is_recording:
            self.start_recording()
        else:
            self.stop_recording()
    
    def start_recording(self):
        if not self.recorder or not self.recorder.is_available():
            QMessageBox.warning(self, "警告", "录音功能不可用，请检查依赖安装")
            return
        
        success = self.recorder.start_recording()
        if success:
            self.is_recording = True
            self.recording_seconds = 0
            self.record_btn.setText("停止录音")
            self.record_btn.setStyleSheet("background-color: #f44336; color: white; font-size: 14px; font-weight: bold;")
            self.audio_info.append("\n开始录音...")
            
            self.timer = QTimer()
            self.timer.timeout.connect(self.update_time)
            self.timer.start(1000)
        else:
            error = self.recorder.get_error_message()
            QMessageBox.critical(self, "录音失败", f"无法开始录音:\n{error}")
            self.audio_info.append(f"录音失败: {error}")
    
    def update_time(self):
        self.recording_seconds += 1
        minutes = self.recording_seconds // 60
        seconds = self.recording_seconds % 60
        self.time_display.setText(f"{minutes:02d}:{seconds:02d}")
    
    def stop_recording(self):
        if self.timer:
            self.timer.stop()
        
        self.is_recording = False
        self.record_btn.setText("开始录音")
        self.record_btn.setStyleSheet("background-color: #4CAF50; color: white; font-size: 14px; font-weight: bold;")
        
        self.audio_info.append(f"停止录音，时长: {self.recording_seconds} 秒")
        
        audio_file = self.recorder.stop_recording()
        if audio_file:
            self.audio_info.append(f"录音已保存: {os.path.basename(audio_file)}")
            self.start_transcription(audio_file)
        else:
            error = self.recorder.get_error_message()
            self.audio_info.append(f"保存录音失败: {error}")
            QMessageBox.warning(self, "录音失败", f"未能保存录音:\n{error}")
    
    def start_transcription(self, audio_file):
        self.audio_info.append("正在进行语音识别...")
        
        lang_name = self.language_combo.currentText()
        lang_code = SPEECH_LANGUAGES.get(lang_name, "zh-CN")
        
        self.trans_thread = TranscriptionThread(audio_file, lang_code)
        self.trans_thread.transcription_done.connect(self.on_transcription_done)
        self.trans_thread.start()
    
    def on_transcription_done(self, success, text):
        if success:
            self.audio_info.append(f"识别成功: {text[:50]}...")
            if hasattr(self.parent(), 'parent') and callable(self.parent().parent):
                main_window = self.parent().parent()
                if hasattr(main_window, 'on_audio_transcribed'):
                    main_window.on_audio_transcribed(text)
        else:
            self.audio_info.append(f"识别失败: {text}")
            QMessageBox.warning(self, "识别失败", text)
    
    def test_microphone(self):
        QMessageBox.information(self, "测试提示", 
            "麦克风测试功能\n\n"
            "1. 请确保麦克风已连接\n"
            "2. 点击确定后开始录音 3 秒\n"
            "3. 请对着麦克风说话\n"
            "4. 系统将自动测试识别功能")
        
        self.audio_info.append("\n=== 麦克风测试 ===")
        self.audio_info.append("请点击开始录音按钮，录音 3 秒后停止")
    
    def select_audio_file(self):
        from PyQt5.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择音频文件", "", "音频文件 (*.wav *.flac *.aiff);;所有文件 (*.*)"
        )
        
        if file_path:
            self.audio_info.append(f"\n选择文件: {os.path.basename(file_path)}")
            self.start_transcription(file_path)

class MainWindowV2(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("实时会议多语言识别辅助系统 v2.0")
        self.setGeometry(100, 100, 1400, 900)
        
        self.ws_thread = None
        self.meeting_segments = []
        
        self.init_ui()
        self.connect_websocket()
    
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
        self.subtitle_display.setStyleSheet("background-color: #fafafa;")
        layout.addWidget(self.subtitle_display)
        
        self.audio_panel = AudioControlPanel(self)
        layout.addWidget(self.audio_panel)
        
        input_group = QGroupBox("手动输入文本")
        input_layout = QVBoxLayout(input_group)
        
        self.text_input = QTextEdit()
        self.text_input.setMaximumHeight(60)
        self.text_input.setPlaceholderText("在此输入会议文本进行实时语言识别...")
        input_layout.addWidget(self.text_input)
        
        btn_layout = QHBoxLayout()
        
        self.analyze_btn = QPushButton("分析文本")
        self.analyze_btn.clicked.connect(self.analyze_text)
        self.analyze_btn.setStyleSheet("background-color: #2196F3; color: white; padding: 8px;")
        btn_layout.addWidget(self.analyze_btn)
        
        self.clear_btn = QPushButton("清除")
        self.clear_btn.clicked.connect(self.clear_display)
        self.clear_btn.setStyleSheet("background-color: #f44336; color: white; padding: 8px;")
        btn_layout.addWidget(self.clear_btn)
        
        input_layout.addLayout(btn_layout)
        layout.addWidget(input_group)
        
        self.connection_status = QLabel("状态: 连接中...")
        self.connection_status.setStyleSheet("color: orange; font-weight: bold;")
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
    
    def on_audio_transcribed(self, text):
        if text and self.ws_thread:
            self.ws_thread.send_message(text)
    
    def connect_websocket(self):
        self.ws_thread = WebSocketThread()
        self.ws_thread.connected.connect(self.on_connected)
        self.ws_thread.disconnected.connect(self.on_disconnected)
        self.ws_thread.data_received.connect(self.on_data_received)
        self.ws_thread.start()
    
    def on_connected(self):
        self.connection_status.setText("状态: 已连接")
        self.connection_status.setStyleSheet("color: green; font-weight: bold;")
    
    def on_disconnected(self):
        self.connection_status.setText("状态: 已断开")
        self.connection_status.setStyleSheet("color: red; font-weight: bold;")
    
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
    
    def closeEvent(self, event):
        if hasattr(self.audio_panel, 'is_recording') and self.audio_panel.is_recording:
            self.audio_panel.stop_recording()
        
        if self.ws_thread:
            self.ws_thread.stop()
        
        event.accept()

def main():
    app = QApplication(sys.argv)
    window = MainWindowV2()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
