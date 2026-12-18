"""
build_deck.py - Builds the project-demo PowerPoint (dark neon "RetailLens" style).
All numbers are computed from the cleaned data, so the deck always matches the dashboard.

    py presentation/build_deck.py
"""

import sys
from pathlib import Path

from lxml import etree
from PIL import Image, ImageDraw, ImageFilter
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import advanced  # noqa: E402
import charts  # noqa: E402
from retail import get_data  # noqa: E402

ASSETS = HERE / "assets"
OUT = HERE / "Online_Retail_Analysis_Demo.pptx"

# ----------------------------- palette ------------------------------------- #
BG, CARD, LINE = "07071A", "13112E", "2B2858"
WHITE, BODY, MUTED = "FFFFFF", "CBD5E1", "94A3B8"
CYAN, PINK, VIOLET, AMBER, GREEN, RED, BLUE = ("22D3EE", "F472B6", "A78BFA", "FBBF24", "34D399", "FB7185", "60A5FA")
FONT, EMOJI = "Segoe UI", "Segoe UI Emoji"


# =========================================================================== #
# Data
# =========================================================================== #
df, log = get_data()
sales = charts.sales_only(df)
k = charts.kpis(df)
rfm = charts.rfm_table(df)

monthly = sales.groupby("YearMonth")["Revenue"].sum()
known = sales[sales["CustomerID"] != "Guest"]
n_customers_raw = df.loc[df["CustomerID"] != "Guest", "CustomerID"].nunique()
n_countries = df.loc[df["Country"] != "Unknown", "Country"].nunique()
prod_rev = sales.groupby("Description")["Revenue"].sum().sort_values(ascending=False)
prod_qty = sales.groupby("Description")["Quantity"].sum().sort_values(ascending=False)
cheap_share = sales.loc[sales["UnitPrice"] < 5, "Revenue"].sum() / sales["Revenue"].sum() * 100
sepnov = monthly[["2011-09", "2011-10", "2011-11"]].sum() / monthly.sum() * 100
peak_day = sales.groupby("Weekday")["Revenue"].sum().idxmax()
peak_hr = sales.groupby("Hour")["Revenue"].sum().idxmax()

seg = rfm.groupby("Segment").agg(Customers=("CustomerID", "count"), Revenue=("Monetary", "sum"))
seg["Share"] = seg["Revenue"] / seg["Revenue"].sum() * 100
seg = seg.sort_values("Share", ascending=False)
champ_cust = seg.loc["Champions", "Customers"] / seg["Customers"].sum() * 100
champ_rev = seg.loc["Champions", "Share"]
per_cust = known.groupby("CustomerID")["Revenue"].sum().sort_values(ascending=False)
top20 = per_cust.head(int(len(per_cust) * 0.2)).sum() / per_cust.sum() * 100
repeat = (known.groupby("CustomerID")["InvoiceNo"].nunique() > 1).mean() * 100

country = sales.groupby("Country").agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique"))
uk_share = country.loc["United Kingdom", "Revenue"] / country["Revenue"].sum() * 100
intl = country.drop("United Kingdom").sort_values("Revenue", ascending=False)
aov_uk = country.loc["United Kingdom", "Revenue"] / country.loc["United Kingdom", "Orders"]
aov_intl = intl["Revenue"].sum() / intl["Orders"].sum()
aov_nl = country.loc["Netherlands", "Revenue"] / country.loc["Netherlands", "Orders"]

mb = advanced.market_basket(sales)
rec = advanced.recommendations(mb, "REGENCY CAKESTAND 3 TIER")
rec_top = rec.iloc[0]

segv = rfm.groupby("Segment")["Monetary"].sum()
base = dict(revenue=k["Revenue"], cancelled=k["Cancelled Value"], intl_revenue=intl["Revenue"].sum(),
            at_risk_value=segv.get("At Risk", 0) + segv.get("Can't Lose Them", 0),
            loyalist_value=segv.get("Potential Loyalists", 0) + segv.get("New Customers", 0))
levers = advanced.simulate(base, 25, 5, 30, 30, 10).sort_values("Gain", ascending=False)
gain = levers["Gain"].sum()


def money(v):
    return f"£{v / 1e6:.2f}M" if v >= 1e6 else f"£{v / 1e3:,.0f}k"


# =========================================================================== #
# Backgrounds (soft "aurora" glows, matching the dashboard)
# =========================================================================== #
def make_bg(path, glows):
    """Dark background with soft blurred colour glows."""
    w, h = 480, 270
    layer = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for (cx, cy, r, col) in glows:
        d.ellipse([cx * w - r, cy * h - r, cx * w + r, cy * h + r], fill=col)
    layer = layer.filter(ImageFilter.GaussianBlur(55))
    base_img = Image.new("RGB", (w, h), "#" + BG)
    Image.blend(base_img, layer, 0.55).resize((1920, 1080), Image.LANCZOS).save(path)


ASSETS.mkdir(exist_ok=True)
make_bg(ASSETS / "bg_title.png", [(0.12, 0.15, 120, (124, 58, 237)), (0.9, 0.1, 110, (219, 39, 119)),
                                  (0.75, 0.95, 120, (34, 211, 238)), (0.05, 0.95, 80, (59, 130, 246))])
make_bg(ASSETS / "bg_content.png", [(0.0, 0.0, 95, (91, 33, 182)), (1.0, 1.0, 90, (14, 116, 144)),
                                    (1.0, 0.0, 60, (157, 23, 77))])


# =========================================================================== #
# Helpers
# =========================================================================== #
def rgb(h):
    return RGBColor.from_string(h)


def add_alpha(fill_parent_xml, alpha_pct):
    clr = fill_parent_xml.find(qn("a:solidFill")).find(qn("a:srgbClr"))
    etree.SubElement(clr, qn("a:alpha"), val=str(int(alpha_pct * 1000)))


