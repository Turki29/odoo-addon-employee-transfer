import base64
import hashlib
import json
from .responses import error, success
from .decorators import require_api_token, cors, api_route
import traceback
import re
from odoo import http, fields
from odoo.http import request, Response

class EmployeeTransferApi(http.Controller):

    @api_route(
        "/api/employee-transfers",
        type="http",
        auth="public",
        methods=["POST"],
        csrf=False,
    )
    @require_api_token
    def create_employee_transfer(self):
        try:
            data = request.get_json_data()

            required_fields = [
                "employee_id",
                
                "to_department_id",
                "reason",
                "start_date",
            ]

            if data.get("transfer_type", "temporary") == "temporary":
                required_fields.append("end_date")

            missing = [
                field
                for field in required_fields
                if not data.get(field)
            ]

            if missing:
                return Response(
                    json.dumps({
                        "success": False,
                        "message": "Missing required fields.",
                        "errors": [
                            {
                                "field": field,
                                "message": "This field is required.",
                            }
                            for field in missing
                        ],
                    }),
                    status=400,
                    content_type="application/json",
                )

            employee = request.env["hr.employee"].sudo().browse(
                data["employee_id"]
            )

            if not employee.exists():
                return Response(
                    json.dumps({
                        "success": False,
                        "message": "Employee not found.",
                    }),
                    status=404,
                    content_type="application/json",
                )

            transfer = request.env["zaiti.employee.transfer"].sudo().create({
                "employee_id": employee.id,
                "current_department_id": employee.department_id.id,
                "target_department_id": data["to_department_id"],
                "reason": data["reason"],
                "transfer_type": data.get("transfer_type", "temporary"),
                "start_date": data["start_date"],
                "end_date": data.get("end_date"),
                "state": "submitted",
            })

            return Response(
                json.dumps({
                    "success": True,
                    "message": "Employee transfer created successfully.",
                    "data": {
                        "id": transfer.id,
                    },
                }),
                status=201,
                content_type="application/json",
            )

        except Exception as e:
            return Response(
                json.dumps({
                    "success": False,
                    "message": str(e),
                }),
                status=500,
                content_type="application/json",
            )
    
    @api_route(
        "/api/employee-transfers",
        auth="public",
        methods=["GET"],
    )
    @require_api_token
    def get_employee_transfers(self):
        try:

            employee_name = request.httprequest.args.get(
                "employee_name",
                "",
            )

            domain = []

            if employee_name:
                domain.append((
                    "employee_id.name",
                    "ilike",
                    employee_name,
                ))

            transfers = request.env[
                "zaiti.employee.transfer"
            ].sudo().search(domain)

            return request.make_json_response(
                {
                    "success": True,
                    "data": [
                        {
                            "id": transfer.id,

                            "employee_id": transfer.employee_id.id,
                            "employee_name": transfer.employee_id.name,

                            "from_department_id":
                                transfer.current_department_id.id,

                            "from_department_name":
                                transfer.current_department_id.name,

                            "to_department_id":
                                transfer.target_department_id.id,

                            "to_department_name":
                                transfer.target_department_id.name,

                            "transfer_type":
                                transfer.transfer_type,

                            "reason":
                                transfer.reason,

                            "start_date":
                                str(transfer.start_date),

                            "end_date":
                                str(transfer.end_date)
                                if transfer.end_date
                                else None,

                            "state":
                                transfer.state,
                        }
                        for transfer in transfers
                    ],
                },
                status=200,
            )

        except Exception as e:
            return error(
                str(e),
                status=500,
            )
            
    @api_route(
        "/api/employee-transfers/<int:transfer_id>",
        auth="public",
        methods=["PUT"],
        csrf=False
    )
    @require_api_token
    def update_employee_transfer(self, transfer_id):
        try:
            data = request.get_json_data()

            transfer = request.env[
                "zaiti.employee.transfer"
            ].sudo().browse(transfer_id)

            if not transfer.exists():
                return error(
                    "Employee transfer not found.",
                    status=404,
                )

            employee = request.env["hr.employee"].sudo().browse(
                data["employee_id"]
            )

            if not employee.exists():
                return error(
                    "Employee not found.",
                    status=404,
                )

            if not employee.department_id:
                return error(
                    "Employee is not assigned to a department.",
                    status=400,
                )

            values = {
                "employee_id": employee.id,
                "current_department_id": employee.department_id.id,
                "target_department_id": data["to_department_id"],
                "reason": data["reason"],
                "transfer_type": data.get(
                    "transfer_type",
                    "temporary",
                ),
                "start_date": data["start_date"],
                "end_date": (
                    data.get("end_date")
                    if data.get("transfer_type") == "temporary"
                    else False
                ),
            }

            transfer.write(values)

            return success(
                message="Employee transfer updated successfully.",
            )

        except Exception as e:
            return error(
                str(e),
                status=500,
            )

    @api_route(
        "/api/employee-transfers/<int:transfer_id>/print",
        auth="public",
        methods=["POST"],
        csrf=False
    )
    @require_api_token
    def print_employee_transfer(self, transfer_id):
        try:

            transfer = request.env[
                "zaiti.employee.transfer"
            ].sudo().browse(transfer_id)

            if not transfer.exists():
                return error(
                    "Employee transfer not found.",
                    status=404,
                )

            report = request.env.ref(
                "zaiti_branch_staff_transfer.action_employee_transfer_report"
            ).sudo()

            pdf_content, _ = request.env["ir.actions.report"].sudo()._render_qweb_pdf(
                report.report_name,
                [transfer.id],
            )

            return request.make_response(
                pdf_content,
                headers=[
                    ("Content-Type", "application/pdf"),
                    (
                        "Content-Disposition",
                        f'inline; filename="employee-transfer-{transfer.id}.pdf"',
                    ),
                ],
            )

        except Exception as e:
            return error(
                str(e),
                status=500,
            )
            
    @api_route(
        "/api/employee-transfers/<int:transfer_id>/send",
        auth="public",
        methods=["POST"],
        csrf=False,
    )
    @require_api_token
    def send_employee_transfer_report(self, transfer_id):
        try:

            transfer = request.env[
                "zaiti.employee.transfer"
            ].sudo().browse(transfer_id)

            if not transfer.exists():
                return error(
                    "Employee transfer not found.",
                    status=404,
                )

            report = request.env.ref(
                "zaiti_branch_staff_transfer.action_employee_transfer_report"
            ).sudo()

            pdf_content, _ = request.env[
                "ir.actions.report"
            ].sudo()._render_qweb_pdf(
                report.report_name,
                [transfer.id],
            )

            attachment = request.env[
                "ir.attachment"
            ].sudo().create({
                "name": f"{transfer.name}.pdf",
                "type": "binary",
                "datas": base64.b64encode(pdf_content),
                "mimetype": "application/pdf",
                "res_model": transfer._name,
                "res_id": transfer.id,
            })

            recipients = request.env[
                "zaiti.employee.transfer.report.recipient"
            ].sudo().search([
                ("active", "=", True),
            ])

            if not recipients:
                return error(
                    "No active report recipients have been configured.",
                    status=400,
                )

            email_list = recipients.mapped(
                "employee_id.work_email"
            )

            email_list = [
                email
                for email in email_list
                if email
            ]

            if not email_list:
                return error(
                    "None of the configured recipients have a Work Email.",
                    status=400,
                )

            email_regex = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

            invalid_emails = [
                email
                for email in email_list
                if not re.match(email_regex, email)
            ]

            if invalid_emails:
                return error(
                    "The following configured email addresses are invalid:\n\n"
                    + "\n".join(invalid_emails),
                    status=400,
                )

            mail = request.env[
                "mail.mail"
            ].sudo().create({
                "subject": "Employee Transfer Report",
                "body_html": """
                    <p>Hello,</p>

                    <p>Please find the attached Employee Transfer Report.</p>

                    <p>Regards,<br/>
                    HR Department</p>
                """,
                "email_to": ",".join(email_list),
                "attachment_ids": [(4, attachment.id)],
            })

            mail.send()

            transfer.message_post(
                body=(
                    "Employee Transfer Report sent successfully to:<br/>"
                    + "<br/>".join(email_list)
                )
            )

            return success(
                message="Employee Transfer Report sent successfully.",
            )

        except Exception as e:
            return error(
                str(e),
                status=500,
            )