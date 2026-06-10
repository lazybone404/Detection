from flask import jsonify


def response(code=200, msg="success", data=None):
    return jsonify({
        "code": code,
        "msg": msg,
        "data": data
    }), code


def success(data=None, msg="success"):
    return response(200, msg, data)