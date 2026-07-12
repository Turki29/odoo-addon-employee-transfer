from .responses import error
from .decorators import require_api_token, api_route

from odoo import http
from odoo.http import request


class BranchApi(http.Controller):

    @api_route(
        "/api/branches",
        auth="public",
        methods=["GET"],
    )
    @require_api_token
    def get_branches(self):
        try:
            search_name = request.httprequest.args.get("name", "")

            branches = request.env["hr.department"].sudo().search([
                ("name", "ilike", search_name),
            ])

            return request.make_json_response(
                {
                    "success": True,
                    "data": [
                        {
                            "id": branch.id,
                            "name": branch.name,
                        }
                        for branch in branches
                    ],
                },
                status=200,
            )

        except Exception as e:
            return error(
                str(e),
                status=500,
            )