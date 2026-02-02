from odoo import models, fields,api

class SingleLabelDesign(models.Model):
    _name = 'single.label.design'
    _description = 'Single Label Design'

    label_design_id = fields.Many2one('label.design')
    
    sequence = fields.Integer(string='Sequence')
    name = fields.Char(string='Name')

    product_x = fields.Integer(string='X', help='Horizontal position (from left, in dots)')
    product_y = fields.Integer(string='Y', help='Vertical position (from top, in dots)')
    product_font = fields.Integer(string='Font', help='Built-in printer font ID ("1", "2", "3", etc.)')
    product_rotation = fields.Integer(string='Rotation', help='Text rotation: 0=0°, 1=90°, 2=180°, 3=270°')
    product_x_scale = fields.Integer(string='X Scale', help='Horizontal scaling (1 = normal, 2 = double width)')
    product_y_scale = fields.Integer(string='Y Scale', help='Vertical scaling (1 = normal, 2 = double height)')

    barcode_x = fields.Integer(string='X', help='Horizontal position (from left, in dots)')
    barcode_y = fields.Integer(string='Y', help='Vertical position (from top, in dots)')
    barcode_height = fields.Integer(string='Height', help='Barcode height in dots')
    barcode_rotation = fields.Integer(string='Rotation', help='Barcode rotation: 0=0°, 1=90°, 2=180°, 3=270°')
    barcode_narrow = fields.Integer(string='Narrow', help='Narrow bar width in dots')
    barcode_wide = fields.Integer(string='Wide', help='Wide bar width in dots')

    price_x = fields.Integer(string='X', help='Horizontal position (from left, in dots)')
    price_y = fields.Integer(string='Y', help='Vertical position (from top, in dots)')
    price_font = fields.Integer(string='Font', help='Built-in printer font ID ("1", "2", "3", etc.)')
    price_rotation = fields.Integer(string='Rotation', help='Text rotation: 0=0°, 1=90°, 2=180°, 3=270°')
    price_x_scale = fields.Integer(string='X Scale', help='Horizontal scaling (1 = normal, 2 = double width)')
    price_y_scale = fields.Integer(string='Y Scale', help='Vertical scaling (1 = normal, 2 = double height)')

    bitmap_x = fields.Integer(string='X', help='Horizontal position (from left, in dots)')
    bitmap_y = fields.Integer(string='Y', help='Vertical position (from top, in dots)')

    binary_image = fields.Binary(string='Bitmap Data', help='Bitmap image data in a format compatible with the label printer')


    def action_open_single_label_design(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'single.label.design',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    @api.model
    def create(self, values):
        print('-----------------',values)
        result = super(SingleLabelDesign,self).create(values)
        
        return result