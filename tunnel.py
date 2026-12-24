import os
import json
import threading
import time
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE_DIR, "reports.jsonl")
CMD = os.path.join(BASE_DIR, "commands.jsonl")
HTML = os.path.join(BASE_DIR, "index.html")
ADMIN_HTML = os.path.join(BASE_DIR, "admin.html")

def _read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def _append_jsonl(path, obj):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")

@app.route("/admin")
def admin():
    return send_from_directory(BASE_DIR, "admin.html")

@app.route("/collect", methods=["POST"])
def collect():
    data = request.get_json(force=True, silent=True) or {}
    _append_jsonl(LOG, {"ip": request.remote_addr, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "body": data})
    return jsonify({"ok": True})

@app.route("/reports")
def reports():
    return jsonify(_read_jsonl(LOG))

@app.route("/cmd", methods=["POST"])
def cmd():
    data = request.get_json(force=True, silent=True) or {}
    data["ts"] = int(time.time())
    _append_jsonl(CMD, data)
    return jsonify({"ok": True})

@app.route("/getcmd")
def getcmd():
    cmds = _read_jsonl(CMD)
    open(CMD, "w").close()
    return jsonify(cmds)

def start_servers():
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=8090, debug=False, use_reloader=False),
                     daemon=True).start()
    # туннель через localtunnel (npm должен быть на образе Render)
    def tunnel():
        try:
            import subprocess
            p = subprocess.Popen(["npx", "-y", "localtunnel", "--port", "8090"],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in p.stdout:
                if "your url is:" in line:
                    url = line.split("your url is:")[1].strip()
                    with open(os.path.join(BASE_DIR, "tunnel_url.txt"), "w") as f:
                        f.write(url)
                    break
        except Exception as e:
            with open(os.path.join(BASE_DIR, "tunnel_url.txt"), "w") as f:
                f.write("ERR: " + str(e))
    threading.Thread(target=tunnel, daemon=True).start()

def get_tunnel_url():
    p = os.path.join(BASE_DIR, "tunnel_url.txt")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return f.read().strip()
