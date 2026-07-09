import hashlib
import secrets

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ZaitiApiToken(models.Model):
    _name = "zaiti.api.token"
    _description = "API Token"
    _order = "create_date desc"

    name = fields.Char(
        required=True,
    )

    token_hash = fields.Char(
        readonly=True,
        copy=False,
    )

    active = fields.Boolean(
        default=True,
    )

    expires_at = fields.Datetime(
        string="Expires At",
        required=True,
    )

    last_used_at = fields.Datetime(
        string="Last Used",
        readonly=True,
    )

    @api.constrains("expires_at")
    def _check_expiration(self):
        for record in self:
            if (
                record.expires_at
                and record.expires_at <= fields.Datetime.now()
            ):
                raise ValidationError(
                    "Expiration date must be in the future."
                )

    @api.model
    def _generate_token(self):
        token = "zt_" + secrets.token_urlsafe(32)

        token_hash = hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

        return token, token_hash


    def action_generate_token(self):
        self.ensure_one()

        token, token_hash = self._generate_token()

        self.token_hash = token_hash

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "API Token Generated",
                "message": (
                    "Copy this token now. "
                    "You won't be able to see it again.\n\n"
                    f"{token}"
                ),
                "sticky": True,
                "type": "success",
            },
        }