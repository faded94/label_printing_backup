from odoo import models, fields, api, _
from odoo.exceptions import UserError
from PIL import Image, ImageOps
import io
from odoo.tools.misc import file_open
import requests
import base64
import binascii

class ProductLabelLayout(models.TransientModel):
    _inherit = 'product.label.layout'

    barcode_printer_id = fields.Many2one(
        'kplus.printnode.account',
        string="PrintNode Account",
        required=True,
    )
    kplus_print_format = fields.Selection(
        [
            ('sticker_helanka', 'Sticker 3 x 1 - Helanka'),
            ('sticker_kplus', 'Sticker 3 x 1 - Kplus'),
            ('card_kplus', 'Card 3 x 1 - Kplus'),
            ('card_helanka', 'Card 3 x 1 - Helanka'),
        ],
        required=True,default='sticker_helanka',
    )
    
    label_design_id = fields.Many2one(
        'label.design',
        string='Label Design',
        required=True
    )
    
    product_count_ids = fields.One2many(
        'kplus.product.count',
        'layout_id'
    )
    printers_ids = fields.Many2many(
        'kplus.printnode.printer',
        string="Printers",
    )

    @api.onchange('barcode_printer_id')
    def onchange_barcode_printer_id(self):
        if self.barcode_printer_id:
            self.printers_ids = self.barcode_printer_id.printnode_printer_ids.filtered(lambda p: p.active_printer)
        else:
            self.printers_ids = False  


    def process(self):
        for rec in self:
            resmodel = rec.env.context.get('active_model')
            resactive = rec.env.context.get('active_id')
            products = []
            print("Model:", resmodel, "ID:", resactive)
            qty = rec.custom_quantity

            
            print("Products to print:", len(products))
            print("Quantity per product:", qty)
            print("-----------------------------------")

            if not rec.product_count_ids:
                raise UserError(
                    _("No product to print, if the product is archived please unarchive it before printing its label.")
                )
            else:
                for pc in rec.product_count_ids:
                    price=pc.product_id.list_price
                    if rec.pricelist_id:

                        if rec.pricelist_id.id in  pc.product_id.pricelist_rule_ids.pricelist_id.ids:
                            price = pc.product_id.pricelist_rule_ids.filtered(lambda prc:prc.pricelist_id.id==rec.pricelist_id.id).fixed_price
                        try:
                            price=float(price)
                        except:
                            price=pc.product_id.list_price
                  
                    products.append((pc.product_id, price, pc.count))

            # ---------------------------------------------------------
            # PRINT LOOP
            # ---------------------------------------------------------
            printers = rec.printers_ids
            if not printers:
                raise UserError(_("No active printer found in the selected PrintNode account. Please set an active printer before printing labels."))
            print("Active Printers:", len(printers))
            for product, price, qty in products:
                name = product.display_name
                barcode = product.barcode
                if not barcode:
                    raise UserError(
                        _("Product %s does not have a barcode set. Please set a barcode before printing labels.") % name
                    )
                print('########################')
                print(f"Product: {name}")
                print(f"Barcode: {barcode}")
                print(f"Price: {float(price):.2f}")
                print(f"Qty: {qty}")
                print('########################')
                price_text = f"{float(price):.2f}"  
                for printer in printers:
                    image_path = ''
                    if rec.kplus_print_format == 'sticker_helanka' :
                        image_path = 'barcode_label_printing/static/src/img/helanka_sach.bmp'
                    elif rec.kplus_print_format == 'sticker_kplus' :
                        image_path = 'barcode_label_printing/static/src/img/kplus_sach.bmp'

                    rec.send_sticker_barcodes_to_printer(name,barcode,price_text,qty,printer.printer_id,rec.barcode_printer_id.api_key,rec.barcode_printer_id.path,image_path)
        #     message = "Your custom message here."

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Print Successful'),
                'message': _('The labels have been successfully sent to the printer.'),
                'sticky': False,
            }
        }

 
    def load_tspl_bitmap(self, image_path):
        """Return raw black/white bytes ready for TSPL BITMAP command."""
        with file_open(image_path, 'rb') as f:
            img = Image.open(f).convert('1')          # 1-bit, 0=black, 255=white

        # make width a multiple of 8
        w, h = img.size
        new_w = ((w + 7) // 8) * 8
        img = img.crop((0, 0, new_w, h))            # keep top-left, extend right with white

        # pack 8 pixels per byte, MSB first, top-to-bottom
        raw = img.tobytes()                         # one row = ceil(new_w/8) bytes
        row_bytes = new_w // 8
        bitmap = bytearray()
        for y in range(h):
            offset = y * row_bytes
            bitmap.extend(raw[offset:offset + row_bytes])

        return bitmap, row_bytes, h

    
    def send_sticker_barcodes_to_printer(
        self,
        product,
        barcode,
        price,
        qty,
        printer,
        api,
        url,
        image_path
    ):
        bmp_bytes, width_bytes, height = self.load_tspl_bitmap(image_path)

        labels_per_row = self.label_design_id.label_rows

        full_rows = qty // labels_per_row
        remaining = qty % labels_per_row

        payload = b''

        # ---------------------------------------------------------
        # FULL ROWS
        # ---------------------------------------------------------
        if full_rows:
            payload += self.label_design_id.printer_vals(
                product=product,
                barcode=barcode,
                price=price,
                stickers=labels_per_row,
                prints=full_rows,
                width_bytes=width_bytes,
                height=height
            )

        # ---------------------------------------------------------
        # REMAINING ROW (PARTIAL)
        # ---------------------------------------------------------
        if remaining:
            payload += self.label_design_id.printer_vals(
                product=product,
                barcode=barcode,
                price=price,
                stickers=remaining,
                prints=1,
                width_bytes=width_bytes,
                height=height
            )

        if not payload:
            return
        
        # print("//////////////////////////////////////////////////////////////////////////////////")
        # print(payload)

        payloadd = {
            "printerId": printer,
            "title": "Odoo Barcode Label",
            "contentType": "raw_base64",
            "content": base64.b64encode(payload).decode(),
            "source": "Odoo 19"
        }
        

        try:
            response = requests.post(
                url,
                json=payloadd,
                auth=(api, "")
            )

            if response.status_code not in (200, 201):
                raise UserError(
                    _("Failed to send print job to printer. Response = %s")
                    % response.text
                )

        except requests.exceptions.RequestException as e:
            raise UserError(_("Error connecting to printer: %s") % str(e))


class ProductCount(models.TransientModel):
    """Simple model to keep a custom product count."""

    _name = 'kplus.product.count'
    _description = 'Product Count'

    product_id = fields.Many2one(
        'product.product',
        string='Product'
    )
    count = fields.Integer(string='Count', default=1)

    layout_id = fields.Many2one(
        'product.label.layout',
        ondelete='cascade'
    )