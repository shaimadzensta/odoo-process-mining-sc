from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        for order in orders:
            self.env['pm.event.log'].sudo().create({
                'case_id': order.name,
                'activity': 'Quotation Created',
                'timestamp': fields.Datetime.now(),
                'resource': 'Sales',
                'variant': 'Standard Order-to-Cash',
                'duration_hours': 0.0,
            })
        return orders

    def action_confirm(self):
        res = super().action_confirm()
        for order in self:
            last_log = self.env['pm.event.log'].sudo().search(
                [('case_id', '=', order.name)], order='timestamp desc', limit=1
            )
            now = fields.Datetime.now()
            dur = (now - last_log.timestamp).total_seconds() / 3600.0 if last_log else 0.0
            self.env['pm.event.log'].sudo().create({
                'case_id': order.name,
                'activity': 'Sales Order Confirmed',
                'timestamp': now,
                'resource': 'Sales',
                'variant': 'Standard Order-to-Cash',
                'duration_hours': max(0.0, dur),
            })
        return res


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        res = super().button_validate()
        for picking in self:
            if picking.state == 'done' and picking.origin:
                activity = 'Delivery Validated' if picking.picking_type_code == 'outgoing' else 'Goods Received'
                last_log = self.env['pm.event.log'].sudo().search(
                    [('case_id', '=', picking.origin)], order='timestamp desc', limit=1
                )
                now = fields.Datetime.now()
                dur = (now - last_log.timestamp).total_seconds() / 3600.0 if last_log else 0.0
                self.env['pm.event.log'].sudo().create({
                    'case_id': picking.origin,
                    'activity': activity,
                    'timestamp': now,
                    'resource': 'Warehouse',
                    'variant': 'Standard Order-to-Cash',
                    'duration_hours': max(0.0, dur),
                })
        return res


class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_post(self):
        res = super().action_post()
        for move in self:
            if move.move_type == 'out_invoice' and move.invoice_origin:
                last_log = self.env['pm.event.log'].sudo().search(
                    [('case_id', '=', move.invoice_origin)], order='timestamp desc', limit=1
                )
                now = fields.Datetime.now()
                dur = (now - last_log.timestamp).total_seconds() / 3600.0 if last_log else 0.0
                self.env['pm.event.log'].sudo().create({
                    'case_id': move.invoice_origin,
                    'activity': 'Invoice Posted',
                    'timestamp': now,
                    'resource': 'Accounting',
                    'variant': 'Standard Order-to-Cash',
                    'duration_hours': max(0.0, dur),
                })
        return res
    