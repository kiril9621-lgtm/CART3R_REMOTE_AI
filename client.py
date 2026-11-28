
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import requests
import threading
import time

DEFAULT_SERVER = "https://cart3r-remote-ai.onrender.com"


class Client:
    def __init__(self, root):
        self.root = root
        self.root.title("CART3R REMOTE AI")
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
        style.configure("TLabel", background="#090909", foreground="white")
        style.configure("TButton", padding=7)
        style.configure("TEntry", padding=6)

        tk.Label(
            root, text="CART3R REMOTE AI",
            fg="#ff4057", bg="#090909",
            font=("Segoe UI", 21, "bold")
        ).pack(pady=15)

        tk.Label(
            root, text="CONSENT-BASED INTERNET CHAT",
            fg="#aaaaaa", bg="#090909"
        ).pack()

        top = tk.Frame(root, bg="#151015", padx=12, pady=12)
        top.pack(fill="x", padx=16, pady=12)

        tk.Label(
            top, text="Server URL",
            fg="white", bg="#151015"
        ).pack(anchor="w")

        self.url_entry = ttk.Entry(top)
        self.url_entry.insert(0, DEFAULT_SERVER)
        self.url_entry.pack(fill="x", pady=6)

        tk.Button(
            top, text="Set URL",
            command=self.set_server
        ).pack(anchor="e")

        controls = tk.Frame(root, bg="#090909")
        controls.pack(pady=10)

        tk.Button(
            controls, text="Create room (HOST)",
            command=self.create_room,
            bg="#a51f35", fg="white"
        ).pack(side="left", padx=5)

        tk.Button(
            controls, text="Join room",
            command=self.join_room
        ).pack(side="left", padx=5)

        tk.Button(
            controls, text="Test server",
            command=self.test_server
        ).pack(side="left", padx=5)

        tk.Button(
            controls, text="Disconnect",
            command=self.disconnect
        ).pack(side="left", padx=5)

        self.room_label = tk.Label(
            root, text="Not connected",
            fg="#ff7183", bg="#090909"
        )
        self.room_label.pack(pady=5)

        self.chat = tk.Text(
            root, bg="#111111", fg="white",
            state="disabled", wrap="word"
        )
        self.chat.pack(fill="both", expand=True, padx=16, pady=8)

        bottom = tk.Frame(root, bg="#090909")
        bottom.pack(fill="x", padx=16, pady=10)

        self.msg_entry = ttk.Entry(bottom)
        self.msg_entry.pack(side="left", fill="x", expand=True)
        self.msg_entry.bind(
            "<Return>", lambda event: self.send_message()
        )

        tk.Button(
            bottom, text="Send",
            command=self.send_message
        ).pack(side="right", padx=5)

    def set_server(self):
        value = self.url_entry.get().strip().rstrip("/")
        if not value.startswith("https://"):
            messagebox.showerror("Error", "HTTPS required")
            return

        self.server = value
        messagebox.showinfo("CART3R", "Server URL saved")

    def test_server(self):
        try:
            response = requests.get(
                self.server + "/health",
                timeout=20
            )
            response.raise_for_status()
            messagebox.showinfo(
                "Server online",
                str(response.json())
            )
        except requests.RequestException as error:
            messagebox.showerror("Server error", str(error))

    def create_room(self):
        try:
            response = requests.post(
                self.server + "/room",
                json={"role": "HOST"},
                timeout=20
            )
            response.raise_for_status()

            code = response.json()["room"]
            self._join(code, "HOST")

            messagebox.showinfo(
                "Room created",
                "Send this room code to your friend:\n\n" + code
            )

        except (requests.RequestException, KeyError, ValueError) as error:
            messagebox.showerror("Create room error", str(error))

    def join_room(self):
        code = simpledialog.askstring(
            "Join room",
            "Enter your friend's room code:"
        )

        if code:
            self._join(code.strip(), "GUEST")

    def _join(self, code, role):
        try:
            response = requests.post(
                self.server + "/join",
                json={"room": code, "role": role},
                timeout=20
            )
            response.raise_for_status()

            self.room = code
            self.role = role
            self.token = response.json()["token"]
            self.count = 0
            self.running = True

            self.room_label.config(
                text=f"CONNECTED · {role} · ROOM {code}"
            )

            self._append("SYSTEM", "Connected successfully.")

            threading.Thread(
                target=self.poll,
                daemon=True
            ).start()

        except (requests.RequestException, KeyError, ValueError) as error:
            messagebox.showerror("Join error", str(error))

    def _append(self, who, text):
        self.chat.config(state="normal")
        self.chat.insert("end", f"[{who}] {text}\n")
        self.chat.see("end")
        self.chat.config(state="disabled")

    def send_message(self):
        message = self.msg_entry.get().strip()

        if not message or not self.token:
            return

        try:
            response = requests.post(
                self.server + "/message",
                json={
                    "room": self.room,
                    "token": self.token,
                    "text": message
                },
                timeout=15
            )
            response.raise_for_status()
            self.msg_entry.delete(0, "end")

        except requests.RequestException as error:
            messagebox.showerror("Send error", str(error))

    def poll(self):
        while self.running:
            try:
                response = requests.get(
                    self.server + "/messages",
                    params={
                        "room": self.room,
                        "token": self.token,
                        "after": self.count
                    },
                    timeout=15
                )
                response.raise_for_status()

                data = response.json()

                for item in data.get("messages", []):
                    self.root.after(
                        0,
                        self._append,
                        item.get("from", "?"),
                        item.get("text", "")
                    )

                self.count += len(data.get("messages", []))

            except requests.RequestException as error:
                self.root.after(
                    0, self._append,
                    "ERROR", str(error)
                )
                break

            time.sleep(2)

    def disconnect(self):
        self.running = False

        if self.token:
            try:
                requests.post(
                    self.server + "/leave",
                    json={
                        "room": self.room,
                        "token": self.token
                    },
                    timeout=5
                )
            except requests.RequestException:
                pass

        self.token = ""
        self.room = ""
        self.room_label.config(text="Not connected")
        self._append("SYSTEM", "Disconnected.")


if __name__ == "__main__":
    root = tk.Tk()
    app = Client(root)
    root.mainloop()
