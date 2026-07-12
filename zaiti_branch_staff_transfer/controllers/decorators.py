import functools
import hashlib
from odoo import http
from .responses import error, success
from odoo import fields
from odoo.http import request

ALLOWED_ORIGIN = "http://localhost:5173"

def cors(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):

        # Browser preflight request
        if request.httprequest.method == "OPTIONS":
            return request.make_response(
                "",
                status=204,
                headers=[
                    ("Access-Control-Allow-Origin", ALLOWED_ORIGIN),
                    ("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS"),
                    ("Access-Control-Allow-Headers", "Authorization, Content-Type"),
                    ("Access-Control-Allow-Credentials", "true"),
                ],
            )

        response = func(*args, **kwargs)

        response.headers["Access-Control-Allow-Origin"] = ALLOWED_ORIGIN
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
        response.headers["Access-Control-Allow-Credentials"] = "true"

        return response

    return wrapper

def require_api_token(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        
        if request.httprequest.method == "OPTIONS":
            return success()
        
        authentication_header = request.httprequest.headers.get("Authorization")

        if (
            not authentication_header
            or not authentication_header.startswith("Bearer ")
        ):
            return error(
                "Invalid API token.",
                status=401,
            )

        token = authentication_header.removeprefix("Bearer ").strip()

        token_hash = hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

        api_token = request.env["zaiti.api.token"].sudo().search([
            ("token_hash", "=", token_hash),
            ("active", "=", True),
        ], limit=1)

        if not api_token:
            return error(
                "Invalid API token.",
                status=401,
            )

        if (
            api_token.expires_at
            and api_token.expires_at <= fields.Datetime.now()
        ):
            return error(
                "API token has expired.",
                status=401,
            )

        api_token.last_used_at = fields.Datetime.now()

        return func(*args, **kwargs)

    return wrapper



def api_route(route=None, **kwargs):
    """
    Drop-in replacement for @http.route with automatic CORS support.

    Behaves exactly like @http.route, except:
      - Automatically adds OPTIONS to methods.
      - Automatically wraps the endpoint with @cors.
    """

    methods = kwargs.get("methods")

    if methods:
        methods = list(methods)

        if "OPTIONS" not in methods:
            methods.append("OPTIONS")

        kwargs["methods"] = methods

    def decorator(func):
        wrapped = cors(func)
        return http.route(route, **kwargs)(wrapped)

    return decorator