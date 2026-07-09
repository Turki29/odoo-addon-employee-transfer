from odoo import fields, models
from odoo.exceptions import ValidationError
import re
from odoo import api


class EmployeeTransferReportRecipient(models.Model):
    _name = "zaiti.employee.transfer.report.recipient"
    _description = "Employee Transfer Report Recipient"
    _order = "employee_id"

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
    )

    email = fields.Char(
        related="employee_id.work_email",
        store=True,
        readonly=True,
    )

    active = fields.Boolean(
        default=True,
    )
    
    _sql_constraints = [
    (
        "unique_employee",
        "unique(employee_id)",
        "This employee is already a report recipient.",
    )
    ]


    @api.constrains("employee_id")
    def _check_employee_email(self):
        for record in self:
            if not record.employee_id.work_email:
                raise ValidationError(
                    "The selected employee does not have a Work Email."
                )