# Supply Chain Process Mining for Odoo 20 (`process_mining_sc`)

An academic-grade Process Mining module for **Odoo 20 Community Edition** designed to capture, visualize, and analyze end-to-end Supply Chain Order-to-Cash workflows (inspired by Celonis and Apromore).

## Features
- **Automated Live Event Capture (`models/odoo_hooks.py`):** Hooks into `sale.order`, `stock.picking`, and `account.move` to log real-time events with step durations.
- **Synthetic Demo Data Generator (`models/event_log.py`):** Generates realistic historical supply chain orders across three variants:
  - *Standard Order-to-Cash*
  - *Make-to-Order (MRP)*
  - *Stockout -> Purchase -> Deliver*
- **Interactive DFG Process Map & Dashboard (`models/process_map.py`):**
  - 3×2 KPI card grid (Cases, Median/Average Throughput, Conformance %, SLA Breach %, Rework Rate %).
  - Color-coded SVG Directly-Follows Graph (green `<12h`, orange `12–30h`, red `>30h`).
  - Dynamic filters: **Display Mode** (Frequency / Median Duration), **Show Top Paths (%)**, **Process Variant**, **SLA Thresholds**, and **Date Range**.
- **Conformance Checking & AI Diagnostic Agent:** Compares executed cases against the Standard Order-to-Cash reference flow and generates explainable improvement recommendations.
- **Case Explorer & Bottleneck Analysis (`models/analytics.py`):** Tracks per-case cycle times, SLA breach flags (`>72h`), rework detection, and cumulative transition impact (`Cases × Median Wait Time`).
- **BPMN 2.0 Reference Model:** Included in `docs/supply_chain_process.bpmn` (with exported PNG/SVG visuals).
## BPMN 2.0 Reference Model
![Supply Chain Process Mining BPMN 2.0](bpmn.png)

## Prerequisites
- **Odoo 20 Community Edition**
- Installed Odoo apps: `base`, `sale`, `stock`, `purchase`, `mrp`, `account`

## Setup Instructions
1. Copy the `process_mining_sc` folder into your custom addons directory.
2. Ensure your `odoo.conf` includes that folder in `addons_path`.
3. Restart the Odoo server.
4. Activate **Developer Mode**, go to **Apps → Update Apps List**, search for **Supply Chain Process Mining**, and click **Install**.
5. Configure model access rights (**Settings → Technical → Security → Access Rights**) with full CRUD permissions for:
   - `pm.event.log`
   - `pm.process.map`
   - `pm.case.summary`
   - `pm.bottleneck`

## Quick Start
1. Open **Process Mining → Event Logs** and click **Generate Demo Data** (generates 100 synthetic cases).
2. Open **Process Mining → Process Map**, select your map record, and click **Refresh Dashboard & Map**.
3. Open **Case Explorer** → **Recompute Cases** and **Bottlenecks** → **Analyze Bottlenecks**.
4. Create and confirm a real quotation in **Sales** to verify live event logging alongside demo data.
