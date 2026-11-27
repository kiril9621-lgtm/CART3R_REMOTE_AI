import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import requests
import threading
import time

DEFAULT_SERVER = "https://cartr3r-remote-ai.onrender.com"

class Client:
    def __init__(self, root):
        self.root = root
        self.root.title("CART3R REMOTE AI — Internet Chat")
        self.root.geometry("740x570")
        self.root.configure(bg="#090909")
        self.server = DEFAULT_SERVER
        self.room = ""
        self.token = ""
        self.role = ""
        self.count = 0
        self.running = False

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TLabel", background="#090909", foreground="#eeeeee")
        style.configure("TButton", padding=7)
        style.configure("TEntry", padding=6)

        tk.Label(root, text="CART3R REMOTE AI", fg="#ff4057", bg="#090909",
                 font=("Segoe UI", 21, "bold")).pack(pady=(15, 2))
        tk.Label(root, text="INTERNET RELAY · CONSENT-BASED CHAT DEMO",
                 fg="#aaaaaa", bg="#090909", font=("Segoe UI", 9)).pack(pady=(0, 12))

        top = tk.Frame(root, bg="#151015", padx=12, pady=12)
        top.pack(fill="x", padx=16)
        tk.Label(top, text="Public HTTPS relay URL", fg="white", bg="#151015").grid(row=0, column=0, sticky="w")
        self.url_entry = ttk.Entry(top, width=58)
        self.url_entry.insert(0, DEFAULT_SERVER)
        self.url_entry.grid(row=1, column=0, padx=(0, 8), pady=6, sticky="ew")
        tk.Button(top, text="Set URL", command=self.set_server, bg="#7d1726",
                  fg="white", relief="flat").grid(row=1, column=1)
        top.columnconfigure(0, weight=1)

        controls = tk.Frame(root, bg="#090909")
        controls.pack(fill="x", padx=16, pady=10)
        tk.Button(controls, text="Create room (HOST)", command=self.create_room,
                  bg="#a51f35", fg="white", relief="flat").pack(side="left", padx=(0, 8))
        tk.Button(controls, text="Join room", command=self.join_room,
                  bg="#292029", fg="white", relief="flat").pack(side="left", padx=8)
        tk.Button(controls, text="Disconnect", command=self.disconnect,
                  bg="#292029", fg="white", relief="flat").pack(side="left", padx=8)
        tk.Button(controls, text="Test server", command=self.test_server,
                  bg="#292029", fg="white", relief="flat").pack(side="left", padx=8)

        self.room_label = tk.Label(root, text="Not connected", fg="#ff7183",
                                   bg="#090909", font=("Segoe UI", 10, "bold"))
        self.room_label.pack(pady=4)

        self.chat = tk.Text(root, bg="#111111", fg="#eeeeee", insertbackground="white",
                            relief="flat", wrap="word", state="disabled", height=16)
        self.chat.pack(fill="both", expand=True, padx=16, pady=8)

        bottom = tk.Frame(root, bg="#090909")
        bottom.pack(fill="x", padx=16, pady=(0, 8))
        self.msg_entry = ttk.Entry(bottom)
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.msg_entry.bind("<Return>", lambda e: self.send_message())
        tk.Button(bottom, text="Send", command=self.send_message, bg="#a51f35",
                  fg="white", relief="flat").pack(side="right")

        tk.Label(root, text="Chat only: no screen capture, mouse/keyboard control, shell commands, or file transfer.",
                 fg="#999999", bg="#090909", font=("Segoe UI", 8)).pack(pady=(0, 10))

    def set_server(self):
        value = self.url_entry.get().strip().rstrip("/")
        if not value.startswith("https://"):
            messagebox.showerror("HTTPS required", "Use the public HTTPS address from your hosting provider.")
            return
        self.server = value
        messagebox.showinfo("Relay URL", "Relay URL saved for this session.")

    def test_server(self):
        try:
            r = requests.get(self.server + "/health", timeout=10)
            r.raise_for_status()
            messagebox.showinfo("Server online", "CART3R relay is online.")
        except Exception as e:
            messagebox.showerror("Server test failed", str(e))

    def create_room(self):
        try:
            r = requests.post(self.server + "/room", json={"role": "HOST"}, timeout=10)
            r.raise_for_status()
            self.room = r.json()["room"]
            self._join(self.room, "HOST")
            messagebox.showinfo("Room created", "Send this code to your friend:\n\n" + self.room)
        except Exception as e:
            messagebox.showerror("Connection error", str(e))

    def join_room(self):
        code = simpledialog.askstring("Join room", "Enter the room code from your friend:")
        if code:
            self._join(code.strip(), "GUEST")

    def _join(self, code, role):
        try:
            r = requests.post(self.server + "/join", json={"room": code, "role": role}, timeout=10)
            r.raise_for_status()
            self.room = code
            self.role = role
            self.token = r.json()["token"]
            self.count = 0
            self.running = True
            self.room_label.config(text=f"CONNECTED · {role} · ROOM {self.room}")
            self._append("SYSTEM", "Connected. Only chat is enabled in this prototype.")
            threading.Thread(target=self.poll, daemon=True).start()
        except Exception as e:
            messagebox.showerror("Join failed", str(e))

    def _append(self, who, text):
        self.chat.config(state="normal")
        self.chat.insert("end", f"[{who}] {text}\n")
        self.chat.see("end")
        self.chat.config(state="disabled")

    def send_message(self):
        text = self.msg_entry.get().strip()
        if not text or not self.token:
            return
        try:
            r = requests.post(self.server + "/message",
                              json={"room": self.room, "token": self.token, "text": text},
                              timeout=10)
            r.raise_for_status()
            self.msg_entry.delete(0, "end")
        except Exception as e:
            messagebox.showerror("Send failed", str(e))

    def poll(self):
        while self.running:
            try:
                r = requests.get(self.server + "/messages",
                                 params={"room": self.room, "token": self.token, "after": self.count},
                                 timeout=10)
                r.raise_for_status()
                data = r.json()
                messages = data.get("messages", [])
                for item in messages:
                    self.root.after(0, self._append, item.get("from", "?"),
                                    f"{item.get('time', '')} {item.get('text', '')}")
                self.count += len(messages)
            except Exception:
                pass
            time.sleep(1.5)

    def disconnect(self):
        self.running = False
        if self.token:
            try:
                requests.post(self.server + "/leave",
                              json={"room": self.room, "token": self.token}, timeout=5)
            except Exception:
                pass
        self.token = ""
        self.room = ""
        self.room_label.config(text="Not connected")
        self._append("SYSTEM", "Disconnected.")

if __name__ == "__main__":
    root = tk.Tk()
    app = Client(root)
    root.mainloop()
