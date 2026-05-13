import sys
import os
import subprocess
import time
import threading

def run_backend():
    backend_path = os.path.join(os.path.dirname(__file__), 'start_backend.py')
    subprocess.Popen([sys.executable, backend_path], creationflags=subprocess.CREATE_NEW_CONSOLE)

def run_frontend():
    time.sleep(3)
    frontend_path = os.path.join(os.path.dirname(__file__), 'start_frontend.py')
    subprocess.Popen([sys.executable, frontend_path], creationflags=subprocess.CREATE_NEW_CONSOLE)

if __name__ == "__main__":
    print("正在启动实时会议多语言识别辅助工具...")
    print("启动后端服务...")
    
    backend_thread = threading.Thread(target=run_backend)
    backend_thread.start()
    
    print("等待后端服务启动 (3秒)...")
    frontend_thread = threading.Thread(target=run_frontend)
    frontend_thread.start()
    
    print("启动完成!")
    print("后端服务地址: http://localhost:8000")
    print("前端界面已打开")
    print("按 Ctrl+C 退出")
    
    try:
        backend_thread.join()
        frontend_thread.join()
    except KeyboardInterrupt:
        print("\n正在关闭...")
