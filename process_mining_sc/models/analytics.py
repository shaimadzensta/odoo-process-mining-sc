from collections import defaultdict
from statistics import median
from odoo import fields, models


class PmCaseSummary(models.Model):
    _name = 'pm.case.summary'
    _description = 'Process Mining Case Explorer'
    _order = 'total_duration_hours desc'

    case_id = fields.Char(string='Case ID', required=True)
    variant = fields.Char(string='Process Variant')
    event_count = fields.Integer(string='Steps')
    start_time = fields.Datetime(string='Start Time')
    end_time = fields.Datetime(string='End Time')
    total_duration_hours = fields.Float(string='Cycle Time (h)', digits=(12, 2))
    has_rework = fields.Boolean(string='Rework Detected')
    sla_status = fields.Selection([
        ('on_time', 'On Time'),
        ('breached', 'SLA Breached (>72h)'),
    ], string='SLA Status')

    def action_recompute_cases(self):
        self.search([]).unlink()
        logs = self.env['pm.event.log'].search([], order='case_id asc, timestamp asc')
        cases = defaultdict(list)
        for log in logs:
            cases[log.case_id].append(log)

        vals_list = []
        for case_id, events in cases.items():
            start_t = events[0].timestamp
            end_t = events[-1].timestamp
            total_h = max(0.0, (end_t - start_t).total_seconds() / 3600.0)
            activities = [e.activity for e in events]
            has_rework = len(activities) != len(set(activities))
            vals_list.append({
                'case_id': case_id,
                'variant': events[0].variant or 'Unknown',
                'event_count': len(events),
                'start_time': start_t,
                'end_time': end_t,
                'total_duration_hours': total_h,
                'has_rework': has_rework,
                'sla_status': 'breached' if total_h > 72.0 else 'on_time',
            })
        if vals_list:
            self.create(vals_list)


class PmBottleneck(models.Model):
    _name = 'pm.bottleneck'
    _description = 'Process Mining Bottlenecks'
    _order = 'total_impact_hours desc'

    transition = fields.Char(string='Transition (From → To)', required=True)
    case_count = fields.Integer(string='Frequency (Cases)')
    median_hours = fields.Float(string='Median Wait (h)', digits=(12, 2))
    p90_hours = fields.Float(string='P90 Wait (h)', digits=(12, 2))
    total_impact_hours = fields.Float(string='Total Impact (Cases × Median)', digits=(12, 1))
    top_resource = fields.Char(string='Top Resource / Dept')

    def action_recompute_bottlenecks(self):
        self.search([]).unlink()
        logs = self.env['pm.event.log'].search([], order='case_id asc, timestamp asc')
        cases = defaultdict(list)
        for log in logs:
            cases[log.case_id].append(log)

        trans_durs = defaultdict(list)
        trans_res = defaultdict(list)
        for case_id, events in cases.items():
            for i in range(len(events) - 1):
                src = events[i].activity
                dst = events[i + 1].activity
                dur = max(0.0, (events[i + 1].timestamp - events[i].timestamp).total_seconds() / 3600.0)
                key = f"{src} → {dst}"
                trans_durs[key].append(dur)
                trans_res[key].append(events[i + 1].resource or 'Unknown')

        vals_list = []
        for trans, durs in trans_durs.items():
            sorted_d = sorted(durs)
            p90_idx = int(0.9 * (len(sorted_d) - 1))
            med_h = median(durs)
            freq = len(durs)
            top_res = max(set(trans_res[trans]), key=trans_res[trans].count)
            vals_list.append({
                'transition': trans,
                'case_count': freq,
                'median_hours': med_h,
                'p90_hours': sorted_d[p90_idx],
                'total_impact_hours': freq * med_h,
                'top_resource': top_res,
            })
        if vals_list:
            self.create(vals_list)
            