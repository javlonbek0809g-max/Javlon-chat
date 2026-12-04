import webview
import threading
import time
from app import app

def run_server():
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)

threading.Thread(target=run_server, daemon=True).start()
time.sleep(2)

webview.create_window(
    "JAVLON CHAT",
    "http://127.0.0.1:5000",
    width=1100,
    height=750
)

webview.start()