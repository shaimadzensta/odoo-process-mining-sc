{
    'name': 'Supply Chain Process Mining',
    'version': '1.0',
    'category': 'Supply Chain',
    'summary': 'Process mining event logs, KPIs, DFG maps, variants, and bottleneck detection for Odoo Supply Chain.',
    'depends': ['base', 'sale', 'stock', 'purchase', 'mrp', 'account'],    'data': [
    'views/process_mining_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}