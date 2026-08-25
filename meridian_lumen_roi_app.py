"""
Meridian Life x Lumen AI - agentic lead nurturing vs. a manual calling floor.

An interactive monthly ROI model, built as a single self-contained Streamlit
page. Streamlit is the only import; the charts and layout are plain HTML/CSS
so the page keeps a consistent navy/white finish and needs nothing else.

    pip install -r requirements.txt
    streamlit run meridian_lumen_roi_app.py

State 1 is costed on agent salaries alone. State 2 is costed on what Meridian
actually pays Lumen - a per-lead ingestion fee, a success fee on conversions,
and a one-time setup fee. Lumen's own delivery costs (inference, enrichment,
messaging, voice) sit behind the per-lead fee and are not Meridian's expense.
"""

import math

import streamlit as st

# ──────────────────────────────────────────────────────────────────────
#  Fixed inputs - agreed with Meridian, not adjustable on this page
# ──────────────────────────────────────────────────────────────────────
F = {
    "leads": 90_000,          # leads entering the pool each month
    "dials_day": 150,         # dials per agent per day
    "answered_day": 60,       # of those, the ones actually answered
    "call_min": 3,            # average duration of an answered call
    "manual_rate": 0.018,     # conversion rate on an answered call
    "agent_cost": 45_000,     # fully loaded, per agent per month
    "platform_fee": 25,       # per lead ingested, charged on all 90,000
    "success_rate": 0.10,     # of first-year premium, per conversion
    "setup": 500_000,         # one-time, at go-live
    "shift_min": 480,         # an 8-hour shift, for the occupancy check
}

FIXED_STRIP = [
    ("Leads entering the pool", "90,000 / month"),
    ("Dials per agent per day", "150"),
    ("Connected per agent per day", "60  of 150  (40%)"),
    ("Average answered call", "3 minutes"),
    ("Conversion per connected call", "1.8%"),
    ("Fully loaded cost per agent", "₹45,000 / month"),
    ("Platform fee, every lead ingested", "₹25 × 90,000"),
    ("Success fee per conversion", "10% of premium"),
    ("Setup fee, one time", "₹5,00,000"),
]

# ──────────────────────────────────────────────────────────────────────
#  Adjustable assumptions
# ──────────────────────────────────────────────────────────────────────
SLIDERS = [
    dict(group="Manual calling floor", id="team",
         label="Current calling team size",
         min=10, max=30, step=1, default=20, kind="agents", fmt="%d agents",
         note="Agents on the phones today. Each dials 150 a day, and every "
              "lead in the pool is dialled once."),
    dict(group="Manual calling floor", id="days",
         label="Working days per month",
         min=20, max=26, step=1, default=22, kind="days", fmt="%d days",
         note="Turns the daily dial and answer rates into a monthly figure. "
              "22 is the usual assumption."),
    dict(group="Agentic funnel", id="contactable",
         label="Contactable, compliant share of the lead pool",
         min=50, max=95, step=1, default=75, kind="pct", fmt="%d%%",
         note="Of the 90,000 leads arriving each month, the share Meridian is "
              "permitted and able to reach."),
    dict(group="Agentic funnel", id="nurture_rate",
         label="Share of contactable leads we enrich and nurture",
         min=10, max=100, step=1, default=30, kind="pct", fmt="%d%%",
         note="The ₹25 fee is paid on all 90,000 either way, so every lead left "
              "un-nurtured is a fee already spent."),
    dict(group="Agentic funnel", id="lift",
         label="Conversion rate on nurtured leads",
         min=1.8, max=15.0, step=0.2, default=4.0, kind="pct1", fmt="%.1f%%",
         note="1.8% is today's manual rate on a connected call — anything above "
              "it is the lift nurturing delivers."),
    dict(group="Economics", id="premium",
         label="First-year premium per policy",
         min=15_000, max=40_000, step=500, default=20_000, kind="inr",
         fmt="₹%d",
         note="Drives Meridian's margin, and also the 10% success fee paid to "
              "Lumen on each conversion."),
    dict(group="Economics", id="margin",
         label="Meridian's profit on first-year premium",
         min=10, max=30, step=1, default=20, kind="pct", fmt="%d%%",
         note="Share of premium Meridian keeps. The 10% success fee comes out "
              "of this, so only the gap above 10% pays for the platform fee."),
    dict(group="Rollout", id="ramp",
         label="Ramp to full lead volume",
         min=1, max=6, step=1, default=3, kind="months", fmt="%d months",
         note="Months taken to move the whole 90,000-lead pool onto the "
              "platform. The ₹5,00,000 setup fee lands in month 1."),
]

# ──────────────────────────────────────────────────────────────────────
#  Number formatting - Indian grouping (lakh / crore)
# ──────────────────────────────────────────────────────────────────────
RS = "₹"
MINUS = "−"


def _group(n):
    """1234567 -> '12,34,567'"""
    s = str(int(abs(n) + 0.5))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


def inr(n):
    return (MINUS if n < 0 else "") + RS + _group(n)


def inr_signed(n):
    return ("+" if n >= 0 else MINUS) + RS + _group(n)


def inr_short(n):
    a, sign = abs(n), (MINUS if n < 0 else "")
    if a >= 1e7:
        return "%s%s%.2f Cr" % (sign, RS, a / 1e7)
    if a >= 1e5:
        return "%s%s%.2f L" % (sign, RS, a / 1e5)
    return sign + RS + _group(a)


