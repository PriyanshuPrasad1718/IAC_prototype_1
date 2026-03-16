import streamlit as st
import pandas as pd
from datetime import date
import io

st.set_page_config(page_title="IAC Quotation Generator", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Space+Mono:wght@400;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3, h4 { font-family: 'Space Mono', monospace !important; }
.main .block-container { max-width: 1100px; padding-top: 2rem; }
div[data-testid="stMetric"] {
    background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
    padding: 16px 20px; border-radius: 12px; color: white;
}
div[data-testid="stMetric"] label { color: #94a3b8 !important; }
div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #38bdf8 !important; font-family: 'Space Mono', monospace !important; }
.quote-header {
    background: linear-gradient(135deg, #0f2027 0%, #203a43 50%, #2c5364 100%);
    padding: 2rem 2.5rem; border-radius: 16px; margin-bottom: 1.5rem; color: white;
}
.quote-header h1 { color: #38bdf8; margin: 0 0 0.25rem 0; font-size: 1.8rem; }
.quote-header p { color: #94a3b8; margin: 0; font-size: 0.95rem; }
section[data-testid="stSidebar"] { background: #0f172a; }
section[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stMultiSelect label { color: #38bdf8 !important; font-weight: 700; }
.outsource-box {
    background: #fef3c7; border-left: 4px solid #f59e0b; padding: 12px 16px;
    border-radius: 6px; margin: 4px 0 8px 0; color: #92400e; font-size: 0.9rem;
}
</style>
""", unsafe_allow_html=True)


def is_outsourced(val):
    """Return True if the test is outsourced based on Outside Lab column."""
    if pd.isna(val):
        return False
    v = str(val).strip().lower()
    if v in ("", "no", "n/a", "n/a – carryover", "n/a  – carryover"):
        return False
    return True


def get_outside_lab_name(val):
    """Return the outside lab name for display."""
    if pd.isna(val):
        return ""
    return str(val).strip()


# ── PDF Generation ──────────────────────────────────────────────────────────
def generate_pdf(oem, components, line_items, grand_total):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter,
                            leftMargin=0.6*inch, rightMargin=0.6*inch,
                            topMargin=0.5*inch, bottomMargin=0.6*inch)
    styles = getSampleStyleSheet()
    story = []

    DARK = colors.HexColor("#0f2027")
    ACCENT = colors.HexColor("#2c5364")
    BLUE = colors.HexColor("#38bdf8")
    LIGHT_BG = colors.HexColor("#f0f4f8")
    WHITE = colors.white
    AMBER = colors.HexColor("#f59e0b")

    s_title = ParagraphStyle("Title2", parent=styles["Title"], fontSize=22,
                             textColor=DARK, spaceAfter=2, fontName="Helvetica-Bold")
    s_normal = ParagraphStyle("Norm", parent=styles["Normal"], fontSize=9,
                              leading=13, fontName="Helvetica")
    s_bold = ParagraphStyle("Bold9", parent=s_normal, fontName="Helvetica-Bold")
    s_comment = ParagraphStyle("Comment", parent=s_normal, fontSize=8.5,
                               textColor=colors.HexColor("#475569"),
                               leftIndent=10, fontName="Helvetica-Oblique")
    s_outsource = ParagraphStyle("Outsource", parent=s_normal, fontSize=8.5,
                                  textColor=colors.HexColor("#92400e"),
                                  leftIndent=10, fontName="Helvetica-Oblique")
    s_section = ParagraphStyle("Sec", parent=styles["Heading2"], fontSize=13,
                               textColor=DARK, fontName="Helvetica-Bold",
                               spaceBefore=18, spaceAfter=6)
    s_total_label = ParagraphStyle("TotL", parent=s_normal, fontSize=12,
                                   fontName="Helvetica-Bold", textColor=WHITE)
    s_total_val = ParagraphStyle("TotV", parent=s_normal, fontSize=16,
                                 fontName="Helvetica-Bold", textColor=BLUE,
                                 alignment=TA_RIGHT)

    # Header banner
    header_data = [[
        Paragraph("IAC QUOTATION", ParagraphStyle("H", parent=s_title, textColor=WHITE, fontSize=18)),
        Paragraph(date.today().strftime("%B %d, %Y"),
                  ParagraphStyle("D", parent=s_normal, textColor=colors.HexColor("#94a3b8"),
                                 alignment=TA_RIGHT, fontSize=10))
    ]]
    header_table = Table(header_data, colWidths=[4*inch, 3*inch])
    header_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), DARK),
        ("TEXTCOLOR", (0, 0), (-1, -1), WHITE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
        ("LEFTPADDING", (0, 0), (0, 0), 16),
        ("RIGHTPADDING", (-1, -1), (-1, -1), 16),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 14))

    # Info row
    info_data = [[
        Paragraph(f"<b>OEM:</b> {oem}", s_normal),
        Paragraph(f"<b>Component(s):</b> {', '.join(components)}", s_normal),
        Paragraph(f"<b>Items:</b> {len(line_items)}", s_normal),
    ]]
    info_table = Table(info_data, colWidths=[2.2*inch, 3.3*inch, 1.5*inch])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 16))

    # Line-item table
    story.append(Paragraph("Quotation Details", s_section))

    col_widths = [1.5*inch, 1.8*inch, 1.2*inch, 0.8*inch, 0.8*inch, 0.9*inch]
    header_row = [
        Paragraph("<b>Component</b>", s_bold),
        Paragraph("<b>Test / Method</b>", s_bold),
        Paragraph("<b>Chamber</b>", s_bold),
        Paragraph("<b>Setup</b>", s_bold),
        Paragraph("<b>Samples</b>", s_bold),
        Paragraph("<b>Subtotal</b>", s_bold),
    ]
    table_data = [header_row]
    row_meta = []  # track type of each row after header: "data", "comment", "outsource"

    for item in line_items:
        outsourced = item.get("outsourced", False)
        test_method = f"{item['Test Name']}"
        if item.get("Method"):
            test_method += f"<br/><font size=7 color='#64748b'>{item['Method']}</font>"

        if outsourced:
            lab_name = item.get("outside_lab", "Outside Lab")
            row = [
                Paragraph(str(item["Component"]), s_normal),
                Paragraph(test_method, s_normal),
                Paragraph("—", s_normal),
                Paragraph("—", s_normal),
                Paragraph("—", s_normal),
                Paragraph("<b>OUTSOURCED</b>", ParagraphStyle("OS", parent=s_normal,
                           textColor=colors.HexColor("#f59e0b"), fontName="Helvetica-Bold")),
            ]
            table_data.append(row)
            row_meta.append("data")
            # Outsource note row
            note = f"Outsourced to: {lab_name}. Prices not available."
            table_data.append([Paragraph(note, s_outsource), "", "", "", "", ""])
            row_meta.append("outsource")
        else:
            row = [
                Paragraph(str(item["Component"]), s_normal),
                Paragraph(test_method, s_normal),
                Paragraph(f"${item['Chamber ($)']:,.2f}", s_normal),
                Paragraph(f"${item['Setup ($)']:,.2f}", s_normal),
                Paragraph(f"${item['Samples ($)']:,.2f}", s_normal),
                Paragraph(f"<b>${item['Subtotal ($)']:,.2f}</b>", s_normal),
            ]
            table_data.append(row)
            row_meta.append("data")

        # Comment row
        comment_text = item.get("Comment", "").strip()
        if comment_text:
            table_data.append([Paragraph(f"Comment: {comment_text}", s_comment),
                               "", "", "", "", ""])
            row_meta.append("comment")

    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 1), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
    ]
    data_row_count = 0
    for i, meta in enumerate(row_meta):
        ri = i + 1  # +1 for header
        if meta in ("comment", "outsource"):
            style_cmds.append(("SPAN", (0, ri), (-1, ri)))
            if meta == "outsource":
                style_cmds.append(("BACKGROUND", (0, ri), (-1, ri), colors.HexColor("#fef3c7")))
            else:
                style_cmds.append(("BACKGROUND", (0, ri), (-1, ri), colors.HexColor("#f8fafc")))
        else:
            data_row_count += 1
            if data_row_count % 2 == 0:
                style_cmds.append(("BACKGROUND", (0, ri), (-1, ri), LIGHT_BG))

    t.setStyle(TableStyle(style_cmds))
    story.append(t)
    story.append(Spacer(1, 18))

    # Grand Total banner
    total_data = [[
        Paragraph("GRAND TOTAL (in-house tests only)", s_total_label),
        Paragraph(f"${grand_total:,.2f}", s_total_val),
    ]]
    total_table = Table(total_data, colWidths=[4.5*inch, 2.5*inch])
    total_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), DARK),
        ("TEXTCOLOR", (0, 0), (0, 0), WHITE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
        ("LEFTPADDING", (0, 0), (0, 0), 16),
        ("RIGHTPADDING", (-1, -1), (-1, -1), 16),
    ]))
    story.append(total_table)
    story.append(Spacer(1, 24))

    # Add-on breakdown
    has_addons = any(any(v for v in it.get("addon_details", {}).values()) for it in line_items if not it.get("outsourced"))
    if has_addons:
        story.append(Paragraph("Add-On Breakdown", s_section))
        for item in line_items:
            if item.get("outsourced"):
                continue
            addons = item.get("addon_details", {})
            if not any(v for v in addons.values()):
                continue
            story.append(Paragraph(
                f"<b>{item['Component']}</b> &ndash; {item['Test Name']}", s_normal))
            for label, val in addons.items():
                if val:
                    story.append(Paragraph(f"&bull; {label}: {val}", s_comment))
            story.append(Spacer(1, 6))

    # Footer
    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1")))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"Generated on {date.today().strftime('%B %d, %Y')} &bull; IAC Quotation System",
        ParagraphStyle("Foot", parent=s_normal, fontSize=8,
                       textColor=colors.HexColor("#94a3b8"), alignment=TA_CENTER)))

    doc.build(story)
    buf.seek(0)
    return buf


# ── Data ────────────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("combined_mapping_updated.csv")
    df.columns = df.columns.str.strip()
    return df

df = load_data()

st.markdown("""
<div class="quote-header">
    <h1>IAC Quotation Generator</h1>
    <p>Generate detailed quotations by selecting OEM, components, tests, methods, and add-ons.</p>
</div>
""", unsafe_allow_html=True)

CHAMBER_TYPES = {
    "None": 0,
    "Double Drive-In ($750/day)": 750,
    "Single Drive-In ($550/day)": 550,
    "Walk-In ($365/day)": 365,
    "Reach-In ($225/day)": 225,
    "Large Stand-Up ($230/day)": 230,
    "Small Ovens/Freezers ($50/day)": 50,
}
CHAMBER_SETUP = {
    "None": 0,
    "Standard ($270)": 270,
    "Less Complex ($360)": 360,
    "Complex ($540)": 540,
}

with st.sidebar:
    st.markdown("## 🔧 Configuration")
    oem = st.selectbox("1. Select OEM", sorted(df["OEM"].dropna().unique()))
    components_available = sorted(df[df["OEM"] == oem]["Component"].dropna().unique())
    selected_components = st.multiselect("2. Select Component(s)", components_available)

all_line_items = []

if selected_components:
    for comp in selected_components:
        st.markdown("---")
        st.markdown(f"## 🧩 {comp}")
        comp_df = df[(df["OEM"] == oem) & (df["Component"] == comp)]
        tests_available = sorted([t for t in comp_df["IAC Troy Lab Price Guide – Test Name"].dropna().unique() if str(t).strip()])
        selected_tests = st.multiselect("Select Test(s)", tests_available, key=f"tests_{comp}")

        for tidx, test_name in enumerate(selected_tests):
            row = comp_df[comp_df["IAC Troy Lab Price Guide – Test Name"] == test_name].iloc[0]
            uid = f"{comp}_{tidx}"
            outsourced = is_outsourced(row.get("Outside Lab"))
            outside_lab = get_outside_lab_name(row.get("Outside Lab"))

            with st.expander(f"**{test_name}**" + (" ⚠️ OUTSOURCED" if outsourced else ""), expanded=True):

                if outsourced:
                    st.markdown(f"""
                    <div class="outsource-box">
                        <strong>⚠️ This test is outsourced to: {outside_lab}</strong><br>
                        Prices are not available at this time. Please contact the outside lab directly for quotation.
                    </div>
                    """, unsafe_allow_html=True)

                    comment = st.text_area("Comment / Notes", key=f"comment_{uid}", height=68,
                                           placeholder="Add any notes for this outsourced test…")

                    all_line_items.append({
                        "Component": comp,
                        "Test Name": test_name,
                        "Method": str(row.get("Price Guide Test Method", "")),
                        "Setup ($)": 0, "Samples ($)": 0, "Chamber ($)": 0,
                        "Add-Ons ($)": 0, "Subtotal ($)": 0,
                        "Comment": comment,
                        "addon_details": {},
                        "outsourced": True,
                        "outside_lab": outside_lab,
                    })
                    continue  # skip all pricing options

                # ── In-house test ──
                raw_methods = str(row.get("Price Guide Test Method", ""))
                methods_list = [m.strip() for m in raw_methods.replace("\n", ",").split(",") if m.strip()]
                selected_method = ""
                if methods_list:
                    selected_method = st.selectbox("Method", methods_list, index=0, key=f"meth_{uid}")
                else:
                    st.info("No methods listed.")

                sample_setup_price = float(row["$ Sample Set Up"]) if pd.notna(row.get("$ Sample Set Up")) else 0
                per_sample_price = float(row["$ Per Sample"]) if pd.notna(row.get("$ Per Sample")) else 0
                report_price = float(row["$ Report"]) if pd.notna(row.get("$ Report")) else 0

                c1, c2 = st.columns(2)
                num_setups = 0
                if sample_setup_price > 0:
                    num_setups = c1.number_input("# Sample Setups", min_value=0, value=1, step=1, key=f"setup_{uid}")
                num_samples = 0
                if per_sample_price > 0:
                    num_samples = c2.number_input("# Samples", min_value=0, value=1, step=1, key=f"samp_{uid}")

                st.markdown("##### Add-Ons")
                a1, a2 = st.columns(2)

                include_report = False
                if report_price > 0:
                    include_report = a1.checkbox(f"Report Fee (${report_price:,.0f})", value=True, key=f"rep_{uid}")

                dim_included = a2.checkbox("Dimensional Measurements ($5)", key=f"dim_{uid}")
                dim_cost = 5 if dim_included else 0

                a3, a4 = st.columns(2)
                chamber_setup_sel = a3.selectbox("Chamber Setup", list(CHAMBER_SETUP.keys()), key=f"chsetup_{uid}")
                chamber_setup_cost = CHAMBER_SETUP[chamber_setup_sel]

                chamber_type_sel = a4.selectbox("Chamber Type (per day)", list(CHAMBER_TYPES.keys()), key=f"chtype_{uid}")
                chamber_day_rate = CHAMBER_TYPES[chamber_type_sel]
                chamber_days = 0
                if chamber_day_rate > 0:
                    chamber_days = a4.number_input("# Chamber Days", min_value=1, value=1, step=1, key=f"chdays_{uid}")

                a5, a6 = st.columns(2)
                sunload = a5.checkbox("Sunload / Light Banks (+$350)", key=f"sun_{uid}")
                sunload_cost = 350 if sunload else 0

                film_build = a6.checkbox("Film Build (Setup $60)", key=f"film_{uid}")
                film_cost = 0
                film_samples = 0
                if film_build:
                    film_samples = a6.number_input("Film Build # Samples ($240 ea)", min_value=1, value=1, step=1, key=f"filmsamp_{uid}")
                    film_cost = 60 + film_samples * 240

                tech_hours = a5.number_input("Technician Hours ($60/hr)", min_value=0.0, value=0.0, step=0.5, key=f"tech_{uid}")
                tech_cost = tech_hours * 60

                comment = st.text_area("Comment / Notes", key=f"comment_{uid}", height=68,
                                       placeholder="Add any notes for this test…")

                setup_total = num_setups * sample_setup_price
                sample_total = num_samples * per_sample_price
                report_total = report_price if include_report else 0
                chamber_total = chamber_setup_cost + (chamber_day_rate * chamber_days) + sunload_cost
                addon_total = dim_cost + film_cost + tech_cost + report_total
                test_total = setup_total + sample_total + chamber_total + addon_total

                st.markdown(f"**Test Subtotal: ${test_total:,.2f}**")

                addon_details = {}
                if include_report:
                    addon_details["Report Fee"] = f"${report_price:,.2f}"
                if dim_included:
                    addon_details["Dimensional Measurements"] = "$5.00"
                if chamber_setup_sel != "None":
                    addon_details["Chamber Setup"] = chamber_setup_sel
                if chamber_type_sel != "None":
                    addon_details["Chamber"] = f"{chamber_type_sel} x {chamber_days} day(s) = ${chamber_day_rate * chamber_days:,.2f}"
                if sunload:
                    addon_details["Sunload / Light Banks"] = "$350.00"
                if film_build:
                    addon_details["Film Build"] = f"Setup $60 + {film_samples} sample(s) x $240 = ${film_cost:,.2f}"
                if tech_hours > 0:
                    addon_details["Technician"] = f"{tech_hours} hr(s) x $60 = ${tech_cost:,.2f}"

                all_line_items.append({
                    "Component": comp,
                    "Test Name": test_name,
                    "Method": selected_method,
                    "Setup ($)": setup_total,
                    "Samples ($)": sample_total,
                    "Chamber ($)": chamber_total,
                    "Add-Ons ($)": addon_total,
                    "Subtotal ($)": test_total,
                    "Comment": comment,
                    "addon_details": addon_details,
                    "outsourced": False,
                    "outside_lab": "",
                })

# ── Final Quotation ─────────────────────────────────────────────────────────
if all_line_items:
    st.markdown("---")
    st.markdown("### 📄 Final Quotation")

    quote_df = pd.DataFrame(all_line_items)
    # Grand total only counts in-house
    inhouse_total = quote_df.loc[quote_df["outsourced"] == False, "Subtotal ($)"].sum()

    mc1, mc2, mc3 = st.columns(3)
    mc1.metric("OEM", oem)
    mc2.metric("Components", len(selected_components))
    mc3.metric("Grand Total (In-House)", f"${inhouse_total:,.2f}")

    # Display table — mark outsourced rows
    display_rows = []
    for _, r in quote_df.iterrows():
        if r["outsourced"]:
            display_rows.append({
                "Component": r["Component"],
                "Test Name": r["Test Name"],
                "Method": r["Method"],
                "Setup ($)": "—",
                "Samples ($)": "—",
                "Chamber ($)": "—",
                "Add-Ons ($)": "—",
                "Subtotal ($)": "OUTSOURCED",
                "Comment": r["Comment"],
            })
        else:
            display_rows.append({
                "Component": r["Component"],
                "Test Name": r["Test Name"],
                "Method": r["Method"],
                "Setup ($)": f"${r['Setup ($)']:,.2f}",
                "Samples ($)": f"${r['Samples ($)']:,.2f}",
                "Chamber ($)": f"${r['Chamber ($)']:,.2f}",
                "Add-Ons ($)": f"${r['Add-Ons ($)']:,.2f}",
                "Subtotal ($)": f"${r['Subtotal ($)']:,.2f}",
                "Comment": r["Comment"],
            })
    st.dataframe(pd.DataFrame(display_rows), use_container_width=True, hide_index=True)

    st.markdown(f"""
    <div style="background:#0f172a; color:white; padding:1.5rem 2rem; border-radius:12px; margin-top:1rem;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem;">
            <div>
                <div style="color:#94a3b8; font-size:0.85rem;">DATE</div>
                <div style="font-family:'Space Mono',monospace;">{date.today().strftime('%B %d, %Y')}</div>
            </div>
            <div>
                <div style="color:#94a3b8; font-size:0.85rem;">OEM</div>
                <div style="font-family:'Space Mono',monospace;">{oem}</div>
            </div>
            <div>
                <div style="color:#94a3b8; font-size:0.85rem;">COMPONENTS</div>
                <div style="font-family:'Space Mono',monospace;">{', '.join(selected_components)}</div>
            </div>
            <div style="text-align:right;">
                <div style="color:#94a3b8; font-size:0.85rem;">GRAND TOTAL (IN-HOUSE)</div>
                <div style="font-family:'Space Mono',monospace; font-size:1.8rem; color:#38bdf8;">${inhouse_total:,.2f}</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("")
    pdf_buf = generate_pdf(oem, selected_components, all_line_items, inhouse_total)
    st.download_button(
        label="⬇️  Download Quotation as PDF",
        data=pdf_buf,
        file_name=f"IAC_Quotation_{oem}_{date.today().isoformat()}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
else:
    st.info("Select component(s) and test(s) to start building your quotation.")