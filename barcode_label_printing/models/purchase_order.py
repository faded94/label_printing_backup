from odoo import models, fields, api

class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.readonly
    def action_open_label_layout(self):       
        action = self.env['ir.actions.act_window']._for_xml_id('product.action_open_label_layout')
        lines = []
        for product in self.order_line:
            lines.append((0, 0, {
                'product_id': product.product_id.id,
                'count': product.product_qty,
            }))

        action['context'] = {
            'default_product_count_ids': lines
        }
        return action