def num(n, d=0):
    if d:
        tenths = int(abs(n) * 10 + 0.5)
        return "%s%s.%d" % (MINUS if n < 0 else "",
                            _group(tenths // 10), tenths % 10)
    return (MINUS if n < 0 else "") + _group(n)


def pct(n, d=1):
    return ("%s%." + str(d) + "f%%") % (MINUS if n < 0 else "", abs(n))


def readout(kind, v):
    if kind == "pct":
        return "%d%%" % v
    if kind == "pct1":
        return "%.1f%%" % v
    if kind == "inr":
        return inr(v)
    if kind == "agents":
        return "%d agents" % v
    if kind == "days":
        return "%d days" % v
    if kind == "months":
        return "%d mo" % v
    return str(v)


def html(s):
    """Collapse a multi-line HTML string so Streamlit's markdown leaves it alone."""
    return "".join(line.strip() for line in s.strip().splitlines())


# ──────────────────────────────────────────────────────────────────────
#  The model
# ──────────────────────────────────────────────────────────────────────
def compute(S):
    m = {}
    premium, margin, days = S["premium"], S["margin"] / 100.0, S["days"]

    # ── State 1: the manual calling floor ─────────────────────────────
    # A lead counts as reached once it has been dialled, and each lead is
    # dialled once, so the floor's dials are capped at the size of the pool.
    # Conversions are taken on calls attempted, not on the ones answered.
    m["answer_rate"] = F["answered_day"] / F["dials_day"]
    m["dials_pa"] = F["dials_day"] * days          # per agent, per month
    m["ans_pa"] = F["answered_day"] * days
    m["talk_min"] = F["answered_day"] * F["call_min"]
    m["occupancy"] = m["talk_min"] / F["shift_min"] * 100.0

    m["capacity"] = S["team"] * m["dials_pa"]      # dials the floor could place
    m["dials"] = min(m["capacity"], F["leads"])    # one attempt per lead
    m["spare"] = m["capacity"] - m["dials"]        # capacity with no leads left
    m["connected"] = m["dials"] * m["answer_rate"]  # the calls that are answered
    m["cur_conv"] = m["connected"] * F["manual_rate"]
    m["cur_cost"] = S["team"] * F["agent_cost"]
    m["cur_cpc"] = m["cur_cost"] / m["cur_conv"] if m["cur_conv"] else None
    m["cur_contrib"] = m["cur_conv"] * premium * margin
    m["cur_net"] = m["cur_contrib"] - m["cur_cost"]
    # 1.8% of connected calls is the same as this much of every dial placed
    m["rate_on_dials"] = F["manual_rate"] * m["answer_rate"] * 100.0

    # Breakeven: one agent's conversions must cover one agent's salary.
    per_agent = m["ans_pa"] * premium * margin
    m["cur_be"] = F["agent_cost"] / per_agent * 100.0 if per_agent else None

    # ── State 1 covering the whole pool: every lead dialled once ──────
    def floor(dials):
        hc = int(math.ceil(dials / m["dials_pa"]))
        connected = dials * m["answer_rate"]
        conv = connected * F["manual_rate"]
        cost = hc * F["agent_cost"]
        return dict(hc=hc, cost=cost, contacted=dials, connected=connected,
                    conv=conv, cpc=cost / conv if conv else None,
                    net=conv * premium * margin - cost)

    m["cover_today"] = dict(hc=S["team"], cost=m["cur_cost"],
                            contacted=m["dials"], connected=m["connected"],
                            conv=m["cur_conv"], cpc=m["cur_cpc"], net=m["cur_net"])
    m["cover_all"] = floor(F["leads"])

    # ── State 2: what Meridian pays Lumen ─────────────────────────────
    m["contactable"] = F["leads"] * (S["contactable"] / 100.0)
    m["nurtured"] = m["contactable"] * (S["nurture_rate"] / 100.0)
    m["ag_conv"] = m["nurtured"] * (S["lift"] / 100.0)

    m["fee_platform"] = F["leads"] * F["platform_fee"]
    m["success_fee"] = m["ag_conv"] * F["success_rate"] * premium
    m["ag_cost"] = m["fee_platform"] + m["success_fee"]      # steady state
    m["ag_cpc"] = m["ag_cost"] / m["ag_conv"] if m["ag_conv"] else None
    m["ag_contrib"] = m["ag_conv"] * premium * margin
    m["ag_net"] = m["ag_contrib"] - m["ag_cost"]

    # Each conversion leaves Meridian premium x (margin - 10%) after the
    # success fee. That spread has to cover the ₹22,50,000 ingestion fee.
    m["spread"] = premium * (margin - F["success_rate"])
    if m["spread"] > 0:
        m["ag_be_conv"] = m["fee_platform"] / m["spread"]
        m["ag_be"] = (m["ag_be_conv"] / m["nurtured"] * 100.0
                      if m["nurtured"] else None)
    else:
        m["ag_be_conv"] = m["ag_be"] = None      # margin never clears the fee
    m["ag_cpc_floor"] = F["success_rate"] * premium

    # ── State 2 ramp, month by month ──────────────────────────────────
    R = S["ramp"]
    rows, tot_cost, tot_conv = [], 0.0, 0.0
    for i in range(1, R + 1):
        live = F["leads"] * i / R
        nurtured = live * (S["contactable"] / 100.0) * (S["nurture_rate"] / 100.0)
        conv = nurtured * (S["lift"] / 100.0)
        fee = live * F["platform_fee"]
        sf = conv * F["success_rate"] * premium
        setup = F["setup"] if i == 1 else 0
        cost = fee + sf + setup
        rows.append(dict(month=i, live=live, fee=fee, sf=sf, setup=setup,
                         cost=cost, conv=conv,
                         cpc=cost / conv if conv else None,
                         net=conv * premium * margin - cost))
        tot_cost += cost
        tot_conv += conv
    m["ramp_rows"] = rows
    m["ramp_cost"] = tot_cost
    m["ramp_conv"] = tot_conv
    m["ramp_cpc"] = tot_cost / tot_conv if tot_conv else None

    # ── Comparison, at steady state ───────────────────────────────────
    m["inc_conv"] = m["ag_conv"] - m["cur_conv"]
    m["impact"] = m["ag_net"] - m["cur_net"]
    m["roi"] = (m["ag_net"] / m["ag_cost"] * 100.0) if m["ag_cost"] else 0.0
    m["pays_back"] = m["impact"] > 0
    m["payback_months"] = F["setup"] / m["impact"] if m["pays_back"] else None
    return m


# ──────────────────────────────────────────────────────────────────────
#  Page setup and house style
# ──────────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Meridian Nurture ROI Model",
                   page_icon="📊", layout="wide",
                   initial_sidebar_state="expanded")

CSS = """
<style>
:root{
  --navy:#0F2740; --navy-deep:#0A1C2E;
  --ground:#FFFFFF; --panel:#F4F7FA; --panel-2:#EAF0F6;
  --line:#DBE3EC; --line-strong:#C3D0DE;
  --ink:#0F2740; --ink-2:#3B5068; --muted:#5C7085;
  --on-navy:#FFFFFF; --on-navy-muted:#9FB4CB; --on-navy-line:#2A4560;
  --series-a:#2E6DA4; --series-b:#C77F1A;
  --pos:#12805C; --neg:#B02A24;
  --pos-on-navy:#7FE3BE; --neg-on-navy:#FF9E96;
  --pos-band:#0E4A38; --neg-band:#3D1512;
  --serif:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,"Times New Roman",serif;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  --mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace;
}

/* ── hold the page to a light, printed-report look ───────────────── */
[data-testid="stAppViewContainer"]{background:var(--panel) !important;}
[data-testid="stHeader"]{background:transparent !important;}
[data-testid="stToolbar"]{right:8px;}
[data-testid="stAppDeployButton"]{display:none !important;}
[data-testid="stDecoration"]{display:none;}
footer, #MainMenu{visibility:hidden;}
.block-container, [data-testid="stMainBlockContainer"]{
  padding:1.1rem 2rem 3rem !important; max-width:1360px !important;
}
html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"]{
  font-family:var(--sans); color:var(--ink);
}
[data-testid="stSidebar"]{background:var(--ground) !important; border-right:1px solid var(--line);}
[data-testid="stSidebar"] > div:first-child{padding-top:1.2rem;}
[data-testid="stSidebarUserContent"]{padding-top:0.6rem;}
[data-testid="stVerticalBlock"]{gap:0.55rem;}

/* ── masthead ────────────────────────────────────────────────────── */
.masthead{background:var(--navy); color:var(--on-navy); border-bottom:3px solid var(--series-b);
  border-radius:3px 3px 0 0; padding:24px 28px 22px;}
.eyebrow{font-size:11px; letter-spacing:.14em; text-transform:uppercase;
  color:var(--on-navy-muted); font-weight:600; margin:0 0 8px;}
.masthead .title{font-family:var(--serif); font-weight:600; font-size:30px; line-height:1.15;
  margin:0 0 8px; letter-spacing:-.01em; color:var(--on-navy);}
.masthead p.lede{margin:0; max-width:80ch; color:var(--on-navy-muted); font-size:14px;}

/* ── fixed reference strip ───────────────────────────────────────── */
.fixedbar{background:var(--navy-deep); color:var(--on-navy); padding:16px 28px 18px;
  border-radius:0 0 3px 3px; margin-bottom:22px;}
.fixedbar .bar-title{font-size:11px; letter-spacing:.14em; text-transform:uppercase;
  color:var(--on-navy-muted); font-weight:600; margin:0 0 12px;}
.fixed-grid{display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:1px;}
.fixed-item{background:var(--navy-deep); padding:9px 12px 10px; box-shadow:0 0 0 1px var(--on-navy-line);}
.fixed-item .k{display:block; font-size:11.5px; color:var(--on-navy-muted); line-height:1.35; margin-bottom:3px;}
.fixed-item .v{display:block; font-family:var(--mono); font-size:14px; font-weight:600;
  letter-spacing:-.02em; font-variant-numeric:tabular-nums; color:var(--on-navy);}

/* ── cards ───────────────────────────────────────────────────────── */
.card{background:var(--ground); border:1px solid var(--line); border-radius:3px; margin-bottom:20px;}
.card .card-title{font-size:11px; letter-spacing:.14em; text-transform:uppercase; color:var(--muted);
  font-weight:700; margin:0; padding:14px 20px 13px; border-bottom:1px solid var(--line);}
.card .card-note{padding:11px 20px 14px; font-size:12px; color:var(--muted); line-height:1.5;
  border-top:1px solid var(--panel-2);}

/* ── headline band ───────────────────────────────────────────────── */
.headline{border-radius:3px; padding:20px 24px 22px; margin-bottom:18px; color:var(--on-navy);}
.headline.pos{background:var(--pos-band); border:1px solid #17694F;}
.headline.neg{background:var(--neg-band); border:1px solid #6B2620;}
.headline .eyebrow{margin-bottom:6px;}
.headline .big{font-family:var(--mono); font-size:44px; font-weight:700; letter-spacing:-.03em;
  line-height:1.05; font-variant-numeric:tabular-nums; display:block; margin-bottom:2px;}
.headline.pos .big{color:var(--pos-on-navy);}
.headline.neg .big{color:var(--neg-on-navy);}
.headline .sub{font-size:13.5px; color:var(--on-navy-muted);}
.payback{margin-top:16px; padding-top:14px; border-top:1px solid rgba(255,255,255,.16);
  font-size:15px; line-height:1.45;}
.payback .months{font-family:var(--mono); font-variant-numeric:tabular-nums;}

/* ── kpi tiles ───────────────────────────────────────────────────── */
.kpis{display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:1px;
  background:var(--line); border:1px solid var(--line); border-radius:3px; overflow:hidden; margin-bottom:20px;}
.kpi{background:var(--ground); padding:15px 18px 16px;}
.kpi .k{display:block; font-size:11.5px; color:var(--muted); line-height:1.35; margin-bottom:6px; min-height:31px;}
.kpi .v{display:block; font-family:var(--mono); font-size:24px; font-weight:700; letter-spacing:-.025em;
  font-variant-numeric:tabular-nums; line-height:1.1; color:var(--ink);}
.kpi .sub{display:block; font-size:11.5px; color:var(--muted); margin-top:5px;}
.kpi .v.pos{color:var(--pos);} .kpi .v.neg{color:var(--neg);}
.kpi.tint-a{box-shadow:inset 3px 0 0 var(--series-a);}
.kpi.tint-b{box-shadow:inset 3px 0 0 var(--series-b);}

/* ── bar charts ──────────────────────────────────────────────────── */
.chart-head{display:flex; align-items:baseline; justify-content:space-between; gap:12px;
  padding:14px 20px 13px; border-bottom:1px solid var(--line);}
.chart-head .chart-title{font-size:11px; letter-spacing:.14em; text-transform:uppercase;
  color:var(--muted); font-weight:700; margin:0;}
.legend{display:flex; gap:14px; font-size:11.5px; color:var(--muted);}
.legend .item{display:flex; align-items:center; gap:6px;}
.sw{width:9px; height:9px; border-radius:1px; display:inline-block;}
.bars{display:flex; gap:34px; padding:26px 30px 0; align-items:flex-end;}
.bar-col{flex:1; min-width:0;}
.bar-track{position:relative; height:200px; border-bottom:1px solid var(--line-strong);
  background:repeating-linear-gradient(to top, transparent 0 39px, var(--panel-2) 39px 40px);}
.bar-fill{position:absolute; bottom:0; left:14%; right:14%; border-radius:2px 2px 0 0;}
.bar-val{position:absolute; left:0; right:0; text-align:center; font-family:var(--mono);
  font-size:14px; font-weight:700; letter-spacing:-.02em; color:var(--ink); font-variant-numeric:tabular-nums;}
.bar-lab{padding:9px 0 0; text-align:center; font-size:12.5px; color:var(--ink-2);}
.chart-foot{padding:6px 30px 18px; font-size:12.5px; color:var(--muted); text-align:center;}
.chart-foot .delta{font-family:var(--mono); font-weight:700; letter-spacing:-.02em;}
.chart-foot .delta.pos{color:var(--pos);} .chart-foot .delta.neg{color:var(--neg);}

/* ── tables ──────────────────────────────────────────────────────── */
.state-tag{display:flex; align-items:center; gap:8px;}
table.ledger{width:100%; border-collapse:collapse; font-size:13.5px;}
table.ledger td, table.ledger th{padding:8px 20px; border-bottom:1px solid var(--panel-2); vertical-align:top;}
table.ledger th{font-size:10.5px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted);
  font-weight:700; text-align:left; border-bottom:1px solid var(--line); background:var(--panel);}
table.ledger td.num, table.ledger th.num{text-align:right; font-family:var(--mono);
  font-variant-numeric:tabular-nums; white-space:nowrap; letter-spacing:-.02em;}
table.ledger th.num{font-family:var(--sans); letter-spacing:.1em;}
table.ledger tr.grp td{background:var(--panel); font-size:10.5px; letter-spacing:.13em; text-transform:uppercase;
  color:var(--muted); font-weight:700; padding:7px 20px; border-bottom:1px solid var(--line);}
table.ledger tr.sum td{font-weight:700; border-top:1px solid var(--line-strong); border-bottom:1px solid var(--line-strong);}
table.ledger tr.net td{background:var(--panel); font-weight:700; font-size:14.5px;}
table.ledger tr.hi td{background:#FBF6EC;}
table.ledger td .qty{display:block; font-size:11.5px; color:var(--muted); margin-top:2px;}
/* the ramp and coverage tables carry many columns: tighten the gutters,
   give the row labels room, and never let the last column be clipped */
.table-wrap{overflow-x:auto;}
table.ledger.wide{font-size:13px;}
table.ledger.wide td, table.ledger.wide th{padding-left:13px; padding-right:13px;}
table.ledger.wide th:first-child, table.ledger.wide td:first-child{
  min-width:150px; padding-left:20px;}
table.ledger.wide th:last-child, table.ledger.wide td:last-child{padding-right:20px;}
table.ledger td.pos{color:var(--pos);} table.ledger td.neg{color:var(--neg);}
table.ledger td.big{font-size:15px; font-weight:700;}

/* ── footnote ────────────────────────────────────────────────────── */
.note-block{border-top:1px solid var(--line); padding-top:16px; color:var(--ink-2); font-size:13px; line-height:1.6;}
.note-block p{margin:0 0 10px; max-width:100ch;}
.note-block strong{color:var(--ink);}

/* ── sidebar controls ────────────────────────────────────────────── */
.side-head .eyebrow{color:var(--muted); margin-bottom:5px;}
.side-head .side-sub{font-size:12.5px; color:var(--muted); margin:0 0 4px; line-height:1.45;}
.side-group{font-family:var(--serif); font-size:15px; font-weight:600; color:var(--ink);
  margin:18px 0 2px; padding-top:14px; border-top:1px solid var(--line);}
.slider-head{display:flex; align-items:baseline; justify-content:space-between; gap:10px; margin:10px 0 -4px;}
.slider-head .lab{font-size:13px; line-height:1.35; color:var(--ink); font-weight:500;}
.slider-head .ro{font-family:var(--mono); font-size:13.5px; font-weight:700; color:var(--navy);
  background:var(--panel-2); border-radius:2px; padding:2px 7px; white-space:nowrap;
  font-variant-numeric:tabular-nums; letter-spacing:-.02em;}
.scale{display:flex; justify-content:space-between; font-size:11px; color:var(--muted);
  font-family:var(--mono); margin-top:-10px;}
p.note{font-size:11.5px; color:var(--muted); line-height:1.45; margin:5px 0 12px;}

/* ── streamlit widget restyling ──────────────────────────────────── */
[data-testid="stSidebar"] [data-testid="stSlider"]{padding:0 4px;}
/* our own min/max scale and readout chip replace Streamlit's ticks and bubble */
[data-testid="stTickBar"], [data-testid="stSliderTickBar"]{display:none !important;}
[data-testid="stSliderThumbValue"]{display:none !important;}
[data-testid="stSlider"] div:has(> [data-testid="stSliderThumbValue"]),
div[data-baseweb="slider"] [role="slider"]{
  background-color:var(--navy) !important; border-color:var(--navy) !important;
  box-shadow:0 0 0 1px var(--ground) !important;
}
[data-testid="stSlider"] div:has(> div > [data-testid="stSliderThumbValue"]) > div:first-child{
  background-image:linear-gradient(to right, var(--line-strong), var(--line-strong)) !important;
}
[data-testid="stSidebar"] .stButton button{
  font-size:11.5px; font-weight:600; letter-spacing:.03em; color:var(--ink-2);
  background:var(--panel); border:1px solid var(--line-strong); border-radius:2px;
}
[data-testid="stSidebar"] .stButton button:hover{background:var(--panel-2); color:var(--ink); border-color:var(--navy);}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  Sidebar - the assumptions the reader can move
# ──────────────────────────────────────────────────────────────────────
S = {}

with st.sidebar:
    st.markdown(html("""
        <div class="side-head">
        <p class="eyebrow">Assumptions you can move</p>
        <p class="side-sub">Everything else is fixed and shown across the top of the page. The page recalculates on every change.</p>
        </div>"""), unsafe_allow_html=True)

    if st.button("Reset to base case", use_container_width=True):
        for s in SLIDERS:
            st.session_state[s["id"]] = s["default"]

    seen_group = None
    for s in SLIDERS:
        if s["group"] != seen_group:
            seen_group = s["group"]
            st.markdown(html('<div class="side-group">%s</div>' % seen_group),
                        unsafe_allow_html=True)

        head = st.empty()                      # filled once the value is known
        value = st.slider(s["label"], min_value=s["min"], max_value=s["max"],
                          value=s["default"], step=s["step"], key=s["id"],
                          format=s["fmt"], label_visibility="collapsed")
        S[s["id"]] = value

        head.markdown(html(
            '<div class="slider-head"><span class="lab">%s</span>'
            '<span class="ro">%s</span></div>'
            % (s["label"], readout(s["kind"], value))), unsafe_allow_html=True)
        st.markdown(html(
            '<div class="scale"><span>%s</span><span>%s</span></div>'
            '<p class="note">%s</p>'
            % (readout(s["kind"], s["min"]), readout(s["kind"], s["max"]),
               s["note"])), unsafe_allow_html=True)

# The filled portion of each track is drawn here rather than left to
# Streamlit's theme colour, so the controls match the rest of the page.
TRACK = ('.st-key-%s [data-testid="stSlider"] '
         'div:has(> div > [data-testid="stSliderThumbValue"]) > div:first-child'
         '{background-image:linear-gradient(to right,var(--navy) 0%%,var(--navy) %.4f%%,'
         'var(--line-strong) %.4f%%,var(--line-strong) 100%%) !important;}')
st.markdown("<style>" + "".join(
    TRACK % (s["id"],
             100.0 * (S[s["id"]] - s["min"]) / (s["max"] - s["min"]),
             100.0 * (S[s["id"]] - s["min"]) / (s["max"] - s["min"]))
    for s in SLIDERS) + "</style>", unsafe_allow_html=True)

m = compute(S)
A, B = "var(--series-a)", "var(--series-b)"


# ──────────────────────────────────────────────────────────────────────
#  Masthead and the fixed reference strip
# ──────────────────────────────────────────────────────────────────────
st.markdown(html("""
    <div class="masthead">
    <p class="eyebrow">Meridian Life &middot; Lumen AI &middot; Business case</p>
    <div class="title">Agentic lead nurturing vs. a manual calling floor</div>
    <p class="lede">What Meridian earns today from agents working the phones, against what the same 90,000-lead pool is worth once Lumen enriches, scores and nurtures it. State 2 is costed on what Meridian actually pays Lumen &mdash; ₹25 a lead, a 10% success fee, and a one-time setup fee. Move the assumptions on the left; every number below recalculates.</p>
    </div>"""), unsafe_allow_html=True)

st.markdown(html(
    '<div class="fixedbar"><div class="bar-title">Fixed inputs &mdash; agreed and not adjustable</div>'
    '<div class="fixed-grid">'
    + "".join('<div class="fixed-item"><span class="k">%s</span>'
              '<span class="v">%s</span></div>' % kv for kv in FIXED_STRIP)
    + "</div></div>"), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  Headline band and the payback line
# ──────────────────────────────────────────────────────────────────────
if m["pays_back"]:
    months = ("under 0.1 months" if m["payback_months"] < 0.05
              else "%.1f months" % m["payback_months"])
    payback = ('<strong>Pays back ₹5,00,000 in <span class="months">%s</span></strong> '
               '&mdash; the one-time setup fee, recovered out of the net monthly gain '
               'over the calling floor.' % months)
else:
    payback = ('<strong>Does not pay back at these assumptions</strong> &mdash; losing '
               '<span class="months">%s</span> a month against the calling floor, so the '
               'one-time ₹5,00,000 setup fee is never recovered.' % inr(abs(m["impact"])))

st.markdown(html(
    '<div class="headline %s">'
    '<p class="eyebrow">Headline &mdash; net monthly financial impact at steady state</p>'
    '<span class="big">%s</span>'
    '<span class="sub">Agentic net result, less the net result of the calling floor today.</span>'
    '<p class="payback">%s</p>'
    '</div>' % ("pos" if m["impact"] > 0 else "neg",
                inr_signed(m["impact"]), payback)), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  The four numbers that were asked for
# ──────────────────────────────────────────────────────────────────────
def maybe(v, fn):
    return fn(v) if v is not None else "n/a"


be_note = ("Margin never clears the 10% success fee"
           if m["ag_be"] is None else "Of nurtured leads &mdash; %s conversions"
           % num(m["ag_be_conv"]))

kpis = [
    ("tint-a", "Cost per conversion &mdash; calling floor", maybe(m["cur_cpc"], inr), "",
     "%s salary &divide; %s conversions" % (inr_short(m["cur_cost"]), num(m["cur_conv"], 1))),
    ("tint-b", "Cost per conversion &mdash; agentic, steady state",
     maybe(m["ag_cpc"], inr), "",
     "%s cost &divide; %s conversions" % (inr_short(m["ag_cost"]), num(m["ag_conv"], 1))),
    ("tint-a", "Breakeven conversion rate &mdash; calling floor",
     maybe(m["cur_be"], lambda v: pct(v, 2)), "",
     "Of connected calls &mdash; today's rate is 1.8%"),
    ("tint-b", "Breakeven conversion rate &mdash; agentic",
     maybe(m["ag_be"], lambda v: pct(v, 2)), "", be_note),
]
st.markdown(html('<div class="kpis">' + "".join(
    '<div class="kpi %s"><span class="k">%s</span><span class="v %s">%s</span>'
    '<span class="sub">%s</span></div>' % (tint, k, cls, v, sub)
    for tint, k, v, cls, sub in kpis) + "</div>"), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  Two comparison bar charts
# ──────────────────────────────────────────────────────────────────────
def bar_chart(title, pairs, fmt, foot, legend=("Calling floor", "Agentic platform")):
    """pairs: [(label, value, colour), ...] - drawn on a shared scale."""
    top = max([abs(v) for _, v, _ in pairs] + [1.0])
    cols = ""
    for lab, v, colour in pairs:
        h = max(abs(v) / (top * 1.16) * 100.0, 0.5)
        cols += ('<div class="bar-col"><div class="bar-track">'
                 '<span class="bar-val" style="bottom:calc(%.2f%% + 8px)">%s</span>'
                 '<div class="bar-fill" style="height:%.2f%%;background:%s"></div>'
                 '</div><div class="bar-lab">%s</div></div>'
                 % (h, fmt(v), h, colour, lab))
    return ('<div class="card"><div class="chart-head"><div class="chart-title">%s</div>'
            '<div class="legend">'
            '<span class="item"><span class="sw" style="background:%s"></span>%s</span>'
            '<span class="item"><span class="sw" style="background:%s"></span>%s</span>'
            '</div></div><div class="bars">%s</div><p class="chart-foot">%s</p></div>'
            % (title, A, legend[0], B, legend[1], cols, foot))


cpc_gap = (m["ag_cpc"] or 0) - (m["cur_cpc"] or 0)
cpc_foot = ('Each agentic conversion costs <span class="delta %s">%s</span> %s than a '
            'conversion off the phones. The agentic figure cannot fall below '
            '<span class="delta">%s</span>, the success fee alone.'
            % ("neg" if cpc_gap > 0 else "pos", inr(abs(cpc_gap)),
               "more" if cpc_gap > 0 else "less", inr(m["ag_cpc_floor"])))
conv_foot = ('The platform converts <span class="delta %s">%s</span> %s policies a month '
             'than %s agents can.'
             % ("pos" if m["inc_conv"] >= 0 else "neg", num(abs(m["inc_conv"]), 1),
                "more" if m["inc_conv"] >= 0 else "fewer", num(S["team"])))

st.markdown(html(
    '<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px">'
    + bar_chart("Cost per conversion",
                [("Calling floor", m["cur_cpc"] or 0, A),
                 ("Agentic, steady state", m["ag_cpc"] or 0, B)], inr, cpc_foot)
    + bar_chart("Conversions per month",
                [("Calling floor", m["cur_conv"], A),
                 ("Agentic, steady state", m["ag_conv"], B)],
                lambda v: num(v, 1), conv_foot)
    + "</div>"), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  Line-item ledgers behind each side
# ──────────────────────────────────────────────────────────────────────
def row(label, qty, value, cls=""):
    q = '<span class="qty">%s</span>' % qty if qty else ""
    return ('<tr class="%s"><td>%s%s</td><td class="num">%s</td></tr>'
            % (cls, label, q, value))


def net_row(value):
    return ('<tr class="net sum"><td>Net monthly result</td><td class="num %s">%s</td></tr>'
            % ("pos" if value >= 0 else "neg", inr_signed(value)))


def grp(label):
    return '<tr class="grp"><td colspan="2">%s</td></tr>' % label


def card(colour, title, body, note=""):
    return ('<div class="card"><div class="card-title"><span class="state-tag">'
            '<span class="sw" style="background:%s"></span>%s</span></div>'
            '<table class="ledger"><tbody>%s</tbody></table>%s</div>'
            % (colour, title, body,
               '<div class="card-note">%s</div>' % note if note else ""))


current = (
    grp("Reach")
    + row("Dialling capacity", "%s agents × %s a day × %s days"
          % (num(S["team"]), num(F["dials_day"]), num(S["days"])), num(m["capacity"]))
    + row("Leads contacted", "one dial each, capped at the 90,000-lead pool",
          num(m["dials"]))
    + (row("Spare capacity, no leads left to call", "", num(m["spare"]), "neg")
       if m["spare"] > 0 else "")
    + row("Of those, calls connected", "answered, at %s"
          % pct(m["answer_rate"] * 100, 0), num(m["connected"]))
    + row("Conversions at 1.8% of connected calls", "", num(m["cur_conv"], 1))
    + grp("Cost")
    + row("Agent salaries, fully loaded",
          "%s × %s" % (num(S["team"]), inr(F["agent_cost"])), inr(m["cur_cost"]))
    + row("Total monthly cost", "", inr(m["cur_cost"]), "sum")
    + row("Cost per conversion", "", maybe(m["cur_cpc"], inr), "hi")
    + grp("Value")
    + row("Profit on premium", "%s × %s × %s"
          % (num(m["cur_conv"], 1), inr(S["premium"]), pct(S["margin"], 0)),
          inr(m["cur_contrib"]))
    + net_row(m["cur_net"]))

agentic = (
    grp("Funnel")
    + row("Contactable, compliant leads", "90,000 × %s" % pct(S["contactable"], 0),
          num(m["contactable"]))
    + row("Enriched and nurtured", "%s × %s"
          % (num(m["contactable"]), pct(S["nurture_rate"], 0)), num(m["nurtured"]))
    + row("Conversions at %s" % pct(S["lift"]), "", num(m["ag_conv"], 1))
    + grp("Cost to Meridian")
    + row("Ingestion fee, all leads", "90,000 × ₹25", inr(m["fee_platform"]))
    + row("Success fee to Lumen", "%s × 10%% × %s"
          % (num(m["ag_conv"], 1), inr(S["premium"])), inr(m["success_fee"]))
    + row("Total monthly cost", "steady state, setup excluded", inr(m["ag_cost"]), "sum")
    + row("Cost per conversion", "", maybe(m["ag_cpc"], inr), "hi")
    + grp("Value")
    + row("Profit on premium", "%s × %s × %s"
          % (num(m["ag_conv"], 1), inr(S["premium"]), pct(S["margin"], 0)),
          inr(m["ag_contrib"]))
    + net_row(m["ag_net"]))

st.markdown(html(
    '<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;align-items:start">'
    + card(A, "State 1 &mdash; manual calling floor", current,
           "Each agent talks for %s minutes a day (%s answered calls × %s minutes), "
           "about %s of an eight-hour shift, so the dial plan is comfortably workable. "
           "Converting 1.8%% of connected calls is the same as converting %s of every "
           "dial placed, since only %s of dials are answered."
           % (num(m["talk_min"]), num(F["answered_day"]), num(F["call_min"]),
              pct(m["occupancy"], 0), pct(m["rate_on_dials"], 2),
              pct(m["answer_rate"] * 100, 0)))
    + card(B, "State 2 &mdash; agentic platform, steady state", agentic,
           "Lumen's own delivery costs — inference, enrichment, messaging, voice — sit "
           "behind the ₹25 ingestion fee and are not billed to Meridian.")
    + "</div>"), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  What it takes for the calling floor to cover all 90,000 leads
# ──────────────────────────────────────────────────────────────────────
def cover_row(label, qty, c, hi=False):
    return ('<tr class="%s"><td>%s<span class="qty">%s</span></td>'
            '<td class="num big">%s</td><td class="num">%s</td><td class="num">%s</td>'
            '<td class="num">%s</td><td class="num">%s</td><td class="num">%s</td>'
            '<td class="num %s">%s</td></tr>'
            % ("hi" if hi else "", label, qty, num(c["hc"]), inr(c["cost"]),
               num(c["contacted"]), num(c["connected"]), num(c["conv"], 1),
               maybe(c["cpc"], inr),
               "pos" if c["net"] >= 0 else "neg", inr_signed(c["net"])))


cover = ('<tr><th>Coverage scenario</th><th class="num">Agents</th>'
         '<th class="num">Monthly cost</th><th class="num">Leads contacted</th>'
         '<th class="num">Calls connected</th><th class="num">Conversions</th>'
         '<th class="num">Cost / conversion</th><th class="num">Net result</th></tr>'
         + cover_row("The floor today", "%s agents on the phones" % num(S["team"]),
                     m["cover_today"])
         + cover_row("Contact all 90,000 once",
                     "every lead in the pool dialled at least once",
                     m["cover_all"], hi=True))

st.markdown(html(
    '<div class="card"><div class="card-title"><span class="state-tag">'
    '<span class="sw" style="background:%s"></span>State 1 &mdash; headcount needed to '
    'contact the whole 90,000-lead pool</span></div>'
    '<div class="table-wrap"><table class="ledger wide"><tbody>%s</tbody></table></div>'
    '<div class="card-note">One agent places %s dials a month, so contacting all 90,000 '
    'leads once needs <strong>%s agents</strong> at <strong>%s a month</strong>. '
    'Headcount is rounded up to whole agents, which leaves %s dials of spare capacity. '
    'Contacting every lead once does not mean speaking to every lead: at a %s answer '
    'rate only %s of the 90,000 connect, and conversions are 1.8%% of those.</div></div>'
    % (A, cover, num(m["dials_pa"]), num(m["cover_all"]["hc"]),
       inr(m["cover_all"]["cost"]),
       num(m["cover_all"]["hc"] * m["dials_pa"] - F["leads"]),
       pct(m["answer_rate"] * 100, 0), num(m["cover_all"]["connected"]))),
    unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  State 2 - ramp, then steady state
# ──────────────────────────────────────────────────────────────────────
def ramp_row(label, qty, live, fee, sf, setup, cost, conv, cpc, net, cls=""):
    return ('<tr class="%s"><td>%s<span class="qty">%s</span></td>'
            '<td class="num">%s</td><td class="num">%s</td><td class="num">%s</td>'
            '<td class="num">%s</td><td class="num big">%s</td><td class="num">%s</td>'
            '<td class="num">%s</td><td class="num %s">%s</td></tr>'
            % (cls, label, qty, live, fee, sf, setup, cost, conv, cpc,
               "pos" if net >= 0 else "neg", inr_signed(net)))


ramp = ('<tr><th>Month</th><th class="num">Leads live</th><th class="num">Ingestion fee</th>'
        '<th class="num">Success fee</th><th class="num">Setup</th>'
        '<th class="num">Total cost</th><th class="num">Conversions</th>'
        '<th class="num">Cost / conversion</th><th class="num">Net result</th></tr>')
for r in m["ramp_rows"]:
    ramp += ramp_row(
        "Month %d" % r["month"],
        "ramping" if r["month"] < S["ramp"] else "full pool live",
        num(r["live"]), inr(r["fee"]), inr(r["sf"]),
        inr(r["setup"]) if r["setup"] else "—", inr(r["cost"]), num(r["conv"], 1),
        maybe(r["cpc"], inr), r["net"])
ramp += ramp_row(
    "Ramp total", "months 1&ndash;%d" % S["ramp"], "—", "—", "—",
    inr(F["setup"]), inr(m["ramp_cost"]), num(m["ramp_conv"], 1),
    maybe(m["ramp_cpc"], inr), sum(r["net"] for r in m["ramp_rows"]), "sum")
ramp += ramp_row(
    "Steady state", "month %d onward" % (S["ramp"] + 1),
    num(F["leads"]), inr(m["fee_platform"]), inr(m["success_fee"]), "—",
    inr(m["ag_cost"]), num(m["ag_conv"], 1), maybe(m["ag_cpc"], inr),
    m["ag_net"], "net")

st.markdown(html(
    '<div class="card"><div class="card-title"><span class="state-tag">'
    '<span class="sw" style="background:%s"></span>State 2 &mdash; ramp and steady-state '
    'cost to Meridian</span></div>'
    '<div class="table-wrap"><table class="ledger wide"><tbody>%s</tbody></table></div>'
    '<div class="card-note">Lead volume is assumed to move onto the platform in even '
    'steps over %s, so month <em>i</em> carries <em>i</em>/%d of the pool at the same '
    'conversion rate. The ₹5,00,000 setup fee is charged once, in month 1. Steady state '
    'is the run rate from month %d onward and carries no setup fee.</div></div>'
    % (B, ramp, readout("months", S["ramp"]), S["ramp"], S["ramp"] + 1)),
    unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  How to read the page
# ──────────────────────────────────────────────────────────────────────
st.markdown(html("""
    <div class="note-block">
    <p><strong>Reaching a lead and speaking to one are different things.</strong> A lead counts as contacted once it has been dialled, and every lead in the pool is dialled once. Only 40% of those dials are answered, and conversions are 1.8% of the connected calls &mdash; so contacting all 90,000 leads produces 36,000 conversations, not 90,000. Reaching every lead a second time is not modelled here.</p>
    <p><strong>The calling floor is capped by the pool, not by capacity.</strong> One agent can place 3,300 dials a month, so about 28 agents exhaust all 90,000 leads. Beyond that, extra agents add salary with no leads left to call, and the page shows the spare capacity rather than pretending it converts.</p>
    <p><strong>Breakeven on the calling floor</strong> is the conversion rate at which one agent's policies cover one agent's salary, so it does not depend on team size. <strong>Breakeven on the platform</strong> is different in kind: the ₹25 fee is paid on all 90,000 leads whether or not they are nurtured, and each conversion returns only the gap between Meridian's margin and the 10% success fee. Widening the nurtured pool spreads that fixed fee over more conversions and pulls the breakeven rate down sharply &mdash; which is why the nurture share is the most powerful control on this page.</p>
    <p><strong>If Meridian's margin is 10% or less</strong>, the success fee consumes the entire margin and no conversion rate breaks even; the page reports that rather than a number.</p>
    </div>"""), unsafe_allow_html=True)
