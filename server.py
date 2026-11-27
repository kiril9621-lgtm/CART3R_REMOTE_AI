import os
import secrets
import time
from collections import deque
from threading import Lock
from flask import Flask, request, jsonify

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
rooms = {}
lock = Lock()
MAX_MESSAGES = 100
ROOM_TTL_SECONDS = 12 * 60 * 60

def cleanup_rooms():
    now = time.time()
    expired = [code for code, room in rooms.items()
               if now - room["created"] > ROOM_TTL_SECONDS]
    for code in expired:
        rooms.pop(code, None)

@app.get("/")
def index():
    return jsonify(service="CART3R REMOTE AI relay", status="online",
                   note="Consent-based chat prototype only.")

@app.get("/health")
def health():
    return jsonify(ok=True)

@app.post("/room")
def create_room():
    data = request.get_json(silent=True) or {}
    role = str(data.get("role", "HOST"))[:24]
    with lock:
        cleanup_rooms()
        code = secrets.token_urlsafe(9)
        rooms[code] = {
            "created": time.time(),
            "members": {},
            "messages": deque(maxlen=MAX_MESSAGES)
        }
    return jsonify(room=code, role=role)

@app.post("/join")
def join_room():
    data = request.get_json(silent=True) or {}
    code = str(data.get("room", ""))[:64]
    role = str(data.get("role", "GUEST"))[:24]
    with lock:
        cleanup_rooms()
        room = rooms.get(code)
        if room is None:
            return jsonify(error="Room not found or expired"), 404
        if len(room["members"]) >= 2:
            return jsonify(error="Room is full"), 409
        token = secrets.token_urlsafe(32)
        room["members"][token] = {"role": role, "last_seen": time.time()}
    return jsonify(token=token, role=role)

def authorized_member(code, token):
    room = rooms.get(code)
    if not room:
        return None, None
    member = room["members"].get(token)
    if member:
        member["last_seen"] = time.time()
    return room, member

@app.post("/message")
def send_message():
    data = request.get_json(silent=True) or {}
    code = str(data.get("room", ""))[:64]
    token = str(data.get("token", ""))[:128]
    message = str(data.get("text", ""))[:1000]
    if not message.strip():
        return jsonify(error="Message is empty"), 400
    with lock:
        room, member = authorized_member(code, token)
        if not member:
            return jsonify(error="Not authorized"), 403
        room["messages"].append({
            "from": member["role"],
            "text": message,
            "time": time.strftime("%H:%M:%S")
        })
    return jsonify(ok=True)

@app.get("/messages")
def get_messages():
    code = str(request.args.get("room", ""))[:64]
    token = str(request.args.get("token", ""))[:128]
    try:
        after = max(0, int(request.args.get("after", "0")))
    except ValueError:
        after = 0
    with lock:
        room, member = authorized_member(code, token)
        if not member:
            return jsonify(error="Not authorized"), 403
        messages = list(room["messages"])
        return jsonify(messages=messages[after:], total=len(messages))

@app.post("/leave")
def leave_room():
    data = request.get_json(silent=True) or {}
    code = str(data.get("room", ""))[:64]
    token = str(data.get("token", ""))[:128]
    with lock:
        room, member = authorized_member(code, token)
        if room and member:
            room["members"].pop(token, None)
    return jsonify(ok=True)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    app.run(host="0.0.0.0", port=port, debug=False)
