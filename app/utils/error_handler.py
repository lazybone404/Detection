from flask import jsonify
from .exceptions import BaseAPIException
from .logger import logger


def register_error_handlers(app):

    @app.errorhandler(BaseAPIException)
    def handle_api_exception(e):
        logger.error(f"{e.message} | code={e.error_code}")
        return jsonify({
            "status": "error",
            "message": e.message,
            "code": e.code,
            "error_code": e.error_code
        }), e.code

    @app.errorhandler(Exception)
    def handle_unknown_exception(e):
        logger.exception(e)
        return jsonify({
            "status": "error",
            "message": "服务器内部错误",
            "code": 500,
            "error_code": 1003
        }), 500