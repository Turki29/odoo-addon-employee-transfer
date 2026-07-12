{
    "name": "Zaiti Branch Staff Transfer",
    "version": "14.0.2.0.0",
    "summary": "Manage employee transfers between branches",
    "description": """
        Employee transfer requests between branches with approval workflow.
    """,
    "author": "Turki",
    "category": "Human Resources",
    "depends": ["base", "hr", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "data/mail_server.xml",
        "views/employee_transfer_views.xml",
        "data/employee_transfer_cron.xml",
        "report/employee_transfer_report.xml",
        "report/employee_transfer_templates.xml",
        "views/send_report_wizard_views.xml",
        "views/transfer_report_recipients.xml",
        "views/api_token_views.xml",
    ],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}