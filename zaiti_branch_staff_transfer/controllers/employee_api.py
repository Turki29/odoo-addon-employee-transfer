import hashlib
import json
from .responses import error, success
from .decorators import require_api_token, cors, api_route

from odoo import http, fields
from odoo.http import request, Response


class EmployeeApi(http.Controller):
    
    @api_route(
        "/api/employees",
        type="http",
        auth="public",
        methods=["GET"],
        csrf=False,
    )
    @require_api_token
    def get_employees(self):
        try:
            search_name = request.httprequest.args.get("name", "")

            employees = request.env["hr.employee"].sudo().search([
                ("name", "ilike", search_name),
            ])

            return request.make_json_response(
                {
                    "success": True,
                    "data": [
                        {
                            "id": employee.id,

                            "name": employee.name,

                            "department_id":
                                employee.department_id.id
                                if employee.department_id
                                else None,

                            "department_name":
                                employee.department_id.name
                                if employee.department_id
                                else None,

                            "job_id":
                                employee.job_id.id
                                if employee.job_id
                                else None,

                            "job_title":
                                employee.job_id.name
                                if employee.job_id
                                else None,

                            "status":
                                employee.status if hasattr(employee, "status") else None,
                        }
                        for employee in employees
                    ],
                },
                status=200,
            )

        except Exception as e:
            return error(
                str(e),
                status=500,
            )