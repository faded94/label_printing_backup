from odoo import models, fields, api


class ProductProduct(models.Model):
    _inherit = "product.product"


    @api.readonly
    def action_open_label_layout(self):       
        action = self.env['ir.actions.act_window']._for_xml_id(
            'product.action_open_label_layout'
            )

        lines = []
        for rec in self:
            lines.append((0, 0, {
                'product_id': rec.id,
                'count': 1,
            }))
        
        action['context'] = {
            'default_product_count_ids': lines
        }
        return action
