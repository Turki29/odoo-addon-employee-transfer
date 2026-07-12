import base64
import re
from odoo import fields, models
from odoo.exceptions import ValidationError


class EmployeeTransferSendReportWizard(models.TransientModel):
    _name = "zaiti.employee.transfer.send.report.wizard"
    _description = "Send Employee Transfer Report"

    transfer_id = fields.Many2one(
        "zaiti.employee.transfer",
        string="Employee Transfer",
        required=True,
        readonly=True,
    )

    subject = fields.Char(
        string="Subject",
        default="Employee Transfer Report",
        required=True,
    )

    body = fields.Html(
        string="Message",
        default="""
            <p>Hello,</p>

            <p>Please find the attached Employee Transfer Report.</p>

            <p>Regards,<br/>
            HR Department</p>
        """,
    )

    def action_send(self):
        self.ensure_one()

        report = self.env.ref(
            "zaiti_branch_staff_transfer.action_employee_transfer_report"
        )

        pdf_content, _ = self.env["ir.actions.report"]._render_qweb_pdf(
            report.report_name,
            [self.transfer_id.id],
        )

        attachment = self.env["ir.attachment"].create({
            "name": f"{self.transfer_id.name}.pdf",
            "type": "binary",
            "datas": base64.b64encode(pdf_content),
            "mimetype": "application/pdf",
            "res_model": self.transfer_id._name,
            "res_id": self.transfer_id.id,
        })

        recipients = self.env[
            "zaiti.employee.transfer.report.recipient"
        ].search([
            ("active", "=", True)
        ])

        if not recipients:
            raise ValidationError(
                "No active report recipients have been configured."
            )

        email_list = recipients.mapped("employee_id.work_email")
        email_list = [email for email in email_list if email]

        if not email_list:
            raise ValidationError(
                "None of the configured recipients have a Work Email."
            )

        if not email_list:
            raise ValidationError(
                "No valid recipient email addresses have been configured."
            )

        email_regex = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

        invalid_emails = [
            email
            for email in email_list
            if not re.match(email_regex, email)
        ]

        if invalid_emails:
            raise ValidationError(
                "The following configured email addresses are invalid:\n\n%s"
                % "\n".join(invalid_emails)
            )

        mail = self.env["mail.mail"].create({
            "subject": self.subject,
            "body_html": self.body,
            "email_to": ",".join(email_list),
            "attachment_ids": [(4, attachment.id)],
        })

        mail.send()

        self.transfer_id.message_post(
            body=(
                "Employee Transfer Report sent successfully to:<br/>"
                + "<br/>".join(email_list)
            )
        )

        return {"type": "ir.actions.act_window_close"}

        