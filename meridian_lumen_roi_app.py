"""
Meridian Life x Lumen AI - Agentic lead nurturing vs. a manual calling team.

An interactive monthly ROI model, built as a single self-contained Streamlit
page. Streamlit is the only import; the charts and layout are plain HTML/CSS
so the page keeps a consistent navy/white finish and needs nothing else.

    pip install streamlit
    streamlit run meridian_lumen_roi_app.py
"""

import streamlit as st

# ──────────────────────────────────────────────────────────────────────
#  Fixed inputs - agreed with Meridian, not adjustable on this page
# ──────────────────────────────────────────────────────────────────────
F = {
    "leads": 90_000,             # leads entering the pool each month
    "capacity_per_agent": 880,   # calls per agent per month
    "manual_rate": 0.018,        # today's manual conversion rate
    "agent_cost": 45_000,        # fully loaded, per agent per month
    "platform_fee": 25,          # per lead ingested, charged on all 90,000
    "success_fee": 0.10,         # of first-year premium, per conversion
    "intent_infer": 2,           # per contactable lead, 1 call
    "nurture_infer": 10,         # per nurtured lead, 5 calls x Rs 2
    "messaging": 1.23,           # per nurtured lead
    "voice_rate": 3.5,           # per minute
    "voice_minutes": 3,          # per voice call
    "voice_attempt": 0.18,       # share of nurtured leads a voice call is tried on
    "spoc": 20_000,              # dedicated Meridian single point of contact
    "implementation": 500_000,   # one-time
}

FIXED_STRIP = [
    ("Leads entering the pool", "90,000 / month"),
    ("Calling capacity per agent", "880 calls / month"),
    ("Manual conversion rate today", "1.8%"),
    ("Fully loaded cost per agent", "₹45,000 / month"),
    ("Platform fee, every lead ingested", "₹25 × 90,000"),
    ("Success fee per conversion", "10% of premium"),
    ("Intent detection, per contactable lead", "₹2 (1 call)"),
    ("Inference on nurtured leads", "₹10 (5 × ₹2)"),
    ("Messaging per nurtured lead", "₹1.23"),
    ("Voice bot", "₹3.50/min × 3 min"),
    ("Voice attempted on nurtured leads", "18%"),
    ("Dedicated Meridian SPOC", "₹20,000 / month"),
    ("Implementation, one time", "₹5,00,000"),
]

