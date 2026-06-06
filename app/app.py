# app.py

from flask import Flask, send_from_directory
from flask_cors import CORS

from .core.page_renderer import render_with_layout
from .models.model_loader import auto_load_models
from .routes.dataset_routes import dataset_bp
# 路由注册
from .routes.infer_routes import infer_bp
from .routes.metrics_routes import metrics_bp
from .routes.model_routes import model_bp
from .routes.stream_routes import stream_bp
from .routes.train_routes import train_bp

auto_load_models()

# 异常处理
from .utils.error_handler import register_error_handlers

# 日志
from .utils.logger import logger


def create_app():
    app = Flask(__name__, static_folder="../frontend",
        static_url_path="/")
    CORS(app)

    #注册异常处理
    register_error_handlers(app)

    #注册蓝图
    app.register_blueprint(infer_bp, url_prefix="/api/infer")
    app.register_blueprint(train_bp, url_prefix="/api/train")
    app.register_blueprint(model_bp, url_prefix="/api/model")
    app.register_blueprint(dataset_bp, url_prefix="/api/dataset")
    app.register_blueprint(metrics_bp, url_prefix="/api/metrics")
    app.register_blueprint(stream_bp, url_prefix="/api/stream")



    @app.route("/<path:path>")
    def static_proxy(path):
        return send_from_directory(app.static_folder, path)

    @app.route("/")
    def index():
        return render_with_layout(app, "frontend/pages/train.html")

    @app.route("/train")
    def train():
        return render_with_layout(app, "frontend/pages/train.html")

    @app.route("/infer")
    def infer():
        return render_with_layout(app, "frontend/pages/infer.html")

    @app.route("/dataset")
    def dataset():
        return render_with_layout(app, "frontend/pages/dataset.html")

    @app.route("/model_manage")
    def model_manage():
        return render_with_layout(app, "frontend/pages/model_manage.html")

    @app.route("/metrics")
    def metrics():
        return render_with_layout(app, "frontend/pages/metrics.html")

    @app.route("/model_use")
    def model_use():
        return render_with_layout(app, "frontend/pages/model_use.html")


    @app.route("/favicon.ico")
    def favicon():
        return "", 204

    @app.route('/.well-known/<path:path>')
    def well_known(path):
        return '', 204

    logger.info("Flask App 初始化完成")

    return app


#启动入口
if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5050, debug=True)