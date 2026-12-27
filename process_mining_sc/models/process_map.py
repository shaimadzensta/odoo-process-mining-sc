from collections import defaultdict
from statistics import mean, median
from odoo import fields, models


class PmProcessMap(models.Model):
    _name = 'pm.process.map'
    _description = 'Process Mining DFG Map & Dashboard'

    name = fields.Char(string='Map Title', default='Supply Chain Process Map', required=True)
    mode = fields.Selection([
        ('frequency', 'Frequency'),
        ('duration', 'Median Duration (Hours)'),
    ], string='Display Mode', default='duration', required=True)
    variant_filter = fields.Selection([
        ('All Variants', 'All Variants'),
        ('Standard Order-to-Cash', 'Standard Order-to-Cash'),
        ('Make-to-Order (MRP)', 'Make-to-Order (MRP)'),
        ('Stockout -> Purchase -> Deliver', 'Stockout -> Purchase -> Deliver'),
    ], string='Process Variant', default='All Variants', required=True)
    sla_threshold_hours = fields.Float(string='Bottleneck Threshold (h)', default=30.0)
    sla_case_hours = fields.Float(string='Case SLA Limit (h)', default=72.0)
    path_coverage = fields.Integer(string='Show Top Paths (%)', default=100)
    date_from = fields.Datetime(string='Date From')
    date_to = fields.Datetime(string='Date To')

    # Computed KPIs
    total_cases = fields.Integer(string='Total Cases', readonly=True)
    total_events = fields.Integer(string='Total Events', readonly=True)
    avg_case_duration = fields.Float(string='Avg Cycle Time (h)', digits=(12, 1), readonly=True)
    median_case_duration = fields.Float(string='Median Cycle Time (h)', digits=(12, 1), readonly=True)
    conformance_rate = fields.Float(string='Conformance (%)', digits=(5, 1), readonly=True)
    sla_breach_rate = fields.Float(string='SLA Breached (%)', digits=(5, 1), readonly=True)
    rework_rate = fields.Float(string='Rework Rate (%)', digits=(5, 1), readonly=True)

    # HTML Panels
    kpi_html = fields.Html(string='KPI Cards', sanitize=False, readonly=True)
    map_html = fields.Html(string='Process Map', sanitize=False, readonly=True)
    conformance_html = fields.Html(string='Conformance', sanitize=False, readonly=True)
    recommendations_html = fields.Html(string='AI Diagnostic Agent', sanitize=False, readonly=True)

    def action_refresh_map(self):
        self.ensure_one()
        domain = []
        if self.date_from:
            domain.append(('timestamp', '>=', self.date_from))
        if self.date_to:
            domain.append(('timestamp', '<=', self.date_to))
        if self.variant_filter and self.variant_filter != 'All Variants':
            domain.append(('variant', '=', self.variant_filter))

        logs = self.env['pm.event.log'].search(domain, order='case_id asc, timestamp asc')
        cases = defaultdict(list)
        for log in logs:
            cases[log.case_id].append(log)

        total_cases = len(cases)
        total_events = len(logs)
        self.total_cases = total_cases
        self.total_events = total_events

        if total_cases == 0:
            self.map_html = "<p style='padding:16px;color:#666;'>No events match the current filter.</p>"
            self.kpi_html = ""
            self.conformance_html = ""
            self.recommendations_html = ""
            return

        # Standard reference flow for conformance checking
        reference_flow = [
            'Quotation Created',
            'Sales Order Confirmed',
            'Delivery Validated',
            'Invoice Posted',
        ]

        durations = []
        conformant_count = 0
        breached_count = 0
        rework_count = 0
        open_cases = 0
        closed_cases = 0
        deviations = defaultdict(int)
        variant_stats = defaultdict(list)

        edge_durs = defaultdict(list)
        node_counts = defaultdict(int)
        node_cases = defaultdict(set)

        for case_id, events in cases.items():
            acts = [e.activity for e in events]
            dur_h = max(0.0, (events[-1].timestamp - events[0].timestamp).total_seconds() / 3600.0)
            durations.append(dur_h)
            variant = events[0].variant or 'Unknown'
            variant_stats[variant].append(dur_h)

            if 'Invoice Posted' in acts:
                closed_cases += 1
            else:
                open_cases += 1

            if dur_h > self.sla_case_hours:
                breached_count += 1
            if len(acts) != len(set(acts)):
                rework_count += 1

            if acts == reference_flow:
                conformant_count += 1
            else:
                if 'Invoice Posted' not in acts:
                    deviations['Incomplete / Open Case'] += 1
                elif 'Manufacturing Order Created' in acts:
                    deviations['Extra Steps: Make-to-Order (MRP)'] += 1
                elif 'RFQ / Purchase Order Sent' in acts:
                    deviations['Extra Steps: Stockout / Purchasing'] += 1
                else:
                    deviations['Sequence / Other Deviation'] += 1

            for a in acts:
                node_counts[a] += 1
                node_cases[a].add(case_id)

            for i in range(len(events) - 1):
                src, dst = events[i].activity, events[i + 1].activity
                d = max(0.0, (events[i + 1].timestamp - events[i].timestamp).total_seconds() / 3600.0)
                edge_durs[(src, dst)].append(d)

        avg_dur = mean(durations)
        med_dur = median(durations)
        conf_rate = (conformant_count / total_cases) * 100.0
        breach_rate = (breached_count / total_cases) * 100.0
        rew_rate = (rework_count / total_cases) * 100.0

        self.avg_case_duration = avg_dur
        self.median_case_duration = med_dur
        self.conformance_rate = conf_rate
        self.sla_breach_rate = breach_rate
        self.rework_rate = rew_rate

        # 1. KPI Cards HTML (3x2 grid)
        self.kpi_html = f"""
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:8px 0 16px 0;font-family:sans-serif;">
            <div style="border:1px solid #d9dce1;border-radius:8px;padding:14px 16px;background:#fff;">
                <div style="font-size:12px;color:#6c757d;">Cases</div>
                <div style="font-size:22px;font-weight:700;color:#212529;margin:4px 0;">{total_cases}</div>
                <div style="font-size:11px;color:#6c757d;">{open_cases} open · {closed_cases} closed</div>
            </div>
            <div style="border:1px solid #d9dce1;border-radius:8px;padding:14px 16px;background:#fff;">
                <div style="font-size:12px;color:#6c757d;">Median throughput</div>
                <div style="font-size:22px;font-weight:700;color:#212529;margin:4px 0;">{med_dur:.1f} h</div>
                <div style="font-size:11px;color:#6c757d;">{med_dur/24:.1f} days avg</div>
            </div>
            <div style="border:1px solid #d9dce1;border-radius:8px;padding:14px 16px;background:#fff;">
                <div style="font-size:12px;color:#6c757d;">Average throughput</div>
                <div style="font-size:22px;font-weight:700;color:#212529;margin:4px 0;">{avg_dur:.1f} h</div>
                <div style="font-size:11px;color:#6c757d;">all cases</div>
            </div>
            <div style="border:1px solid #d9dce1;border-radius:8px;padding:14px 16px;background:#fff;">
                <div style="font-size:12px;color:#6c757d;">Conformant</div>
                <div style="font-size:22px;font-weight:700;color:{'#198754' if conf_rate >= 70 else '#e67e22'};margin:4px 0;">{conf_rate:.1f} %</div>
                <div style="font-size:11px;color:#6c757d;">follow Standard Order-to-Cash</div>
            </div>
            <div style="border:1px solid #d9dce1;border-radius:8px;padding:14px 16px;background:#fff;">
                <div style="font-size:12px;color:#6c757d;">SLA breached</div>
                <div style="font-size:22px;font-weight:700;color:#dc3545;margin:4px 0;">{breach_rate:.1f} %</div>
                <div style="font-size:11px;color:#6c757d;">cases &gt; {self.sla_case_hours:.0f}h</div>
            </div>
            <div style="border:1px solid #d9dce1;border-radius:8px;padding:14px 16px;background:#fff;">
                <div style="font-size:12px;color:#6c757d;">Rework rate</div>
                <div style="font-size:22px;font-weight:700;color:{'#dc3545' if rew_rate > 0 else '#198754'};margin:4px 0;">{rew_rate:.1f} %</div>
                <div style="font-size:11px;color:#6c757d;">cases with a repeated step</div>
            </div>
        </div>
        """

        # 2. Filter edges by Top % Paths slider
        sorted_edges = sorted(edge_durs.items(), key=lambda x: len(x[1]), reverse=True)
        pct = max(10, min(100, self.path_coverage or 100))
        keep_n = max(1, round(len(sorted_edges) * (pct / 100.0)))
        visible_edges = dict(sorted_edges[:keep_n])

        # Fixed layout coordinates for clean top-to-bottom SVG
        pos = {
            'Quotation Created': (360, 50),
            'Sales Order Confirmed': (360, 150),
            'Manufacturing Order Created': (120, 260),
            'Production Completed': (120, 360),
            'RFQ / Purchase Order Sent': (600, 260),
            'Goods Received': (600, 360),
            'Delivery Validated': (360, 470),
            'Invoice Posted': (360, 570),
        }

        def edge_color(med_h):
            if med_h < 12.0:
                return '#198754'
            elif med_h <= self.sla_threshold_hours:
                return '#e67e22'
            return '#dc3545'

        svg_edges = []
        for (src, dst), durs in visible_edges.items():
            if src not in pos or dst not in pos:
                continue
            x1, y1 = pos[src]
            x2, y2 = pos[dst]
            med_h = median(durs)
            cnt = len(durs)
            col = edge_color(med_h)
            width = min(6.0, 1.5 + cnt * 0.15)
            label = f"{cnt}x ({med_h:.1f}h)" if self.mode == 'duration' else f"{cnt}x"
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            svg_edges.append(f"""
                <line x1="{x1}" y1="{y1+22}" x2="{x2}" y2="{y2-22}"
                      stroke="{col}" stroke-width="{width:.1f}" marker-end="url(#arr)"/>
                <rect x="{mx-38}" y="{my-10}" width="76" height="20" rx="4"
                      fill="#fff" stroke="{col}" stroke-width="1"/>
                <text x="{mx}" y="{my+4}" font-size="10" text-anchor="middle" fill="{col}" font-weight="600">{label}</text>
            """)

        svg_nodes = []
        for act, (x, y) in pos.items():
            if act not in node_counts:
                continue
            c = node_counts[act]
            cc = len(node_cases[act])
            svg_nodes.append(f"""
                <rect x="{x-95}" y="{y-22}" width="190" height="44" rx="6"
                      fill="#ffffff" stroke="#0d9488" stroke-width="1.8"/>
                <text x="{x}" y="{y-3}" font-size="11" font-weight="700" text-anchor="middle" fill="#1e293b">{act}</text>
                <text x="{x}" y="{y+13}" font-size="9.5" text-anchor="middle" fill="#64748b">{c}× · {cc} cases</text>
            """)

        self.map_html = f"""
        <div style="border:1px solid #d9dce1;border-radius:8px;padding:12px;background:#fff;">
            <div style="font-size:12px;color:#495057;margin-bottom:8px;display:flex;justify-content:space-between;">
                <span><strong>Legend:</strong> <span style="color:#198754;">● Fast (&lt;12h)</span> | <span style="color:#e67e22;">● Moderate (12–{self.sla_threshold_hours:.0f}h)</span> | <span style="color:#dc3545;">● Bottleneck (&gt;{self.sla_threshold_hours:.0f}h)</span></span>
                <span>Showing <strong>{pct}%</strong> top paths (<strong>{keep_n}/{len(sorted_edges)}</strong>)</span>
            </div>
            <svg viewBox="0 0 720 630" style="width:100%;max-height:560px;display:block;margin:auto;">
                <defs>
                    <marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
                        <path d="M0,0 L0,6 L7,3 z" fill="#64748b"/>
                    </marker>
                </defs>
                {''.join(svg_edges)}
                {''.join(svg_nodes)}
            </svg>
        </div>
        """

        # 3. Conformance HTML
        dev_rows = ''.join(
            f"<tr><td style='padding:8px;border-bottom:1px solid #eee;'>{k}</td>"
            f"<td style='padding:8px;border-bottom:1px solid #eee;text-align:right;font-weight:600;'>{v}</td>"
            f"<td style='padding:8px;border-bottom:1px solid #eee;text-align:right;'>{(v/total_cases)*100:.1f}%</td></tr>"
            for k, v in deviations.items()
        )
        self.conformance_html = f"""
        <div style="padding:12px;font-family:sans-serif;">
            <h4 style="margin:0 0 8px 0;">Conformance vs. Reference Flow (Standard Order-to-Cash)</h4>
            <p style="color:#555;font-size:12px;margin:0 0 12px 0;">Reference: Quotation Created → Sales Order Confirmed → Delivery Validated → Invoice Posted</p>
            <table style="width:100%;border-collapse:collapse;font-size:13px;">
                <thead><tr style="background:#f8f9fa;">
                    <th style="text-align:left;padding:8px;border-bottom:2px solid #dee2e6;">Deviation Category</th>
                    <th style="text-align:right;padding:8px;border-bottom:2px solid #dee2e6;">Cases</th>
                    <th style="text-align:right;padding:8px;border-bottom:2px solid #dee2e6;">% of Total</th>
                </tr></thead>
                <tbody>
                    <tr>
                        <td style="padding:8px;border-bottom:1px solid #eee;color:#198754;font-weight:600;">Conformant (Happy Path)</td>
                        <td style="padding:8px;border-bottom:1px solid #eee;text-align:right;font-weight:600;">{conformant_count}</td>
                        <td style="padding:8px;border-bottom:1px solid #eee;text-align:right;">{conf_rate:.1f}%</td>
                    </tr>
                    {dev_rows}
                </tbody>
            </table>
        </div>
        """

        # 4. Rule-Based Diagnostic Agent ("AI Recommendations")
        top_edge, top_durs = max(edge_durs.items(), key=lambda x: len(x[1]) * median(x[1]))
        top_med = median(top_durs)
        top_impact = len(top_durs) * top_med
        self.recommendations_html = f"""
        <div style="padding:16px;background:#f8f9fa;border:1px solid #dee2e6;border-radius:8px;font-family:sans-serif;">
            <h4 style="margin:0 0 12px 0;color:#212529;">Diagnostic Agent Recommendations</h4>
            <ul style="line-height:1.7;font-size:13px;color:#333;margin:0;padding-left:18px;">
                <li><strong>Top Cumulative Bottleneck:</strong> <code>{top_edge[0]} → {top_edge[1]}</code> generates <strong>{top_impact:.1f} hours</strong> of total delay ({len(top_durs)} cases × {top_med:.1f}h median wait). Prioritizing this transition yields the highest overall lead-time reduction.</li>
                <li><strong>SLA Risk:</strong> <strong>{breached_count} of {total_cases} cases ({breach_rate:.1f}%)</strong> exceed the {self.sla_case_hours:.0f}h SLA target. Consider configuring automated SLA alert rules on Purchase/MRP transitions.</li>
                <li><strong>Conformance Gap:</strong> Only <strong>{conf_rate:.1f}%</strong> of orders follow the clean Standard Order-to-Cash path. Review safety stock policies and vendor SLAs to shift stockout/MRP orders back to direct fulfillment.</li>
            </ul>
        </div>
        """