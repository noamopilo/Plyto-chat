import os

from website import create_app, socketio

app = create_app()

if __name__ == "__main__":
    socketio.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False,
        # Flask-SocketIO refuses to start Werkzeug without a terminal unless this is set.
        allow_unsafe_werkzeug=True,
    )
