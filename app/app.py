# app.py

import os
from flask import Flask, send_from_directory
from flask_cors import CORS

from .models.model_loader import auto_load_models
# 路由注册
from .routes.infer_routes import infer_bp
from .routes.metrics_routes import metrics_bp
from .routes.model_routes import model_bp
from .routes.dataset_routes import dataset_bp
from .routes.stream_routes import stream_bp
from .routes.train_routes import train_bp

auto_load_models()

# 异常处理
from .utils.error_handler import register_error_handlers

# 日志
from .utils.logger import logger


def create_app():
    app = Flask(__name__, static_folder="../frontend-vue/dist",
        static_url_path="/")
    CORS(app)

    # 注册异常处理
    register_error_handlers(app)

    # 注册蓝图 (API 端点)
    app.register_blueprint(infer_bp, url_prefix="/api/infer")
    app.register_blueprint(train_bp, url_prefix="/api/train")
    app.register_blueprint(model_bp, url_prefix="/api/model")
    app.register_blueprint(dataset_bp, url_prefix="/api/dataset")
    app.register_blueprint(metrics_bp, url_prefix="/api/metrics")
    app.register_blueprint(stream_bp, url_prefix="/api/stream")

    # SPA 入口
    @app.route("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    # SPA fallback：404 时对非 API/非静态资源路径返回 index.html
    # Flask 的 static_url_path="/" 会拦截所有路径，找不到文件时抛 404。
    # 这里兜底为 SPA 路由（Vue Router hash 模式）。
    @app.errorhandler(404)
    def spa_404(e):
        from flask import request
        path = request.path or ""
        # API 路径返回正常的 404 JSON
        if path.startswith("/api"):
            return {"code": 404, "msg": "Not Found", "data": None}, 404
        # 如果有文件扩展名（.js / .css / .png 等），说明是真的缺少的静态资源
        if "." in os.path.basename(path.strip("/")):
            return {"code": 404, "msg": "Not Found", "data": None}, 404
        # 其余视为前端路由 → 返回 index.html
        return send_from_directory(app.static_folder, "index.html")

    @app.route("/favicon.ico")
    def favicon():
        return "", 204

    @app.route('/.well-known/<path:path>')
    def well_known(path):
        return '', 204

    logger.info("Flask App 初始化完成 (Vue SPA 模式)")

    return app
