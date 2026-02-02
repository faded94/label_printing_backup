{
    "name": "Product Labels",
    "version": "1.4",
    "summary": "Add Card 2.1 x 1.1 label format to product.label.layout",
    "category": "Product",
    "author": "Core48 pvt(LTD)",
    "website": "https://core48.com",
    "license": "LGPL-3",
    "depends": ['product','sale_management','sale','purchase','stock', 'labelprinting'],
    "data": [
        "security/ir.model.access.csv",
        "views/product_label_layout_inherit_view.xml",
        "views/printnode_account.xml",
    ],
    
    "installable": True,
    "application": False,
}
