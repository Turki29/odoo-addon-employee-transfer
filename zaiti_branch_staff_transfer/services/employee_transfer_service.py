from odoo import models


class EmployeeTransferService(models.AbstractModel):
    _name = "zaiti.employee.transfer.service"
    _description = "Employee Transfer Service"

    def get(self, transfer_id):
        return self.env["zaiti.employee.transfer"].sudo().browse(
            transfer_id
        )

    def get_all(self, domain=None, limit=None, offset=0):
        domain = domain or []

        return self.env["zaiti.employee.transfer"].sudo().search(
            domain,
            limit=limit,
            offset=offset,
        )

    def create(
        self,
        employee_id,
        to_department_id,
        reason,
        transfer_type,
        start_date,
        end_date=None,
    ):
        employee = self.env["hr.employee"].sudo().browse(employee_id)

        if not employee.exists():
            raise ValueError("Employee not found.")

        return self.env["zaiti.employee.transfer"].sudo().create({
            "employee_id": employee.id,
            "current_department_id": employee.department_id.id,
            "target_department_id": to_department_id,
            "reason": reason,
            "transfer_type": transfer_type,
            "start_date": start_date,
            "end_date": end_date,
            "state": "submitted",
        })

    def update(self, transfer_id, vals):
        transfer = self.get(transfer_id)

        if not transfer.exists():
            raise ValueError("Transfer not found.")

        transfer.write(vals)

        return transfer

    def delete(self, transfer_id):
        transfer = self.get(transfer_id)

        if not transfer.exists():
            raise ValueError("Transfer not found.")

        transfer.unlink()