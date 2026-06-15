import os
from app.app import create_app

app = create_app()

if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    # use_reloader=False 避免 ML 重依赖二次加载时卡死
    app.run(host="0.0.0.0", port=5050, debug=debug, use_reloader=debug)