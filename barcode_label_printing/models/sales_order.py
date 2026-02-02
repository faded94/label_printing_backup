from odoo import models, fields, api


class SaleseOrder(models.Model):
    _inherit = "sale.order"


    @api.readonly
    def action_open_label_layout(self):       
        action = self.env['ir.actions.act_window']._for_xml_id(
            'product.action_open_label_layout'
            )

        lines = []
        for product in self.order_line:
            if product.product_id:
                lines.append((0, 0, {
                    'product_id': product.product_id.id,
                    'count': product.product_uom_qty,
                }))
        action['context'] = {
            'default_product_count_ids': lines
        }
        return action
