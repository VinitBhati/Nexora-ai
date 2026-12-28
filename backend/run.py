"""Local development entrypoint for Nexora AI Flask API.

Settings come from backend/.env (loaded in app/config.py).
"""
import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    # Debug shows code and errors to anyone who can open the app, so it is off unless you ask for it.
    # For auto-restart while coding, put FLASK_DEBUG=1 in backend/.env.
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    # 127.0.0.1 = only this computer can reach the backend.
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=5000, debug=debug)
