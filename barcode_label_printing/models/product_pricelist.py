from odoo import models, fields,api


class ProductPricelist(models.Model):
    _inherit = "product.pricelist"


    @api.readonly
    def action_open_label_layout(self):
        action = self.env['ir.actions.act_window']._for_xml_id(
            'product.action_open_label_layout'
        )

        products = []
        for item in self.item_ids:
            if item.product_id:
                products.append((0,0,{'product_id':item.product_id.id}))
                print('11111111111',products)
            elif item.product_tmpl_id:
                print('--------------------',item.product_tmpl_id.product_variant_id)
                products.append((0,0,{'product_id':item.product_tmpl_id.product_variant_id.id}))
        print('products----',products)
        action['context'] = {
            'default_product_count_ids': products,
            'default_pricelist_id': self.id
        }
        print('action----',action)
        return action
