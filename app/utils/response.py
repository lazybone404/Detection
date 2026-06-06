from flask import jsonify


def response(code=200, msg="success", data=None):
    return jsonify({
        "code": code,
        "msg": msg,
        "data": data
    }), code


def success(data=None, msg="success"):
    return response(200, msg, data)


def error(msg="error", code=400, data=None):
    return response(code, msg, data)