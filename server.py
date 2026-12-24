import os
from app import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host=os.getenv("PLAYBED_HOST", "127.0.0.1"), port=port, debug=False)
