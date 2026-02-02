from odoo import models, fields, api
from odoo.exceptions import ValidationError
import requests

class KplusPrintNodeAccount(models.Model):
    _name = "kplus.printnode.account"
    _description = "KPlus PrintNode Account"


    name = fields.Char(string="Account Name", required=True)
    path = fields.Char(string="URL/IP Address", required=True, default="https://api.printnode.com/printjobs")
    api_key = fields.Char(string="API Key", required=True)
    printnode_printer_ids = fields.One2many(
        'kplus.printnode.printer',
        'printnode_account_id',
        string="Printers",
    )
   
    _sql_constraints = [
        ('unique_account_name', 'unique(name)', 'Account name must be unique.'),
        ('unique_account_api_key', 'unique(api_key)', 'Account API Key must be unique.'),
    ]

    def action_load_printers(self):
        print("Loading printers from PrintNode for account:", self.name)
        try:
            printers=requests.get(
                    "https://api.printnode.com/printers",
                    auth=(self.api_key, "")
                ).json()
          
            self.printnode_printer_ids = [(5, 0, 0)]  # Clear existing printers
            for pp1 in printers:
                self.env['kplus.printnode.printer'].create({
                    'account_id': self.id,
                    'name': pp1.get('name'),
                    'printer_id': pp1.get('id'),
                    'active_printer': pp1.get('default'),
                    'printnode_account_id': self.id,
                })
        except Exception as e:
            raise ValidationError(f"Failed to load printers: {str(e)}")
        
class PrintNodePrinters(models.Model):
    _name = "kplus.printnode.printer"
    _description = "KPlus PrintNode Printers"

    account_id = fields.Many2one(
        'kplus.printnode.account',
        string="PrintNode Account",
        required=True,
    )
    name = fields.Char(string="Printer Name", required=True)
    printer_id = fields.Integer(string="Printer ID", required=True)
    active_printer = fields.Boolean(string="Active Printer", default=False)
    printnode_account_id = fields.Many2one('kplus.printnode.account', string="PrintNode Account")