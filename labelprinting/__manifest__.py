{
    "name": "Label Printing",
    "version": "1.4",
    "summary": "Add Card 2.1 x 1.1 label format to product.label.layout",
    "category": "Product",
    "author": "Core48 pvt(LTD)",
    "website": "https://core48.com",
    "license": "LGPL-3",
    "depends": ['product','sale_management','sale','purchase','stock',],
    "data": [

        "data/label_design_data.xml",
        "data/single_label_design_data.xml",
        "security/ir.model.access.csv",
        
        "views/label_design.xml",
        "views/single_label_design.xml"
    ],
    
    "installable": True,
    "application": False,
}