# ──────────────────────────────────────────────────────────────────────
#  Adjustable assumptions
# ──────────────────────────────────────────────────────────────────────
SLIDERS = [
    dict(group="Reach and volume", id="contactable",
         label="Contactable, compliant share of the lead pool",
         min=50, max=95, step=1, default=75, kind="pct", fmt="%d%%",
         note="Of the 90,000 leads arriving each month, the share Meridian is "
              "permitted and able to reach."),
    dict(group="Reach and volume", id="nurture_rate",
         label="Share of contactable leads we enrich and nurture",
         min=10, max=100, step=1, default=50, kind="pct", fmt="%d%%",
         note="Leads showing enough intent to be enriched and put into the "
              "agentic nurture journey."),
    dict(group="Reach and volume", id="team",
         label="Current calling team size",
         min=10, max=50, step=1, default=20, kind="agents", fmt="%d agents",
         note="Agents on the phones today. Sets both the call capacity and the "
              "salary bill."),
    dict(group="Conversion and economics", id="lift",
         label="Conversion rate on nurtured leads",
         min=1.8, max=15.0, step=0.2, default=4.0, kind="pct1", fmt="%.1f%%",
         note="1.8% is today's manual rate — anything above it is the lift "
              "nurturing delivers."),
    dict(group="Conversion and economics", id="premium",
         label="First-year premium per policy",
         min=15_000, max=40_000, step=500, default=20_000, kind="inr",
         fmt="₹%d",
         note="Drives contribution, and also the 10% success fee paid to Lumen "
              "on each conversion."),
    dict(group="Conversion and economics", id="margin",
         label="Contribution margin Meridian keeps",
         min=10, max=30, step=1, default=20, kind="pct", fmt="%d%%",
         note="Share of first-year premium left after claims, commission and "
              "servicing."),
    dict(group="Unit costs", id="enrich_cost",
         label="Data enrichment cost per nurtured lead",
         min=20, max=150, step=5, default=75, kind="inr", fmt="₹%d",
         note="Third-party data appended to each lead entering the nurture "
              "journey."),
    dict(group="Unit costs", id="connect",
         label="Voice bot connect rate",
         min=20, max=70, step=1, default=40, kind="pct", fmt="%d%%",
         note="Share of attempted voice calls that are answered. Only connected "
              "calls incur the ₹3.50 per minute."),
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
    return str(v)


def html(s):
    """Collapse a multi-line HTML string so Streamlit's markdown leaves it alone."""
    return "".join(line.strip() for line in s.strip().splitlines())


# ──────────────────────────────────────────────────────────────────────
#  The model
# ──────────────────────────────────────────────────────────────────────
def compute(S):
    m = {}
    premium = S["premium"]
    margin = S["margin"] / 100.0

    # ── Current state: a manual calling team ──────────────────────────
    m["capacity"] = S["team"] * F["capacity_per_agent"]
    m["cur_conv"] = m["capacity"] * F["manual_rate"]
    m["cur_cost"] = S["team"] * F["agent_cost"]
    m["cur_contrib"] = m["cur_conv"] * premium * margin
    m["cur_net"] = m["cur_contrib"] - m["cur_cost"]

    # ── Agentic state: the Lumen platform at steady state ─────────────
    m["contactable"] = F["leads"] * (S["contactable"] / 100.0)
    m["nurtured"] = m["contactable"] * (S["nurture_rate"] / 100.0)

    m["fee_platform"] = F["leads"] * F["platform_fee"]
    m["fee_intent"] = m["contactable"] * F["intent_infer"]
    m["fee_spoc"] = F["spoc"]
    m["pipeline_fixed"] = m["fee_platform"] + m["fee_intent"] + m["fee_spoc"]

    m["voice_per_nurtured"] = (F["voice_attempt"] * (S["connect"] / 100.0)
                               * F["voice_minutes"] * F["voice_rate"])
    m["var_per_lead"] = (S["enrich_cost"] + F["nurture_infer"]
                         + F["messaging"] + m["voice_per_nurtured"])

    m["cost_enrich"] = m["nurtured"] * S["enrich_cost"]
    m["cost_infer"] = m["nurtured"] * F["nurture_infer"]
    m["cost_msg"] = m["nurtured"] * F["messaging"]
    m["cost_voice"] = m["nurtured"] * m["voice_per_nurtured"]

    m["pipeline_total"] = m["pipeline_fixed"] + m["nurtured"] * m["var_per_lead"]
    m["ag_conv"] = m["nurtured"] * (S["lift"] / 100.0)
    m["success_fee"] = m["ag_conv"] * F["success_fee"] * premium
    m["ag_cost"] = m["pipeline_total"] + m["success_fee"]
    m["ag_contrib"] = m["ag_conv"] * premium * margin
    m["ag_net"] = m["ag_contrib"] - m["ag_cost"]

    # ── Comparison ────────────────────────────────────────────────────
    m["inc_conv"] = m["ag_conv"] - m["cur_conv"]
    m["impact"] = m["ag_net"] - m["cur_net"]
    m["roi"] = (m["ag_net"] / m["ag_cost"] * 100.0) if m["ag_cost"] else 0.0
    m["pays_back"] = m["impact"] > 0
    m["payback_months"] = (F["implementation"] / m["impact"]
                           if m["pays_back"] else None)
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
[data-testid="stSidebar"]{
  background:var(--ground) !important; border-right:1px solid var(--line);
}
[data-testid="stSidebar"] > div:first-child{padding-top:1.2rem;}
[data-testid="stSidebarUserContent"]{padding-top:0.6rem;}
[data-testid="stVerticalBlock"]{gap:0.55rem;}

/* ── masthead ────────────────────────────────────────────────────── */
.masthead{
  background:var(--navy); color:var(--on-navy);
  border-bottom:3px solid var(--series-b);
  border-radius:3px 3px 0 0; padding:24px 28px 22px;
}
.eyebrow{
  font-size:11px; letter-spacing:.14em; text-transform:uppercase;
  color:var(--on-navy-muted); font-weight:600; margin:0 0 8px;
}
.masthead .title{
  font-family:var(--serif); font-weight:600; font-size:30px; line-height:1.15;
  margin:0 0 8px; letter-spacing:-.01em; color:var(--on-navy);
}
.masthead p.lede{margin:0; max-width:80ch; color:var(--on-navy-muted); font-size:14px;}

/* ── fixed reference strip ───────────────────────────────────────── */
.fixedbar{
  background:var(--navy-deep); color:var(--on-navy);
  padding:16px 28px 18px; border-radius:0 0 3px 3px; margin-bottom:22px;
}
.fixedbar .bar-title{
  font-size:11px; letter-spacing:.14em; text-transform:uppercase;
  color:var(--on-navy-muted); font-weight:600; margin:0 0 12px;
}
.fixed-grid{display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:1px;}
.fixed-item{background:var(--navy-deep); padding:9px 12px 10px; box-shadow:0 0 0 1px var(--on-navy-line);}
.fixed-item .k{display:block; font-size:11.5px; color:var(--on-navy-muted); line-height:1.35; margin-bottom:3px;}
.fixed-item .v{
  display:block; font-family:var(--mono); font-size:14px; font-weight:600;
  letter-spacing:-.02em; font-variant-numeric:tabular-nums; color:var(--on-navy);
}

/* ── cards ───────────────────────────────────────────────────────── */
.card{background:var(--ground); border:1px solid var(--line); border-radius:3px; margin-bottom:20px;}
.card .card-title{
  font-size:11px; letter-spacing:.14em; text-transform:uppercase; color:var(--muted);
  font-weight:700; margin:0; padding:14px 20px 13px; border-bottom:1px solid var(--line);
}
.card .body{padding:18px 20px 20px;}

/* ── headline band ───────────────────────────────────────────────── */
.headline{border-radius:3px; padding:20px 24px 22px; margin-bottom:18px; color:var(--on-navy);}
.headline.pos{background:var(--pos-band); border:1px solid #17694F;}
.headline.neg{background:var(--neg-band); border:1px solid #6B2620;}
.headline .eyebrow{margin-bottom:6px;}
.headline .big{
  font-family:var(--mono); font-size:44px; font-weight:700; letter-spacing:-.03em;
  line-height:1.05; font-variant-numeric:tabular-nums; display:block; margin-bottom:2px;
}
.headline.pos .big{color:var(--pos-on-navy);}
.headline.neg .big{color:var(--neg-on-navy);}
.headline .sub{font-size:13.5px; color:var(--on-navy-muted);}
.payback{
  margin-top:16px; padding-top:14px; border-top:1px solid rgba(255,255,255,.16);
  font-size:15px; line-height:1.45;
}
.payback strong{font-weight:700;}
.payback .months{font-family:var(--mono); font-variant-numeric:tabular-nums;}

/* ── kpi tiles ───────────────────────────────────────────────────── */
.kpis{display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:1px; background:var(--line); border:1px solid var(--line); border-radius:3px; overflow:hidden; margin-bottom:20px;}
.kpi{background:var(--ground); padding:15px 18px 16px;}
.kpi .k{display:block; font-size:11.5px; color:var(--muted); line-height:1.35; margin-bottom:6px; min-height:31px;}
.kpi .v{
  display:block; font-family:var(--mono); font-size:24px; font-weight:700;
  letter-spacing:-.025em; font-variant-numeric:tabular-nums; line-height:1.1; color:var(--ink);
}
.kpi .sub{display:block; font-size:11.5px; color:var(--muted); margin-top:5px;}
.kpi .v.pos{color:var(--pos);} .kpi .v.neg{color:var(--neg);}

/* ── bar charts ──────────────────────────────────────────────────── */
.chart-head{display:flex; align-items:baseline; justify-content:space-between; gap:12px; padding:14px 20px 13px; border-bottom:1px solid var(--line);}
.chart-head .chart-title{font-size:11px; letter-spacing:.14em; text-transform:uppercase; color:var(--muted); font-weight:700; margin:0;}
.legend{display:flex; gap:14px; font-size:11.5px; color:var(--muted);}
.legend .item{display:flex; align-items:center; gap:6px;}
.sw{width:9px; height:9px; border-radius:1px; display:inline-block;}
.bars{display:flex; gap:34px; padding:26px 30px 0; align-items:flex-end;}
.bar-col{flex:1; min-width:0;}
.bar-track{
  position:relative; height:210px; border-bottom:1px solid var(--line-strong);
  background:repeating-linear-gradient(to top, transparent 0 41px, var(--panel-2) 41px 42px);
}
.bar-fill{position:absolute; bottom:0; left:14%; right:14%; border-radius:2px 2px 0 0;}
.bar-val{
  position:absolute; left:0; right:0; text-align:center; font-family:var(--mono);
  font-size:14px; font-weight:700; letter-spacing:-.02em; color:var(--ink);
  font-variant-numeric:tabular-nums;
}
.bar-lab{padding:9px 0 0; text-align:center; font-size:12.5px; color:var(--ink-2);}
.chart-foot{padding:6px 30px 18px; font-size:12.5px; color:var(--muted); text-align:center;}
.chart-foot .delta{font-family:var(--mono); font-weight:700; letter-spacing:-.02em;}
.chart-foot .delta.pos{color:var(--pos);} .chart-foot .delta.neg{color:var(--neg);}

/* ── ledgers ─────────────────────────────────────────────────────── */
.state-tag{display:flex; align-items:center; gap:8px;}
table.ledger{width:100%; border-collapse:collapse; font-size:13.5px;}
table.ledger td{padding:8px 20px; border-bottom:1px solid var(--panel-2); vertical-align:top;}
table.ledger td.num{text-align:right; font-family:var(--mono); font-variant-numeric:tabular-nums; white-space:nowrap; letter-spacing:-.02em;}
table.ledger tr.grp td{
  background:var(--panel); font-size:10.5px; letter-spacing:.13em; text-transform:uppercase;
  color:var(--muted); font-weight:700; padding:7px 20px; border-bottom:1px solid var(--line);
}
table.ledger tr.sum td{font-weight:700; border-top:1px solid var(--line-strong); border-bottom:1px solid var(--line-strong);}
table.ledger tr.net td{background:var(--panel); font-weight:700; font-size:14.5px;}
table.ledger td .qty{display:block; font-size:11.5px; color:var(--muted); margin-top:2px;}
table.ledger td.pos{color:var(--pos);} table.ledger td.neg{color:var(--neg);}

/* ── footnote ────────────────────────────────────────────────────── */
.note-block{border-top:1px solid var(--line); padding-top:16px; color:var(--ink-2); font-size:13px; line-height:1.6;}
.note-block p{margin:0 0 10px; max-width:100ch;}
.note-block strong{color:var(--ink);}

/* ── sidebar controls ────────────────────────────────────────────── */
.side-head{padding:0 0 4px;}
.side-head .eyebrow{color:var(--muted); margin-bottom:5px;}
.side-head .side-sub{font-size:12.5px; color:var(--muted); margin:0 0 4px; line-height:1.45;}
.side-group{
  font-family:var(--serif); font-size:15px; font-weight:600; color:var(--ink);
  margin:18px 0 2px; padding-top:14px; border-top:1px solid var(--line);
}
.slider-head{display:flex; align-items:baseline; justify-content:space-between; gap:10px; margin:10px 0 -4px;}
.slider-head .lab{font-size:13px; line-height:1.35; color:var(--ink); font-weight:500;}
.slider-head .ro{
  font-family:var(--mono); font-size:13.5px; font-weight:700; color:var(--navy);
  background:var(--panel-2); border-radius:2px; padding:2px 7px; white-space:nowrap;
  font-variant-numeric:tabular-nums; letter-spacing:-.02em;
}
.scale{display:flex; justify-content:space-between; font-size:11px; color:var(--muted); font-family:var(--mono); margin-top:-10px;}
p.note{font-size:11.5px; color:var(--muted); line-height:1.45; margin:5px 0 12px;}

/* ── streamlit widget restyling ──────────────────────────────────── */
[data-testid="stSidebar"] [data-testid="stSlider"]{padding:0 4px;}
/* our own min/max scale and readout chip replace Streamlit's ticks and bubble */
[data-testid="stTickBar"], [data-testid="stSliderTickBar"]{display:none !important;}
[data-testid="stSliderThumbValue"]{display:none !important;}
/* the thumb: the element wrapping the (hidden) value bubble */
[data-testid="stSlider"] div:has(> [data-testid="stSliderThumbValue"]),
div[data-baseweb="slider"] [role="slider"]{
  background-color:var(--navy) !important; border-color:var(--navy) !important;
  box-shadow:0 0 0 1px var(--ground) !important;
}
/* the track: first child of the element holding the thumb */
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
#  Sidebar - the eight assumptions the reader can move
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


# ──────────────────────────────────────────────────────────────────────
#  Masthead and the fixed reference strip
# ──────────────────────────────────────────────────────────────────────
st.markdown(html("""
    <div class="masthead">
    <p class="eyebrow">Meridian Life &middot; Lumen AI &middot; Business case</p>
    <div class="title">Agentic lead nurturing vs. a manual calling team</div>
    <p class="lede">A month-by-month comparison of what Meridian earns today from a floor of callers against what the same lead pool is worth once it is enriched, scored and nurtured by the Lumen platform. Move the assumptions on the left; every number below recalculates.</p>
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
    payback = ('<strong>Pays back ₹5,00,000 in '
               '<span class="months">%s</span></strong> &mdash; the one-time '
               'implementation fee, recovered out of the net monthly gain over the '
               'current state.' % months)
else:
    payback = ('<strong>Does not pay back at these assumptions</strong> &mdash; losing '
               '<span class="months">%s</span> a month against the current state, so the '
               'one-time ₹5,00,000 implementation fee is never recovered.'
               % inr(abs(m["impact"])))

st.markdown(html(
    '<div class="headline %s">'
    '<p class="eyebrow">Headline &mdash; net monthly financial impact</p>'
    '<span class="big">%s</span>'
    '<span class="sub">Agentic net result, less the net result of the manual team today.</span>'
    '<p class="payback">%s</p>'
    '</div>' % ("pos" if m["impact"] > 0 else "neg",
                inr_signed(m["impact"]), payback)), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  KPI tiles
# ──────────────────────────────────────────────────────────────────────
inc_sign = "+" if m["inc_conv"] >= 0 else MINUS
kpis = [
    ("Monthly cost &mdash; manual team today", inr(m["cur_cost"]), "",
     "%s agents &times; %s fully loaded" % (num(S["team"]), inr(F["agent_cost"]))),
    ("Monthly cost &mdash; agentic platform", inr(m["ag_cost"]), "",
     "%s pipeline + %s success fee"
     % (inr_short(m["pipeline_total"]), inr_short(m["success_fee"]))),
    ("Incremental conversions", inc_sign + num(abs(m["inc_conv"]), 1),
     "pos" if m["inc_conv"] >= 0 else "neg",
     "%s on the platform vs. %s today"
     % (num(m["ag_conv"], 1), num(m["cur_conv"], 1))),
    ("Ongoing monthly operating ROI", pct(m["roi"]),
     "pos" if m["roi"] >= 0 else "neg",
     "Net result &divide; total platform cost"),
]
st.markdown(html('<div class="kpis">' + "".join(
    '<div class="kpi"><span class="k">%s</span><span class="v %s">%s</span>'
    '<span class="sub">%s</span></div>' % (k, cls, v, sub)
    for k, v, cls, sub in kpis) + "</div>"), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  Two comparison bar charts
# ──────────────────────────────────────────────────────────────────────
A, B = "var(--series-a)", "var(--series-b)"


def bar_chart(title, pairs, fmt, foot):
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
    return ('<div class="card"><div class="chart-head"><div class="chart-title">%s</div><div class="legend">'
            '<span class="item"><span class="sw" style="background:%s"></span>Manual team</span>'
            '<span class="item"><span class="sw" style="background:%s"></span>Agentic platform</span>'
            '</div></div><div class="bars">%s</div><p class="chart-foot">%s</p></div>'
            % (title, A, B, cols, foot))


cost_delta = m["ag_cost"] - m["cur_cost"]
cost_foot = ('The platform costs <span class="delta %s">%s</span> %s a month than the '
             'floor of callers.'
             % ("neg" if cost_delta > 0 else "pos", inr_short(abs(cost_delta)),
                "more" if cost_delta > 0 else "less"))
conv_foot = ('The platform converts <span class="delta %s">%s</span> %s policies a month.'
             % ("pos" if m["inc_conv"] >= 0 else "neg", num(abs(m["inc_conv"]), 1),
                "more" if m["inc_conv"] >= 0 else "fewer"))

st.markdown(html(
    '<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px">'
    + bar_chart("Monthly cost",
                [("Manual team", m["cur_cost"], A),
                 ("Agentic platform", m["ag_cost"], B)], inr_short, cost_foot)
    + bar_chart("Conversions per month",
                [("Manual team", m["cur_conv"], A),
                 ("Agentic platform", m["ag_conv"], B)],
                lambda v: num(v, 1), conv_foot)
    + "</div>"), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  Line-item ledgers behind each side of the comparison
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


current = (
    grp("Capacity")
    + row("Calling capacity", "%s agents × 880 calls" % num(S["team"]),
          "%s calls" % num(m["capacity"]))
    + row("Conversions at 1.8%", "", num(m["cur_conv"], 1))
    + grp("Cost")
    + row("Agent salaries, fully loaded",
          "%s × %s" % (num(S["team"]), inr(F["agent_cost"])), inr(m["cur_cost"]))
    + row("Total monthly cost", "", inr(m["cur_cost"]), "sum")
    + grp("Value")
    + row("Contribution", "%s × %s × %s" % (num(m["cur_conv"], 1), inr(S["premium"]),
                                            pct(S["margin"], 0)), inr(m["cur_contrib"]))
    + net_row(m["cur_net"]))

agentic = (
    grp("Funnel")
    + row("Contactable, compliant leads",
          "90,000 × %s" % pct(S["contactable"], 0), num(m["contactable"]))
    + row("Enriched and nurtured",
          "%s × %s" % (num(m["contactable"]), pct(S["nurture_rate"], 0)),
          num(m["nurtured"]))
    + row("Conversions at %s" % pct(S["lift"]), "", num(m["ag_conv"], 1))
    + grp("Cost")
    + row("Platform fee, all leads ingested", "90,000 × ₹25", inr(m["fee_platform"]))
    + row("Intent detection", "%s × ₹2" % num(m["contactable"]), inr(m["fee_intent"]))
    + row("Dedicated Meridian SPOC", "", inr(m["fee_spoc"]))
    + row("Data enrichment",
          "%s × %s" % (num(m["nurtured"]), inr(S["enrich_cost"])), inr(m["cost_enrich"]))
    + row("Inference on nurtured leads",
          "%s × ₹10" % num(m["nurtured"]), inr(m["cost_infer"]))
    + row("Messaging", "%s × ₹1.23" % num(m["nurtured"]), inr(m["cost_msg"]))
    + row("Voice bot",
          "18%% attempted × %s connect × 3 min × ₹3.50" % pct(S["connect"], 0),
          inr(m["cost_voice"]))
    + row("Success fee to Lumen",
          "%s × 10%% × %s" % (num(m["ag_conv"], 1), inr(S["premium"])),
          inr(m["success_fee"]))
    + row("Total monthly cost", "", inr(m["ag_cost"]), "sum")
    + grp("Value")
    + row("Contribution", "%s × %s × %s" % (num(m["ag_conv"], 1), inr(S["premium"]),
                                            pct(S["margin"], 0)), inr(m["ag_contrib"]))
    + net_row(m["ag_net"]))


def ledger_card(colour, title, body):
    return ('<div class="card"><div class="card-title"><span class="state-tag">'
            '<span class="sw" style="background:%s"></span>%s</span></div>'
            '<table class="ledger"><tbody>%s</tbody></table></div>'
            % (colour, title, body))


st.markdown(html(
    '<div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;align-items:start">'
    + ledger_card(A, "Current state &mdash; manual calling team", current)
    + ledger_card(B, "Agentic state &mdash; Lumen platform", agentic)
    + "</div>"), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
#  How to read the page
# ──────────────────────────────────────────────────────────────────────
st.markdown(html("""
    <div class="note-block">
    <p><strong>How to read this.</strong> The manual team is limited by how many calls it can physically make &mdash; 880 per agent per month. The agentic platform is limited instead by how much of the 90,000-lead pool is contactable, and how much of that Meridian chooses to enrich and nurture. Both states are valued on the same basis: conversions &times; first-year premium &times; the contribution margin Meridian keeps.</p>
    <p><strong>Ongoing monthly operating ROI</strong> is the agentic net result divided by total agentic cost. It deliberately excludes the one-time ₹5,00,000 implementation fee, which is handled separately by the payback line &mdash; that fee divided by the net monthly gain over the current state.</p>
    <p><strong>The platform fee is charged on all 90,000 leads ingested</strong>, whatever share is contactable or nurtured, so a low nurture rate still carries the full ₹22,50,000. The success fee is paid only on conversions the platform attributes.</p>
    </div>"""), unsafe_allow_html=True)
