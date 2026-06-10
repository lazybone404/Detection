from flask import jsonify, request
from .exceptions import BaseAPIException, ServerError
from .logger import logger


def serialize_exception(e):
    """将 BaseAPIException 序列化为统一错误响应格式"""
    return {
        "status": "error",
        "message": e.message,
        "code": e.code,
        "error_code": e.error_code,
    }


def register_error_handlers(app):

    @app.errorhandler(BaseAPIException)
    def handle_api_exception(e):
        ctx = f"[{request.method}] {request.path}"
        if e.internal:
            logger.exception(f"{ctx} → {e.message} | error_code={e.error_code}")
        else:
            logger.error(f"{ctx} → {e.message} | error_code={e.error_code}")
        return jsonify(serialize_exception(e)), e.code

    @app.errorhandler(Exception)
    def handle_unknown_exception(e):
        logger.exception(e)
        wrapped = ServerError()
        return jsonify(serialize_exception(wrapped)), wrapped.code