def glow(shape, color, rad_pt=10, alpha=45):
    spPr = shape._element.spPr
    eff = spPr.find(qn("a:effectLst"))          # reuse the one shadow.inherit=False created
    if eff is None:
        eff = etree.SubElement(spPr, qn("a:effectLst"))
    for old in list(eff):
        eff.remove(old)
    g = etree.SubElement(eff, qn("a:glow"), rad=str(int(rad_pt * 12700)))
    c = etree.SubElement(g, qn("a:srgbClr"), val=color)
    etree.SubElement(c, qn("a:alpha"), val=str(alpha * 1000))


def box(slide, x, y, w, h, fill=CARD, line=LINE, radius=0.08, line_w=1, fill_alpha=None, name=None,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
        if fill_alpha is not None:
            add_alpha(s.fill._xPr, fill_alpha)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(line_w)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    s.text_frame.text = ""
    if name:
        s.name = name
    return s


def text(slide, x, y, w, h, paras, size=16, color=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, font=FONT, spacing=None, name=None):
    """paras: str | list of paragraphs; a paragraph is str or list of (text, {opts}) runs."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(paras, str):
        paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        runs = [(para, {})] if isinstance(para, str) else para
        for t, o in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = rgb(o.get("color", color))
    if name:
        tb.name = name
    return tb


def icon(slide, x, y, d, emoji, color, size=None):
    c = box(slide, x, y, d, d, fill=color, line=color, shape=MSO_SHAPE.OVAL, fill_alpha=18, line_w=1.25)
    glow(c, color, 6, 35)
    text(slide, x, y, d, d, emoji, size=size or int(d * 26), font=EMOJI, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE, color=WHITE)
    return c


def picture(slide, path, x, y, w, accent=VIOLET, name=None):
    im = Image.open(path)
    h = w * im.height / im.width
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        pic.name = name
    frame = box(slide, x, y, w, h, fill=None, line=accent, radius=0.02, line_w=1.25)
    glow(frame, accent, 12, 40)
    return h


# --------------------------------------------------------------------------- #
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
SW = 13.333
TITLE_ONLY = prs.slide_layouts[5]

# Theme: dark background, Segoe UI, neon accents (so new slides you add match)
master = prs.slide_master
master.background.fill.solid()
master.background.fill.fore_color.rgb = rgb(BG)
for rel in master.part.rels.values():
    if rel.reltype.endswith("/theme"):
        tp = rel.target_part
        xml = tp.blob.decode("utf-8")
        xml = xml.replace('typeface="Calibri Light"', f'typeface="{FONT}"').replace('typeface="Calibri"', f'typeface="{FONT}"')
        root = etree.fromstring(xml.encode("utf-8"))
        scheme = root.find(".//" + qn("a:clrScheme"))
        new = {"dk1": WHITE, "lt1": BG, "dk2": BODY, "lt2": CARD, "accent1": VIOLET, "accent2": CYAN,
               "accent3": PINK, "accent4": AMBER, "accent5": GREEN, "accent6": RED}
        scheme.set("name", "RetailLens Neon")
        for tag, val in new.items():
            el = scheme.find(qn(f"a:{tag}"))
            for ch in list(el):
                el.remove(ch)
            etree.SubElement(el, qn("a:srgbClr"), val=val)
        tp._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

TOTAL = 15
counter = [0]


def new_slide(kicker, title, bg="bg_content.png", accent=CYAN):
    counter[0] += 1
    s = prs.slides.add_slide(TITLE_ONLY)
    bgpic = s.shapes.add_picture(str(ASSETS / bg), 0, 0, prs.slide_width, prs.slide_height)
    bgpic.name = "Background"
    s.shapes._spTree.remove(bgpic._element)
    s.shapes._spTree.insert(2, bgpic._element)
    t = s.shapes.title
    if title:
        t.left, t.top, t.width, t.height = Inches(0.6), Inches(0.62), Inches(12.1), Inches(0.85)
        tf = t.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.word_wrap = True
        tf.text = title
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        f = p.runs[0].font
        f.name, f.size, f.bold, f.color.rgb = FONT, Pt(34), True, rgb(WHITE)
    else:
        t._element.getparent().remove(t._element)
    if kicker:
        text(s, 0.6, 0.32, 9, 0.3, kicker.upper(), size=12, bold=True, color=accent, name="Kicker")
        text(s, 0.6, 7.0, 8, 0.3, "RetailLens · Online Retail Sales & Customer Behaviour Analysis",
             size=10, color=MUTED, name="Footer")
        text(s, 11.73, 7.0, 1.0, 0.3, f"{counter[0]} / {TOTAL}", size=10, color=MUTED,
             align=PP_ALIGN.RIGHT, name="Slide number")
    return s


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


def style_chart(chart, horizontal=False, label_fmt='#,##0', axis_fmt='#,##0'):
    cs = chart._chartSpace
    sp = etree.Element(qn("c:spPr"))
    etree.SubElement(sp, qn("a:noFill"))
    ln = etree.SubElement(sp, qn("a:ln"))
    etree.SubElement(ln, qn("a:noFill"))
    cs.find(qn("c:chart")).addnext(sp)
    pa = cs.find(qn("c:chart")).find(qn("c:plotArea"))
    psp = etree.SubElement(pa, qn("c:spPr"))
    etree.SubElement(psp, qn("a:noFill"))
    chart.has_legend = False
    chart.has_title = False
    chart.font.name = FONT
    chart.font.size = Pt(12)
    chart.font.color.rgb = rgb(BODY)
    plot = chart.plots[0]
    plot.gap_width = 45
    plot.vary_by_categories = False
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = label_fmt
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(12)
    dl.font.bold = True
    dl.font.color.rgb = rgb(WHITE)
    va, ca = chart.value_axis, chart.category_axis
    va.has_minor_gridlines = False
    va.format.line.fill.background()
    va.tick_labels.font.color.rgb = rgb(MUTED)
    va.tick_labels.font.size = Pt(11)
    va.tick_labels.number_format = axis_fmt
    va.tick_labels.number_format_is_linked = False
    ca.format.line.color.rgb = rgb(LINE)
    ca.has_major_gridlines = False
    ca.tick_labels.font.color.rgb = rgb(BODY)
    ca.tick_labels.font.size = Pt(12)
    if horizontal:
        va.minimum_scale = 0
        va.visible = False
        va.has_major_gridlines = False
        ca.reverse_order = True
    else:
        va.has_major_gridlines = True
        va.major_gridlines.format.line.color.rgb = rgb(LINE)
        va.major_gridlines.format.line.width = Pt(0.75)


def bar_chart(slide, x, y, w, h, cats, vals, colors, horizontal=False, label_fmt='#,##0', axis_fmt='#,##0',
              name=None):
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series("Series", [float(v) for v in vals])
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    if name:
        gf.name = name
    chart = gf.chart
    style_chart(chart, horizontal, label_fmt, axis_fmt)
    if horizontal:
        chart.value_axis.maximum_scale = max(float(v) for v in vals) * 1.2
    ser = chart.plots[0].series[0]
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = rgb(colors[0])
    for i, c in enumerate(colors):
        if i < len(vals):
            pt = ser.points[i]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = rgb(c)
    return chart


def stat_card(slide, x, y, w, h, value, label, color, sub=None, vsize=36, name=None):
    c = box(slide, x, y, w, h, name=name)
    text(slide, x + 0.3, y + 0.22, w - 0.6, vsize / 60 + 0.25, value, size=vsize, bold=True, color=color)
    text(slide, x + 0.3, y + 0.3 + vsize / 60 + 0.18, w - 0.6, 0.4, label, size=15, color=WHITE, bold=True)
    if sub:
        text(slide, x + 0.3, y + 0.3 + vsize / 60 + 0.58, w - 0.6, h - (vsize / 60 + 1.0), sub, size=13, color=MUTED)
    return c


# =========================================================================== #
# 1. Title
# =========================================================================== #
s = new_slide(None, None, bg="bg_title.png")
text(s, 0.7, 1.15, 6.4, 0.35, "PROJECT DEMO  ·  DATA ANALYTICS", size=14, bold=True, color=CYAN)
t = s.shapes.add_textbox(Inches(0.7), Inches(1.6), Inches(6.4), Inches(2.3))
t.name = "Title"
tf = t.text_frame
tf.word_wrap = True
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
p = tf.paragraphs[0]
for part, col in [("Online Retail Sales ", WHITE), ("& Customer Behaviour ", VIOLET), ("Analysis", PINK)]:
    r = p.add_run()
    r.text = part
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(44), True, rgb(col)
text(s, 0.7, 4.05, 6.3, 0.9, f"Turning {log['raw_rows']:,} real transactions into sales, customer and strategy insights",
     size=18, color=BODY)
for i, (lbl, col) in enumerate([("🐍 Python", CYAN), ("🐼 Pandas", VIOLET), ("📊 Plotly", PINK), ("⚡ Streamlit", AMBER)]):
    b = box(s, 0.7 + i * 1.55, 5.15, 1.4, 0.48, fill=col, line=col, radius=0.5, fill_alpha=14)
    text(s, 0.7 + i * 1.55, 5.15, 1.4, 0.48, lbl, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE, font=FONT)
text(s, 0.7, 6.2, 6.4, 0.4, [[("Presented by ", {"color": MUTED}), ("Pragati", {"bold": True, "color": WHITE}),
                              ("   ·   Dataset: UCI Online Retail", {"color": MUTED})]], size=14)
picture(s, ASSETS / "hero.png", 7.55, 1.35, 5.2, accent=VIOLET, name="Dashboard screenshot")
notes(s, "Good morning. My project is Online Retail Sales and Customer Behaviour Analysis. "
         "I took about 5.4 lakh real transactions from a UK online gift retailer, cleaned them with Pandas, analysed "
         "sales, products, customers and returns, and built an interactive dashboard called RetailLens using Plotly and Streamlit.")

# =========================================================================== #
# 2. Problem & objectives
# =========================================================================== #
s = new_slide("01 · The challenge", "A year of raw sales data, but no clear picture")
c = box(s, 0.6, 1.8, 4.6, 4.95, name="Problem card")
glow(c, VIOLET, 8, 25)
text(s, 0.95, 2.1, 4.0, 0.35, "THE PROBLEM", size=12, bold=True, color=PINK)
text(s, 0.95, 2.5, 3.95, 2.2, "An online gift retailer has a full year of transactions, but can't easily see what sells, "
     "who buys, when they buy, or what comes back.", size=18, color=WHITE)
text(s, 0.95, 4.75, 4.0, 0.35, "THE GOAL", size=12, bold=True, color=CYAN)
text(s, 0.95, 5.15, 3.95, 1.4, "Clean the data, analyse it, and deliver an interactive dashboard with clear business actions.",
     size=15, color=BODY)
objs = [("📈", "Sales trends", "Monthly, daily, weekday and hourly revenue patterns", CYAN),
        ("📦", "Popular products", "Best-sellers by revenue and units, and what's bought together", VIOLET),
        ("👥", "Customer segments", "RFM segmentation, cohort retention, top customers", PINK),
        ("↩️", "Returns & cancellations", "Which products come back and how much revenue is lost", AMBER)]
for i, (em, h, d, col) in enumerate(objs):
    x = 5.55 + (i % 2) * 3.62
    y = 1.8 + (i // 2) * 2.55
    box(s, x, y, 3.47, 2.4, name=f"Objective {i + 1}")
    icon(s, x + 0.3, y + 0.3, 0.7, em, col)
    text(s, x + 0.3, y + 1.15, 2.95, 0.4, h, size=18, bold=True, color=WHITE)
    text(s, x + 0.3, y + 1.58, 2.95, 0.75, d, size=14, color=BODY)
notes(s, "The business has the data but no insight. My four objectives were sales trends, popular products, "
         "customer segments, and returns and cancellations, exactly as given in the project brief.")

# =========================================================================== #
# 3. Dataset
# =========================================================================== #
s = new_slide("02 · The data", "Real transactions from a UK online gift shop")
stats = [(f"{log['raw_rows']:,}", "transactions", "one row per product line", CYAN),
         (f"{n_customers_raw:,}", "customers", "most are wholesalers", VIOLET),
         (f"{n_countries}", "countries", "UK plus export markets", PINK),
         ("13", "months", "1 Dec 2010 – 9 Dec 2011", AMBER)]
for i, (v, l, sub, col) in enumerate(stats):
    stat_card(s, 0.6 + i * 3.1, 1.8, 2.9, 1.95, v, l, col, sub, vsize=36, name=f"Stat {l}")
text(s, 0.6, 4.05, 6, 0.35, "8 FIELDS PER TRANSACTION", size=12, bold=True, color=CYAN)
fields = [("InvoiceNo", "order ID (C = cancelled)"), ("StockCode", "product code"),
          ("Description", "product name"), ("Quantity", "units per line"),
          ("InvoiceDate", "date and time"), ("UnitPrice", "price in £"),
          ("CustomerID", "customer number"), ("Country", "customer's country")]
for i, (f, d) in enumerate(fields):
    x = 0.6 + (i % 4) * 3.1
    y = 4.45 + (i // 4) * 0.95
    box(s, x, y, 2.9, 0.8, name=f"Field {f}")
    text(s, x + 0.25, y + 0.12, 2.5, 0.3, f, size=15, bold=True, color=WHITE)
    text(s, x + 0.25, y + 0.44, 2.5, 0.3, d, size=12, color=MUTED)
text(s, 0.6, 6.45, 12, 0.3, "Source: UCI Machine Learning Repository, Online Retail dataset (ID 352). Public, free to download.",
     size=11, color=MUTED)
notes(s, f"The dataset is public, from the UCI Machine Learning Repository. It has {log['raw_rows']:,} rows and 8 columns: "
         "invoice, product, quantity, price, date, customer and country. Invoices starting with C are cancellations.")

# =========================================================================== #
# 4. Methodology
# =========================================================================== #
s = new_slide("03 · Approach", "From raw Excel file to dashboard in five steps")
steps = [("01", "📥", "Load", "Read the Excel file into a Pandas DataFrame", CYAN),
         ("02", "🧹", "Clean", "Remove duplicates; flag cancellations, invalid rows and fees", VIOLET),
         ("03", "🧮", "Engineer", "Revenue = Qty × Price; add month, weekday and hour", PINK),
         ("04", "🧠", "Analyse", "Trends, products, RFM, basket analysis, cohorts", AMBER),
         ("05", "📊", "Visualise", "Interactive Streamlit + Plotly dashboard", GREEN)]
for i, (n, em, h, d, col) in enumerate(steps):
    x = 0.6 + i * 2.49
    box(s, x, 1.85, 2.15, 3.35, name=f"Step {n}")
    text(s, x + 0.25, 2.05, 1.0, 0.3, n, size=14, bold=True, color=col)
    icon(s, x + 0.25, 2.45, 0.75, em, col)
    text(s, x + 0.25, 3.35, 1.75, 0.4, h, size=19, bold=True, color=WHITE)
    text(s, x + 0.25, 3.8, 1.7, 1.35, d, size=14, color=BODY)
    if i < 4:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.2), Inches(3.35), Inches(0.24), Inches(0.32))
        a.fill.solid()
        a.fill.fore_color.rgb = rgb(col)
        a.line.fill.background()
        a.name = f"Arrow {i + 1}"
tools = [("🐍", "Python 3.13", "core language", CYAN), ("🐼", "Pandas", "cleaning & analysis", VIOLET),
         ("📊", "Plotly", "interactive charts", PINK), ("⚡", "Streamlit", "web dashboard", AMBER)]
for i, (em, h, d, col) in enumerate(tools):
    x = 0.6 + i * 3.1
    box(s, x, 5.5, 2.9, 1.2, name=f"Tool {h}")
    icon(s, x + 0.25, 5.75, 0.7, em, col)
    text(s, x + 1.15, 5.78, 1.7, 0.35, h, size=16, bold=True, color=WHITE)
    text(s, x + 1.15, 6.15, 1.7, 0.35, d, size=13, color=MUTED)
notes(s, "My pipeline has five steps: load, clean, engineer features, analyse, and visualise. "
         "retail.py does loading and cleaning, charts.py and advanced.py do the analysis, and dashboard.py is the Streamlit app.")

# =========================================================================== #
# 5. Data cleaning
# =========================================================================== #
s = new_slide("04 · Data cleaning", "Cleaning kept 522,555 trustworthy sales rows", accent=PINK)
box(s, 0.6, 1.8, 7.2, 4.95, name="Cleaning chart card")
text(s, 0.95, 2.0, 6.5, 0.4, "Rows removed or set aside, by rule", size=16, bold=True, color=WHITE)
cats = ["Cancellations (C invoices)", "Duplicates", "Invalid qty / price", "Fees & postage", "Reversed bulk errors"]
vals = [log["cancellations"], log["duplicates_removed"], log["invalid_rows"], log["non_product_rows"],
        log["reversed_bulk_rows"]]
bar_chart(s, 0.85, 2.45, 6.75, 4.15, cats, vals, [RED, VIOLET, AMBER, CYAN, PINK], horizontal=True,
          name="Cleaning chart")
stat_card(s, 8.1, 1.8, 2.2, 1.55, f"{log['raw_rows'] / 1000:.0f}k", "raw rows", MUTED, vsize=30)
stat_card(s, 10.53, 1.8, 2.2, 1.55, f"{log['clean_sales_rows'] / 1000:.0f}k", "clean sales", GREEN, vsize=30)
c = box(s, 8.1, 3.6, 4.63, 2.0, line=AMBER, name="Error callout")
glow(c, AMBER, 8, 30)
text(s, 8.4, 3.8, 4.1, 0.35, "🔍  CAUGHT A DATA-ENTRY ERROR", size=12, bold=True, color=AMBER)
text(s, 8.4, 4.2, 4.1, 1.3, "An order of 80,995 × Paper Craft Little Birdie (£168k) was cancelled the same day. "
     "Left in, it would have been the #1 product.", size=14, color=WHITE)
box(s, 8.1, 5.8, 4.63, 0.95, name="Guest note")
text(s, 8.4, 5.93, 4.1, 0.75, f"{log['missing_customer_id']:,} rows had no CustomerID: kept for sales totals, "
     "excluded from customer analysis.", size=13, color=BODY)
notes(s, "Cancellations were kept separately so I could analyse returns, not just deleted. "
         "I also found a data-entry error: an 80,995-unit order cancelled the same day. Without catching it, "
         "a cancelled order would have shown up as the best-selling product.")

# =========================================================================== #
# 6. KPIs
# =========================================================================== #
s = new_slide("05 · Results at a glance", "£9.97M in sales from 19,770 orders in one year")
kp = [("💷", "Total revenue", money(k["Revenue"]), "net sales after cleaning", CYAN),
      ("🧾", "Orders", f"{k['Orders']:,}", "unique invoices", VIOLET),
      ("👥", "Customers", f"{k['Customers']:,}", f"{repeat:.0f}% bought more than once", PINK),
      ("🛒", "Avg order value", f"£{k['Avg Order Value']:,.0f}", "revenue ÷ orders", AMBER),
      ("📦", "Units sold", f"{k['Units Sold'] / 1e6:.2f}M", "items shipped", GREEN),
      ("↩️", "Cancellation rate", f"{k['Cancellation Rate']:.1f}%", f"{money(k['Cancelled Value'])} cancelled", RED)]
for i, (em, l, v, sub, col) in enumerate(kp):
    x = 0.6 + (i % 3) * 4.1
    y = 1.8 + (i // 3) * 2.55
    c = box(s, x, y, 3.88, 2.35, name=f"KPI {l}")
    icon(s, x + 0.3, y + 0.3, 0.65, em, col)
    text(s, x + 1.15, y + 0.42, 2.6, 0.4, l, size=16, bold=True, color=BODY)
    text(s, x + 0.3, y + 1.0, 3.4, 0.8, v, size=44, bold=True, color=col)
    text(s, x + 0.3, y + 1.82, 3.4, 0.35, sub, size=13, color=MUTED)
notes(s, "Headline numbers: about 10 million pounds of sales, nearly 20 thousand orders, 4,333 customers, "
         "an average order of about 500 pounds, because many customers are wholesalers, and a 6.3% cancellation rate.")

# =========================================================================== #
# 7. Sales trends
# =========================================================================== #
s = new_slide("06 · Sales trends", "Sales climb from September and peak in November")
box(s, 0.6, 1.8, 8.2, 4.95, name="Trend chart card")
text(s, 0.95, 2.0, 7.5, 0.4, "Monthly revenue (£)", size=16, bold=True, color=WHITE)
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
labels = [MON[int(m[5:]) - 1] + (f" '{m[2:4]}" if m[5:] == "12" else "") for m in monthly.index]
cols = [VIOLET] * len(monthly)
cols[list(monthly.index).index("2011-11")] = AMBER
cols[-1] = "4B4870"
mchart = bar_chart(s, 0.8, 2.45, 7.85, 4.1, labels, monthly.values, cols, label_fmt='0.00,,"M"',
                   axis_fmt='£0.0,,"M"', name="Monthly revenue chart")
mchart.plots[0].data_labels.font.size = Pt(11)
text(s, 6.2, 2.05, 2.4, 0.3, "Dec 11 = 1–9 Dec only", size=11, color=MUTED, align=PP_ALIGN.RIGHT)
ins = [("🎄", "Peak: November 2011", f"{money(monthly['2011-11'])}, nearly 3× the quietest month", AMBER),
       ("📈", f"Sep–Nov = {sepnov:.0f}% of the year", "Wholesalers stock up for Christmas", CYAN),
       ("⏰", f"{peak_day}s at {peak_hr}:00", "Busiest day and hour; no Saturday trading", PINK)]
for i, (em, h, d, col) in enumerate(ins):
    y = 1.8 + i * 1.7
    box(s, 9.1, y, 3.63, 1.55, name=f"Trend insight {i + 1}")
    icon(s, 9.35, y + 0.25, 0.6, em, col)
    text(s, 10.15, y + 0.22, 2.45, 0.6, h, size=15, bold=True, color=WHITE)
    text(s, 10.15, y + 0.85, 2.45, 0.6, d, size=13, color=BODY)
notes(s, "Revenue is steady at 500 to 750 thousand a month, then rises sharply from September and peaks in November "
         "at 1.45 million. September to November is over a third of the year. December 2011 looks low only because "
         "the data stops on 9 December. Most orders come in on weekdays around midday.")

# =========================================================================== #
# 8. Products
# =========================================================================== #
s = new_slide("07 · Products", "Cheap decorative gifts drive the revenue")
box(s, 0.6, 1.8, 8.2, 4.95, name="Products chart card")
text(s, 0.95, 2.0, 7.5, 0.4, "Top 8 products by revenue (£)", size=16, bold=True, color=WHITE)
top8 = prod_rev.head(8)
bar_chart(s, 0.85, 2.45, 7.8, 4.15, [n.title()[:34] for n in top8.index], top8.values,
          [AMBER] + [VIOLET] * 7, horizontal=True, label_fmt='£#,##0,"k"', name="Top products chart")
pi = [("⭐", "#1 by revenue", f"{prod_rev.index[0].title()}: {money(prod_rev.iloc[0])}", AMBER),
      ("📦", "#1 by units", f"{prod_qty.index[0].title()}: {prod_qty.iloc[0] / 1000:.0f}k units", CYAN),
      ("💷", f"{cheap_share:.0f}% of revenue", "comes from items priced under £5", PINK)]
for i, (em, h, d, col) in enumerate(pi):
    y = 1.8 + i * 1.7
    box(s, 9.1, y, 3.63, 1.55, name=f"Product insight {i + 1}")
    icon(s, 9.35, y + 0.25, 0.6, em, col)
    text(s, 10.15, y + 0.22, 2.45, 0.4, h, size=15, bold=True, color=WHITE)
    text(s, 10.15, y + 0.62, 2.45, 0.85, d, size=13, color=BODY)
notes(s, "The top product by revenue is the Regency Cakestand. By volume it's cheap items like the World War 2 gliders, "
         "bought in bulk. Most revenue comes from low-priced decorative gifts.")

# =========================================================================== #
# 9. Bought together
# =========================================================================== #
s = new_slide("08 · Recommendation engine", "What customers buy together", accent=PINK)
box(s, 0.6, 1.8, 6.65, 4.95, name="Recommendations card")
text(s, 0.95, 2.0, 6.0, 0.4, "Bought with Regency Cakestand 3 Tier (% of baskets)", size=16, bold=True, color=WHITE)
bar_chart(s, 0.85, 2.45, 6.25, 3.8, [p.title().replace(" And ", " & ")[:34] for p in rec["Product"]], rec["Confidence %"].round(0).values,
          [PINK if l >= 3 else CYAN for l in rec["Lift"]], horizontal=True, label_fmt='0"%"', name="Recommendations chart")
text(s, 0.95, 6.3, 6.0, 0.3, "Pink = lift above 3×. The dashboard does this for any product.", size=11, color=MUTED)
c = box(s, 7.55, 1.8, 5.18, 2.15, line=PINK, name="Example callout")
glow(c, PINK, 8, 30)
text(s, 7.85, 1.98, 4.6, 0.3, "EXAMPLE", size=12, bold=True, color=PINK)
text(s, 7.85, 2.3, 1.7, 0.8, f"{rec_top['Confidence %']:.0f}%", size=40, bold=True, color=WHITE)
text(s, 9.45, 2.38, 3.1, 1.4, f"of Regency Cakestand baskets also contain the {rec_top['Product'].title()}",
     size=14, color=BODY)
text(s, 7.85, 3.3, 4.6, 0.4, [[("Lift ", {"color": BODY}), (f"{rec_top['Lift']:.1f}×", {"bold": True, "color": AMBER}),
                               (" = bought together far more than by chance", {"color": BODY})]], size=14)
defs = [("Confidence", "P(B | A): share of A-baskets that also contain B", CYAN),
        ("Lift", "Confidence ÷ P(B). Above 1 means a real link", AMBER)]
for i, (h, d, col) in enumerate(defs):
    y = 4.2 + i * 0.95
    box(s, 7.55, y, 5.18, 0.8, name=f"Definition {h}")
    text(s, 7.85, y + 0.12, 1.45, 0.55, h, size=15, bold=True, color=col, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 9.3, y + 0.12, 3.3, 0.55, d, size=13, color=BODY, anchor=MSO_ANCHOR.MIDDLE)
text(s, 7.55, 6.2, 5.18, 0.5, [[("Use it for: ", {"bold": True, "color": WHITE}),
                               ("bundles · “you may also like” · shelf placement", {"color": BODY})]], size=14)
notes(s, "I built a small recommendation engine. I make an invoice-by-product matrix and multiply it by its transpose "
         "to count how often products appear together. Confidence is the chance B is in the basket given A. Lift compares "
         "that with chance. Regency Cakestand buyers are about five times more likely to also buy the matching teacups.")

# =========================================================================== #
# 10. Customers (RFM)
# =========================================================================== #
s = new_slide("09 · Customers", "A quarter of customers bring two-thirds of revenue", accent=VIOLET)
box(s, 0.6, 1.8, 8.2, 4.95, name="Segments chart card")
text(s, 0.95, 2.0, 7.5, 0.4, "Share of revenue by RFM segment (%)", size=16, bold=True, color=WHITE)
segcols = [AMBER if n == "Champions" else (RED if n in ("At Risk", "Can't Lose Them") else VIOLET) for n in seg.index]
bar_chart(s, 0.85, 2.45, 7.8, 3.8, list(seg.index), seg["Share"].round(1).values, segcols, horizontal=True,
          label_fmt='0.0"%"', name="Segment chart")
text(s, 0.95, 6.27, 7.6, 0.35, "RFM = Recency, Frequency, Monetary, each scored 1–5. Red = At Risk segments to win back.",
     size=11, color=MUTED)
cs_ = [(f"{champ_cust:.0f}% → {champ_rev:.0f}%", "Champions", "share of customers → share of revenue", AMBER),
       (f"{top20:.0f}%", "Top 20% of customers", "share of all revenue (Pareto)", PINK),
       (f"{repeat:.0f}%", "Repeat customers", "ordered more than once", CYAN)]
for i, (v, l, sub, col) in enumerate(cs_):
    y = 1.8 + i * 1.7
    box(s, 9.1, y, 3.63, 1.55, name=f"Customer stat {i + 1}")
    text(s, 9.4, y + 0.15, 3.1, 0.55, v, size=28, bold=True, color=col)
    text(s, 9.4, y + 0.72, 3.1, 0.35, l, size=15, bold=True, color=WHITE)
    text(s, 9.4, y + 1.08, 3.1, 0.35, sub, size=12, color=MUTED)
notes(s, "RFM scores each customer on recency, frequency and monetary value. Champions are only about a quarter of "
         "customers but bring 68% of revenue. At Risk customers used to buy a lot but have stopped, so they are the "
         "target for win-back campaigns. The dashboard also has a cohort retention heatmap and individual customer profiles.")

# =========================================================================== #
# 11. Countries
# =========================================================================== #
s = new_slide("10 · Countries", "UK dominates, but export customers order bigger", accent=AMBER)
box(s, 0.6, 1.8, 8.2, 4.95, name="Countries chart card")
text(s, 0.95, 2.0, 7.5, 0.4, "Top 8 export markets by revenue (£)", size=16, bold=True, color=WHITE)
t8 = intl.head(8)
bar_chart(s, 0.85, 2.45, 7.8, 4.15, list(t8.index), t8["Revenue"].values, [AMBER] + [CYAN] * 7, horizontal=True,
          label_fmt='£#,##0,"k"', name="Export markets chart")
stat_card(s, 9.1, 1.8, 3.63, 1.55, f"{uk_share:.0f}%", "of revenue from the UK", VIOLET, vsize=30)
box(s, 9.1, 3.5, 3.63, 3.25, name="Order value comparison")
text(s, 9.4, 3.7, 3.1, 0.35, "AVERAGE ORDER VALUE", size=12, bold=True, color=AMBER)
for i, (lbl, v, col) in enumerate([("United Kingdom", aov_uk, BODY), ("All export markets", aov_intl, CYAN),
                                    ("Netherlands", aov_nl, AMBER)]):
    y = 4.15 + i * 0.82
    text(s, 9.4, y, 1.9, 0.6, lbl, size=14, color=BODY, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 11.1, y, 1.4, 0.6, f"£{v:,.0f}", size=24, bold=True, color=col, align=PP_ALIGN.RIGHT,
         anchor=MSO_ANCHOR.MIDDLE)
notes(s, "85% of revenue is from the UK, but export customers place much bigger orders: around 800 pounds versus "
         "around 470 in the UK, and over 3,000 for the Netherlands. They are mostly wholesalers, which is a growth opportunity.")

# =========================================================================== #
# 12. Dashboard showcase
# =========================================================================== #
s = new_slide("11 · The dashboard", "RetailLens: an interactive analytics dashboard", accent=VIOLET)
picture(s, ASSETS / "podium.png", 0.6, 1.8, 6.3, accent=VIOLET, name="Overview screenshot")
feats = [("🏅", "Hall of Fame", "medal podiums and health gauges", AMBER),
         ("▶️", "Animated charts", "product race and country bubbles", CYAN),
         ("🛍️", "Recommender", "frequently bought together", PINK),
         ("📆", "Cohorts", "do new customers come back?", VIOLET),
         ("🚀", "Strategy Lab", "what-if revenue simulator", GREEN),
         ("🎛️", "Live filters", "date, region and country", BLUE)]
for i, (em, h, d, col) in enumerate(feats):
    x = 7.25 + (i % 2) * 2.79
    y = 1.8 + (i // 2) * 1.37
    box(s, x, y, 2.69, 1.22, name=f"Feature {h}")
    icon(s, x + 0.2, y + 0.25, 0.55, em, col)
    text(s, x + 0.9, y + 0.2, 1.7, 0.45, h, size=14, bold=True, color=WHITE)
    text(s, x + 0.9, y + 0.62, 1.7, 0.55, d, size=11, color=MUTED)
text(s, 0.6, 5.95, 6.3, 0.75, [[("Run it: ", {"bold": True, "color": WHITE}),
                                ("py -m streamlit run dashboard.py", {"font": "Consolas", "color": CYAN})]], size=14)
text(s, 7.25, 6.0, 5.48, 0.6, "7 tabs · 25+ interactive charts · one-click HTML report",
     size=13, color=BODY)
notes(s, "Now the dashboard, RetailLens. It has seven tabs and over 25 interactive charts, with filters for date, region "
         "and country. I'll show it live in a moment: the hall of fame, the animated charts, the recommender and the Strategy Lab.")

# =========================================================================== #
# 13. Strategy Lab
# =========================================================================== #
s = new_slide("12 · Strategy Lab", f"Five actions could add {money(gain)} (+{gain / k['Revenue'] * 100:.1f}%)", accent=GREEN)
box(s, 0.6, 1.8, 6.45, 4.95, name="Revenue bridge card")
text(s, 0.95, 2.0, 5.9, 0.4, "Revenue bridge (£)", size=16, bold=True, color=WHITE)
short = {"🛒 Bigger baskets (AOV up)": "Bundles", "🔁 Win back At-Risk customers": "Win-back",
         "↩️ Fewer cancellations": "Returns", "🌍 International expansion": "Export",
         "💎 Grow Potential Loyalists": "Loyalty"}
wcats, wbase, wval, run = [f"Today\n{money(k['Revenue'])}"], [0.0], [float(k["Revenue"])], float(k["Revenue"])
for r in levers.itertuples():
    wcats.append(f"{short[r.Lever]}\n+{money(r.Gain)}"); wbase.append(run); wval.append(float(r.Gain)); run += float(r.Gain)
wcats.append(f"Projected\n{money(run)}"); wbase.append(0.0); wval.append(run)
cd = CategoryChartData()
cd.categories = wcats
cd.add_series("Base", wbase)
cd.add_series("Value", wval)
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, Inches(0.8), Inches(2.45), Inches(6.05), Inches(3.75), cd)
gf.name = "Revenue bridge chart"
wc = gf.chart
style_chart(wc, False, '[>=1000000]£0.00,,"M";+£0,"k"', '£0.0,,"M"')
wc.plots[0].data_labels.position = XL_LABEL_POSITION.INSIDE_END   # outside-end corrupts stacked charts
wc.plots[0].gap_width = 35
wc.plots[0].overlap = 100
wc.value_axis.minimum_scale = 9.0e6
wc.value_axis.maximum_scale = 11.4e6
b_ser, v_ser = wc.plots[0].series
b_ser.format.fill.background()
b_ser.data_labels.show_value = False
b_ser.data_labels.font.color.rgb = rgb(CARD)
for i in range(len(wcats)):
    pt = v_ser.points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = rgb(PINK if i in (0, len(wcats) - 1) else GREEN)
wc.plots[0].has_data_labels = False   # values are shown in the category labels instead
dl = v_ser.data_labels
dl.show_value = False
dl.number_format = '[>=1000000]£0.00,,"M";+£0,"k"'
dl.number_format_is_linked = False
dl.position = XL_LABEL_POSITION.INSIDE_END
dl.font.size = Pt(11)
dl.font.bold = True
dl.font.color.rgb = rgb(BG)
text(s, 0.95, 6.3, 5.9, 0.3, "Each slider applies a % to a real baseline. Directional estimates, not a forecast.",
     size=11, color=MUTED)
text(s, 7.35, 1.8, 5.4, 0.35, "RANKED ACTION PLAN (default sliders)", size=12, bold=True, color=GREEN)
acts = {"🛒 Bigger baskets (AOV up)": "Bundle bought-together products (+5% order value)",
        "🔁 Win back At-Risk customers": "Win-back emails to 25% of At-Risk customers",
        "↩️ Fewer cancellations": "Fix the most-returned products (−30% cancellations)",
        "🌍 International expansion": "Target wholesale buyers abroad (+10%)",
        "💎 Grow Potential Loyalists": "Loyalty programme for new buyers (+30% spend)"}
for i, r in enumerate(levers.itertuples()):
    y = 2.25 + i * 0.86
    box(s, 7.35, y, 5.38, 0.74, name=f"Action {i + 1}")
    text(s, 7.55, y, 0.45, 0.74, str(i + 1), size=20, bold=True, color=GREEN, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 8.0, y + 0.08, 3.5, 0.6, r.Lever[2:].strip(), size=14, bold=True, color=WHITE)
    text(s, 8.0, y + 0.4, 3.6, 0.3, acts[r.Lever], size=11, color=MUTED)
    text(s, 11.3, y, 1.25, 0.74, f"+{money(r.Gain)}", size=16, bold=True, color=GREEN, align=PP_ALIGN.RIGHT,
         anchor=MSO_ANCHOR.MIDDLE)
notes(s, f"Finally, the Strategy Lab turns the analysis into decisions. Each slider is a business action, and the "
         f"waterfall shows its impact. With the default settings revenue goes from {money(k['Revenue'])} to "
         f"{money(k['Revenue'] + gain)}, and the biggest lever is bigger baskets through product bundles.")

# =========================================================================== #
# 14. Conclusion & future scope
# =========================================================================== #
s = new_slide("13 · Conclusion", "What we learned, and what comes next")
text(s, 0.6, 1.8, 6, 0.35, "KEY TAKEAWAYS", size=12, bold=True, color=CYAN)
take = [("Seasonality rules", f"Sep–Nov brings {sepnov:.0f}% of sales, so plan stock and marketing early"),
        ("Protect the Champions", f"{champ_cust:.0f}% of customers bring {champ_rev:.0f}% of revenue"),
        ("Bundles grow baskets", "Market-basket pairs show what to sell together"),
        ("Exports order bigger", f"£{aov_intl:,.0f} vs £{aov_uk:,.0f} average order, so grow wholesale abroad")]
for i, (h, d) in enumerate(take):
    y = 2.25 + i * 1.12
    box(s, 0.6, y, 6.6, 0.98, name=f"Takeaway {i + 1}")
    text(s, 0.85, y, 0.6, 0.98, f"0{i + 1}", size=22, bold=True, color=CYAN, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 1.55, y + 0.14, 5.5, 0.4, h, size=16, bold=True, color=WHITE)
    text(s, 1.55, y + 0.52, 5.5, 0.4, d, size=13, color=BODY)
text(s, 7.6, 1.8, 5, 0.35, "FUTURE SCOPE", size=12, bold=True, color=PINK)
fut = [("🔮", "Sales forecasting", "Prophet / ARIMA for next season", PINK),
       ("🤖", "ML clustering", "K-Means on RFM features", VIOLET),
       ("🗄️", "Live database", "connect to real-time orders", CYAN),
       ("📧", "Automated campaigns", "trigger win-back emails", AMBER)]
for i, (em, h, d, col) in enumerate(fut):
    y = 2.25 + i * 1.12
    box(s, 7.6, y, 5.13, 0.98, name=f"Future {i + 1}")
    icon(s, 7.82, y + 0.17, 0.64, em, col)
    text(s, 8.7, y + 0.14, 3.9, 0.4, h, size=16, bold=True, color=WHITE)
    text(s, 8.7, y + 0.52, 3.9, 0.4, d, size=13, color=BODY)
notes(s, "To conclude: sales are highly seasonal, a small group of Champions drives most revenue, bundles can grow "
         "basket size, and export wholesalers are a growth opportunity. Future work: forecasting, ML clustering, a live "
         "database connection and automated campaigns.")

# =========================================================================== #
# 15. Thank you
# =========================================================================== #
s = new_slide(None, None, bg="bg_title.png")
orb = box(s, SW / 2 - 0.8, 1.2, 1.6, 1.6, fill=VIOLET, line=CYAN, shape=MSO_SHAPE.OVAL, fill_alpha=22, line_w=2)
glow(orb, VIOLET, 22, 55)
text(s, SW / 2 - 0.8, 1.2, 1.6, 1.6, "🛍️", size=54, font=EMOJI, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
t = s.shapes.add_textbox(Inches(1), Inches(3.15), Inches(SW - 2), Inches(1.2))
t.name = "Title"
tf = t.text_frame
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
p = tf.paragraphs[0]
p.alignment = PP_ALIGN.CENTER
for part, col in [("Thank you", WHITE), ("!", PINK)]:
    r = p.add_run()
    r.text = part
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(60), True, rgb(col)
text(s, 1, 4.45, SW - 2, 0.6, "Questions? Next: live demo of the RetailLens dashboard", size=22, color=BODY,
     align=PP_ALIGN.CENTER)
for i, (lbl, col) in enumerate([("📊 25+ charts", CYAN), ("🛍️ Recommender", PINK), ("🚀 Strategy Lab", GREEN)]):
    x = SW / 2 - 3.0 + i * 2.1
    box(s, x, 5.5, 1.9, 0.5, fill=col, line=col, radius=0.5, fill_alpha=14)
    text(s, x, 5.5, 1.9, 0.5, lbl, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Thank you. I'm happy to take questions, and I'll now switch to the live dashboard.")

assert counter[0] == TOTAL, counter[0]
prs.core_properties.title = "Online Retail Sales & Customer Behaviour Analysis"
prs.core_properties.subject = "Project demo"
prs.save(OUT)
print("Saved", OUT)
