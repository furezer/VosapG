import os
from flask import Flask
from threading import Thread

app = Flask(__name__)

@app.route('/')
def index():
    return "I am alive!"

def run():
    # Забираем порт, который выдал Render, или 8000 по умолчанию
    port = int(os.environ.get("PORT", 8000))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.daemon = True # Поток завершится сам при остановке основного скрипта
    t.start()
