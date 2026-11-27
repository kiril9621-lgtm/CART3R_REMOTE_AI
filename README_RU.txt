CART3R REMOTE AI — Internet Chat Prototype

IMPORTANT:
This version is a consent-based chat relay only. It does NOT control another
computer, capture its screen, emulate mouse/keyboard, run commands, install
persistence, or transfer files.

Deploy the relay:
1. Create a GitHub repository and upload all files from this folder.
2. In Render, choose New -> Web Service and connect that repository.
3. Render can detect render.yaml. If configuring manually:
   Build command: pip install -r requirements.txt
   Start command: gunicorn server:app --workers 1 --threads 4 --timeout 60
4. Deploy. Copy the public HTTPS URL, e.g. https://your-service.onrender.com.
5. On BOTH computers, run client.py and paste the same HTTPS URL into
   "Public HTTPS relay URL", then click "Set URL".
6. One person clicks "Create room (HOST)" and sends the room code to the other.
7. The other person clicks "Join room" and enters the code.

Run the client on Windows:
  python -m pip install -r requirements.txt
  python client.py

Local server test only:
  python server.py
The local URL is http://127.0.0.1:8765 and works only on that computer.
Do not use the local URL for an overseas friend.

Prototype limitations:
- Room and messages are stored in server memory and disappear when the service
  restarts or sleeps. Deploy one server instance only.
- This is a learning prototype, not an audited production service.
- Do not share room codes publicly or send sensitive information through it.
- Use only HTTPS for an internet deployment.
- Hosting accounts and deployments should be set up with a parent/guardian's
  help where required by the provider's age rules.
