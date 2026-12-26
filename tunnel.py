import os, json, threading, time, subprocess
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE_DIR, "reports.jsonl")
URL_FILE = os.path.join(BASE_DIR, "tunnel_url.txt")
COMMANDS = []

def _read(path):
    if not os.path.exists(path): return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

@app.route("/")
def index(): return send_from_directory(BASE_DIR, "index.html")

@app.route("/admin")
def admin(): return send_from_directory(BASE_DIR, "admin.html")

@app.route("/collect", methods=["POST"])
def collect():
    data = request.get_json(force=True, silent=True) or {}
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ip": request.remote_addr, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "body": data}, ensure_ascii=False) + "\n")
    return jsonify({"ok": True})

@app.route("/reports")
def reports(): return jsonify(_read(LOG))

@app.route("/cmd", methods=["POST"])
def cmd():
    data = request.get_json(force=True, silent=True) or {}
    data["ts"] = int(time.time())
    COMMANDS.append(data)
    print("[CMD IN]", data, flush=True)
    return jsonify({"ok": True})

@app.route("/getcmd")
def getcmd():
    global COMMANDS
    out = COMMANDS
    COMMANDS = []
    if out: print("[CMD OUT]", len(out), flush=True)
    return jsonify(out)

def send_command(type_, value=None):
    obj = {"type": type_, "ts": int(time.time())}
    if value is not None: obj["value"] = value
    COMMANDS.append(obj)
    print("[SEND_CMD]", obj, flush=True)

def get_reports(): return _read(LOG)

def _run_tunnel():
    try:
        p = subprocess.Popen(["npx", "-y", "localtunnel", "--port", "8090"],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout:
            if "your url is:" in line:
                open(URL_FILE, "w").write(line.split("your url is:")[1].strip())
                break
    except Exception as e:
        open(URL_FILE, "w").write("ERR: " + str(e))

def start_servers():
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=8090, debug=False, use_reloader=False), daemon=True).start()
    threading.Thread(target=_run_tunnel, daemon=True).start()

def get_tunnel_url():
    if not os.path.exists(URL_FILE): return None
    return open(URL_FILE).read().strip()
