import os

from fpdf import FPDF

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")


def build_pdf(sections):
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=18)
    pdf.add_font("DejaVu", "", os.path.join(FONTS, "DejaVuSans.ttf"))
    pdf.add_font("DejaVu", "B", os.path.join(FONTS, "DejaVuSans-Bold.ttf"))
    pdf.add_page()

    def write(text, style="", size=10, color=(30, 41, 59), height=6):
        pdf.set_font("DejaVu", style, size)
        pdf.set_text_color(*color)
        pdf.multi_cell(0, height, text, align="L", new_x="LMARGIN", new_y="NEXT", wrapmode="WORD" if " " in text else "CHAR")

    write("Project Brief", "B", 20, (15, 35, 75), 12)
    write("Prepared with BriefReady. Items marked \"To Be Confirmed\" are not yet agreed.", size=9, color=(100, 116, 139))
    for i, s in enumerate(sections, 1):
        pdf.ln(4)
        write(f"{i}. {s['title']}", "B", 13, (29, 78, 216), 8)
        write(s["content"].strip() or "To Be Confirmed")
    return bytes(pdf.output())
