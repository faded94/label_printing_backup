from odoo import models, fields, api
from PIL import Image, ImageOps, ImageDraw, ImageFont
import base64
import io
from io import BytesIO
from barcode.writer import ImageWriter
from odoo.tools.misc import file_open

try:
    import barcode
    from barcode.writer import ImageWriter
except ImportError:
    barcode = None

class LabelDesign(models.Model):
    _name = 'label.design'
    _description = 'Label Design'
    

    name = fields.Char(string='Name', help='Label design name')
    label_rows = fields.Integer(string='Labels for a Row', default=3, help='Number of labels/Stickers in a single row')

    size_x = fields.Integer(string='Size X',default=0, help='Label width in mm')
    size_y = fields.Integer(string='Size Y',default=0, help='Label height in mm')

    gap = fields.Integer(string='Gap', default=0, help='Gap between labels in mm')
    direction = fields.Integer(string='Direction', default=0, help='Print direction: 0=normal, 1=90°, 2=180°, 3=270°')

    reference_x = fields.Integer(string='Reference_X', default=0, help='Reference point X in dots')
    reference_y = fields.Integer(string='Reference_Y', default=0, help='Reference point Y in dots')

    note = fields.Text(string='Note')
    
    single_label_design_ids = fields.One2many(
        'single.label.design','label_design_id', string='Single Label Designs'
        )

    def load_tspl_bitmap(self, image_binary):
        """
        Return raw black/white bytes ready for TSPL BITMAP command
        from an image stored in a Binary field (base64).
        
        image_binary: Odoo Binary field value (base64 bytes)
        """
        if not image_binary:
            return b"", 0, 0

        # Odoo Binary fields are base64 encoded, decode them
        import base64
        img_data = base64.b64decode(image_binary)

        # open image from bytes
        img = Image.open(BytesIO(img_data)).convert('1')  # 1-bit, 0=black, 255=white

        # make width a multiple of 8
        width, height = img.size
        new_width = ((width + 7) // 8) * 8
        img = img.crop((0, 0, new_width, height))  # keep top-left, extend right with white

        # pack 8 pixels per byte, MSB first, top-to-bottom
        raw = img.tobytes()                         # one row = ceil(new_w/8) bytes
        row_bytes = new_width // 8
        bitmap = bytearray()
        for y in range(height):
            offset = y * row_bytes
            bitmap.extend(raw[offset:offset + row_bytes])

        return bitmap, row_bytes, height

    def printer_vals(self, product="ABC", barcode="12345", price="1000", stickers=2, prints=1, width_bytes=1, height=1):
        narrow = 2
        if len(barcode) > 8:
            narrow = 1

        encode_values = (
            f'SIZE {self.size_x} mm,{self.size_y} mm\n'
            f'GAP {self.gap} mm,0\n'
            f'DIRECTION {self.direction}\n'
            f'REFERENCE {self.reference_x},{self.reference_y}\n'
            f'CLS'
            
            ).encode()
        stickers_field = self.single_label_design_ids.filtered(lambda r: r.sequence <= stickers)
        # print('-----------------encode_values',stickers_field)
        for stick in stickers_field:
            bmp_bytes, width_bytes, height = self.load_tspl_bitmap(stick.binary_image)
            encode_values += (
                f'\nTEXT {stick.product_x},{stick.product_y},"{stick.product_font}",{stick.product_rotation},{stick.product_x_scale},{stick.product_y_scale},"{product}"\n'
                f'BARCODE {stick.barcode_x},{stick.barcode_y},"{stick.barcode_height}",{stick.barcode_rotation},{stick.barcode_narrow},{stick.barcode_wide},{narrow},{narrow},"{barcode}"\n'
                f'TEXT {stick.price_x},{stick.price_y},"{stick.price_font}",{stick.price_rotation},{stick.price_x_scale},{stick.price_y_scale},"RS.{price}"\n'
                f'BITMAP {stick.bitmap_x},{stick.bitmap_y},{width_bytes},{height},0,'
            ).encode () + bmp_bytes 

        encode_values += (
            f'\nPRINT {prints}\n'
        ).encode()
        return encode_values
        # print('****************************************************')
        # print(encode_values)
    
    

    # @api.onchange('label_rows')
    # def _onchange_label_rows(self):
    #     if self.label_rows and self.label_rows > 0:
    #         self.single_label_design_ids = [(5, 0, 0)]
    #         new_designs = []
    #         for seq in range(1, self.label_rows + 1):
    #             new_designs.append((0, 0, {
    #                 'sequence': seq,
    #                 'name': f'Sticker {seq}',
    #             }))
    #         self.single_label_design_ids = new_designs
    @api.onchange('label_rows')
    def _onchange_label_rows(self):
        if not self.label_rows or self.label_rows <= 0:
            return

        # Existing sequences
        existing_sequences = self.single_label_design_ids.mapped('sequence')

        # -------------------
        # Add new sequences if needed
        # -------------------
        new_designs = []
        for seq in range(1, self.label_rows + 1):
            if seq not in existing_sequences:
                new_designs.append((0, 0, {
                    'sequence': seq,
                    'name': f'Sticker {seq}',
                }))
        if new_designs:
            self.single_label_design_ids = [(4, rec.id) for rec in self.single_label_design_ids] + new_designs

        # -------------------
        # Remove extra sequences if label_rows decreased
        # -------------------
        for stick in self.single_label_design_ids:
            if stick.sequence > self.label_rows:
                self.single_label_design_ids -= stick



    def _get_font(self, size):
        """
        Load a scalable font safely.
        Works on dev, prod, docker, Odoo 19.
        """
        try:
            # Try common Linux font
            return ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                size
            )
        except Exception:
            # Absolute fallback (always exists)
            return ImageFont.load_default()

    
    def action_generate_preview(self):
        self.ensure_one()

        product = "Blue Shoe"
        barcode_val = "123456789111315"
        price = "1.00"
        stickers = 1

        if not barcode:
            raise ValueError("python-barcode not available")

        PREVIEW_SCALE = 2
        PRINTER_DPI = 203
        GAP = max(self.gap, 2)

        ref_x = self.reference_x or 0
        ref_y = self.reference_y or 0

        stickers_field = (
            self.single_label_design_ids
            .filtered(lambda r: r.sequence == stickers)
        )

       
        # ===============================
        stick = stickers_field[0]   

        # -------------------------------
        # Generate barcode image
        # -------------------------------
        bar_height = stick.barcode_height or 60

        barcode_generator = barcode.get('code128', barcode_val, writer=ImageWriter())
        buf = BytesIO()
        barcode_generator.write(buf, {
            'module_width': 0.8,
            'module_height': bar_height,
            'quiet_zone': 2,
            'write_text': False,
            'dpi': PRINTER_DPI,
        })
        buf.seek(0)
        barcode_img = Image.open(buf).convert("RGB")

        max_barcode_height = barcode_img.height   
        max_barcode_width = barcode_img.width     

        # -------------------------------
        # LOAD LOGO (binary_image)
        # -------------------------------
        logo_img = None
        if stick.binary_image:
            logo_img = Image.open(
                BytesIO(base64.b64decode(stick.binary_image))
            ).convert("RGBA")

            # scale logo to barcode height
            ratio = barcode_img.height / logo_img.height
            logo_img = logo_img.resize(
                (int(logo_img.width * ratio), barcode_img.height),
                Image.LANCZOS
            )

        # -------------------------------
        # Fonts
        # -------------------------------
        font_size = max(int(max_barcode_height / 12), 10)
        font = self._get_font(font_size)
        text_height = font.getbbox("ABC")[3]

        # -------------------------------
        # BASE Y POSITIONS (STATIC)
        # -------------------------------
        base_y = {}
        base_y['product'] = ref_y
        base_y['barcode'] = base_y['product'] + text_height + GAP
        base_y['barcode_text'] = base_y['barcode'] + max_barcode_height + GAP
        base_y['price'] = base_y['barcode_text'] + text_height + GAP

        # -------------------------------
        # CANVAS SIZE
        # -------------------------------
        extra_logo_width = logo_img.width if logo_img else 0   

        canvas_width = int(
            (max_barcode_width + extra_logo_width + 40) * PREVIEW_SCALE
        )
        canvas_height = int(
            (base_y['price'] + text_height + GAP) * PREVIEW_SCALE
        )

        img = Image.new("RGB", (canvas_width, canvas_height), "white")
        draw = ImageDraw.Draw(img)

        # -------------------------------
        # PRODUCT
        # -------------------------------
        product_y = base_y['product'] + (stick.product_y or 0) * PREVIEW_SCALE
        draw.text(
            ((ref_x + (stick.product_x or 0)) * PREVIEW_SCALE, product_y),
            product,
            fill="black",
            font=font
        )

        # -------------------------------
        # BARCODE
        # -------------------------------
        barcode_x = (ref_x + (stick.barcode_x or 0)) * PREVIEW_SCALE
        barcode_y = base_y['barcode'] + (stick.barcode_y or 0) * PREVIEW_SCALE

        img.paste(
            barcode_img,
            (int(barcode_x), int(barcode_y))
        )

        # -------------------------------
        # LOGO RIGHT OF BARCODE
        # -------------------------------
        if logo_img:
            logo_x = barcode_x + barcode_img.width + 5
            logo_y = barcode_y
            img.paste(
                logo_img,
                (int(logo_x), int(logo_y)),
                logo_img
            )

        # -------------------------------
        # BARCODE VALUE
        # -------------------------------
        barcode_width, barcode_height = draw.textsize(barcode_val, font=font)
        draw.text(
            (
                barcode_x + (barcode_img.width - barcode_width) // 2,
                base_y['barcode_text'] + (stick.barcode_y or 0) * PREVIEW_SCALE
            ),
            barcode_val,
            fill="black",
            font=font
        )

        # -------------------------------
        # PRICE
        # -------------------------------
        price_y = base_y['price'] + (stick.price_y or 0) * PREVIEW_SCALE
        draw.text(
            ((ref_x + (stick.price_x or 0)) * PREVIEW_SCALE, price_y),
            f"RS.{price}",
            fill="black",
            font=font
        )

        # -------------------------------
        # ROTATION
        # -------------------------------
        if self.direction:
            img = img.rotate(self.direction * 90, expand=True)

        # -------------------------------
        # SEND TO WIZARD
        # -------------------------------
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        preview_image = base64.b64encode(buffer.getvalue()).decode()

        wizard = self.env['label.design.preview.wizard'].create({
            'label_design_id': self.id,
            'preview_image': preview_image,
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'label.design.preview.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }

