from odoo import models, fields, api
from datetime import datetime, timedelta
import random

class ProcessMiningEventLog(models.Model):
    _name = 'pm.event.log'
    _description = 'Supply Chain Process Mining Event Log'
    _order = 'case_id, timestamp asc'

    case_id = fields.Char(string='Case ID (Order Ref)', required=True, index=True)
    activity = fields.Char(string='Activity', required=True)
    timestamp = fields.Datetime(string='Timestamp', required=True)
    resource = fields.Char(string='Department / Resource')
    variant = fields.Char(string='Process Variant')
    duration_hours = fields.Float(string='Step Duration (Hours)', digits=(10, 2))

    def action_generate_demo_data(self):
        """Auto-generate realistic backdated supply chain event logs with variants."""
        self.search([]).unlink()
        base_date = datetime.now() - timedelta(days=45)

        variants = [
            ('Standard Order-to-Cash', [
                ('Quotation Created', 'Sales', 0),
                ('Sales Order Confirmed', 'Sales', 4),
                ('Delivery Validated', 'Warehouse', 24),
                ('Invoice Posted', 'Accounting', 12),
            ]),
            ('Stockout -> Purchase -> Deliver', [
                ('Quotation Created', 'Sales', 0),
                ('Sales Order Confirmed', 'Sales', 6),
                ('RFQ / Purchase Order Sent', 'Purchasing', 18),
                ('Goods Received', 'Warehouse', 72),
                ('Delivery Validated', 'Warehouse', 20),
                ('Invoice Posted', 'Accounting', 10),
            ]),
            ('Make-to-Order (MRP)', [
                ('Quotation Created', 'Sales', 0),
                ('Sales Order Confirmed', 'Sales', 5),
                ('Manufacturing Order Created', 'Production', 12),
                ('Production Completed', 'Production', 48),
                ('Delivery Validated', 'Warehouse', 16),
                ('Invoice Posted', 'Accounting', 8),
            ]),
        ]

        records = []
        for i in range(1, 101):
            case_ref = f'SO-{2026000 + i}'
            variant_name, steps = random.choices(variants, weights=[50, 30, 20], k=1)[0]
            current_time = base_date + timedelta(days=random.randint(0, 30), hours=random.randint(8, 17))

            for activity, resource, avg_hours in steps:
                jitter = random.uniform(0.6, 1.8) if avg_hours > 0 else 0
                dur = round(avg_hours * jitter, 2)
                current_time += timedelta(hours=dur)
                records.append({
                    'case_id': case_ref,
                    'activity': activity,
                    'timestamp': current_time,
                    'resource': resource,
                    'variant': variant_name,
                    'duration_hours': dur,
                })

        self.create(records)