from odoo import models, fields

class LabelDesignPreviewWizard(models.TransientModel):
    _name = 'label.design.preview.wizard'
    _description = 'Label Design Preview'

    label_design_id = fields.Many2one(
        'label.design',
        string="Label Design",
        readonly=True
    )

    preview_image = fields.Binary(
        string='Preview Image of 1st Sticker', 
        help='This preview is for reference only. It provides a general idea of the label layout, but the final printed output may vary slightly depending on printer settings, DPI, and media.'
                                  ) 

    preview_text = fields.Text(
        string="Preview",
        readonly=True
    )