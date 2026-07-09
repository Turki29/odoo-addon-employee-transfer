from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ZaitiEmployeeTransfer(models.Model):
    _name = "zaiti.employee.transfer"
    _description = "Zaiti Employee Transfer"
    _order = "request_date desc, id desc"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    name = fields.Char(
        string="Reference",
        required=True,
        copy=False,
        default="New",
    )

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        tracking=True
    )

    employee_phone = fields.Char(
        string="Employee Phone",
        related="employee_id.work_phone",
        readonly=True,
    )

    current_department_id = fields.Many2one(

        "hr.department",

        string="Current Department",

        required=True,
        tracking=True
    )

    target_department_id = fields.Many2one(
        "hr.department",
        string="Target Department",
        required=True,
        tracking=True

    )
    original_department_id = fields.Many2one(
        "hr.department",
        string="Original Department",
        readonly=True,
    )

    is_returned = fields.Boolean(
        string="Returned",
        default=False,
        readonly=True,
    )

    requested_by_name = fields.Char(
        string="Requested By",
        default=lambda self: self.env.user.name,
        readonly=True,
    )

    request_date = fields.Date(
        string="Request Date",
        default=fields.Date.context_today,
        required=True,
        
    )

    transfer_type = fields.Selection(
        [
            ("temporary", "Temporary"),
            ("permanent", "Permanent"),
        ],
        string="Transfer Type",
        default="temporary",
        required=True,
        tracking=True
    )

    start_date = fields.Date(
        string="Start Date",
        required=True,
        tracking=True
    )

    end_date = fields.Date(
        string="End Date",
        tracking=True
    )

    duration_days = fields.Integer(
        string="Duration Days",
        compute="_compute_duration_days",
    )

    reason = fields.Text(
        string="Transfer Reason",
        required=True,
    )

    manager_notes = fields.Text(
        string="Manager Notes",
        tracking=True
    )

    rejection_reason = fields.Text(
        string="Rejection Reason",
        tracking=True
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("done", "Done"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        required=True,
        tracking=True
    )

    @api.depends("start_date", "end_date", "transfer_type")
    def _compute_duration_days(self):
        for record in self:
            if (
                record.transfer_type == "temporary"
                and record.start_date
                and record.end_date
            ):
                record.duration_days = (record.end_date - record.start_date).days + 1
            else:
                record.duration_days = 0

    @api.onchange("employee_id")
    def _onchange_employee_id(self):
        if self.employee_id:
            self.current_department_id = self.employee_id.department_id
            
    @api.constrains("current_department_id", "target_department_id")
    def _check_different_departments(self):
        for record in self:
            if (
                record.current_department_id
                and record.target_department_id
                and record.current_department_id == record.target_department_id
            ):
                raise ValidationError(
                    "Current Department and Target Department must be different."
                )

    @api.constrains("transfer_type", "start_date", "end_date")
    def _check_temporary_dates(self):
        for record in self:
            if record.transfer_type == "temporary":
                if not record.end_date:
                    raise ValidationError(
                        "End Date is required for temporary transfers."
                    )

                if (
                    record.start_date
                    and record.end_date
                    and record.end_date < record.start_date
                ):
                    raise ValidationError(
                        "End Date cannot be before Start Date."
                    )

    def action_submit(self):
        for record in self:
            record.state = "submitted"
            record.activity_schedule(
                "mail.mail_activity_data_todo",
                user_id=self.env.ref("base.user_admin").id,
                summary="Review Employee Transfer",
                note=f"""
                Employee: {record.employee_id.name}
                From: {record.current_department_id.name}
                To: {record.target_department_id.name}

                Please review and approve or reject this transfer.
                """,
                date_deadline=fields.Date.today(),
            )

        

    def action_approve(self):
        for record in self:
            record.state = "approved"
            record.activity_feedback(
                ["mail.mail_activity_data_todo"]
            )

    def action_reject(self):
        for record in self:
            if not record.rejection_reason:
                raise ValidationError(
                    "Please add a rejection reason before rejecting."
                )
            record.message_post(
             body="Transfer request rejected."
            )
            record.state = "rejected"

    def action_cancel(self):
        for record in self:
            record.state = "cancelled"
            
    def action_mark_done(self):
        for record in self:
            if record.state != "approved":
                raise ValidationError(
                    "Only approved transfers can be marked as done."
                )
            
            record.original_department_id = record.employee_id.department_id
        
            record.employee_id.write({
                "department_id": record.target_department_id.id,
            })
            
            record.message_post(
                body="Transfer request approved."
            )

            record.state = "done"
    @api.model
    def _cron_return_temporary_transfers(self):
        today = fields.Date.today()

        transfers = self.search([
            ("transfer_type", "=", "temporary"),
            ("state", "=", "done"),
            ("is_returned", "=", False),
            ("end_date", "<", today),
        ])

        for transfer in transfers:
            transfer.employee_id.write({
                "department_id": transfer.original_department_id.id,
            })

            transfer.is_returned = True

            transfer.message_post(
                body=(
                    f"Temporary transfer ended. "
                    f"Employee automatically returned to "
                    f"<b>{transfer.original_department_id.name}</b>."
                )
            )
    
    def action_print_report(self):
        self.ensure_one()

        return self.env.ref(
            "zaiti_branch_staff_transfer.action_employee_transfer_report"
        ).report_action(self)
    
    def action_open_send_report_wizard(self):
        self.ensure_one()

        return {
            "type": "ir.actions.act_window",
            "name": "Send Report",
            "res_model": "zaiti.employee.transfer.send.report.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_transfer_id": self.id,
            },
        }