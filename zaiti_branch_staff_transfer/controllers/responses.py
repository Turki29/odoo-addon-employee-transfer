from odoo.http import request


def success(data=None, message=None, status=200):
    response = {
        "success": True,
    }

    if message:
        response["message"] = message

    if data is not None:
        response["data"] = data

    return request.make_json_response(
        response,
        status=status,
    )


def error(message, status=400, errors=None):
    response = {
        "success": False,
        "message": message,
    }

    if errors:
        response["errors"] = errors

    return request.make_json_response(
        response,
        status=status,
    )