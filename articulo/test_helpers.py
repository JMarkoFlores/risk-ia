"""
Script to generate the complete, publication-ready Q1 scientific research paper in Word (.docx) format.
Topic: Registro de riesgos asistido por IA (AI-assisted cybersecurity risk register)
Standard: Normas.docx directives + APA 7th Edition
"""

import os
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set inner cell padding in twips."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_background(cell, color_hex):
    """Set cell background color."""
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def format_apa_table(table, header_bg="F1F5F9"):
    """Apply strict APA 7th edition borders to a table (top, bottom of header, bottom of table; no vertical borders)."""
    tblPr = table._tbl.tblPr
    tblBorders = OxmlElement('w:tblBorders')
    
    # top border
    top = OxmlElement('w:top')
    top.set(qn('w:val'), 'single')
    top.set(qn('w:sz'), '12')  # 1.5 pt
    top.set(qn('w:space'), '0')
    top.set(qn('w:color'), '0F172A')
    tblBorders.append(top)
    
    # bottom border
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '12')  # 1.5 pt
    bottom.set(qn('w:space'), '0')
    bottom.set(qn('w:color'), '0F172A')
    tblBorders.append(bottom)
    
    # insideH (light)
    insideH = OxmlElement('w:insideH')
    insideH.set(qn('w:val'), 'single')
    insideH.set(qn('w:sz'), '4')   # 0.5 pt
    insideH.set(qn('w:space'), '0')
    insideH.set(qn('w:color'), 'CBD5E1')
    tblBorders.append(insideH)

    # remove vertical borders
    for b_name in ['left', 'right', 'insideV']:
        b = OxmlElement(f'w:{b_name}')
        b.set(qn('w:val'), 'none')
        tblBorders.append(b)
        
    tblPr.append(tblBorders)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Format header row
    for cell in table.rows[0].cells:
        set_cell_background(cell, header_bg)
        set_cell_margins(cell, top=140, bottom=140, left=140, right=140)
        # bottom border for header row (bold line)
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = OxmlElement('w:tcBorders')
        b_bottom = OxmlElement('w:bottom')
        b_bottom.set(qn('w:val'), 'single')
        b_bottom.set(qn('w:sz'), '10')
        b_bottom.set(qn('w:color'), '0F172A')
        tcBorders.append(b_bottom)
        tcPr.append(tcBorders)

    # Format data rows
    for r_idx, row in enumerate(table.rows[1:], start=1):
        for cell in row.cells:
            set_cell_margins(cell, top=90, bottom=90, left=120, right=120)
            if r_idx % 2 == 1:
                set_cell_background(cell, "FFFFFF")
            else:
                set_cell_background(cell, "F8FAFC")

def add_p(doc, text="", style='Normal', space_before=0, space_after=6, line_spacing=1.15, align=WD_ALIGN_PARAGRAPH.LEFT, bold=False, italic=False, font_size=11, font_color=RGBColor(15, 23, 42)):
    """Helper to add styled paragraph."""
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if text:
        run = p.add_run(text)
        run.bold = bold
        run.italic = italic
        run.font.size = Pt(font_size)
        run.font.name = 'Calibri'
        run.font.color.rgb = font_color
    return p

def add_heading_1(doc, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(title)
    run.bold = True
    run.font.size = Pt(14)
    run.font.name = 'Calibri'
    run.font.color.rgb = RGBColor(15, 23, 42)
    return p

def add_heading_2(doc, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(title)
    run.bold = True
    run.font.size = Pt(12)
    run.font.name = 'Calibri'
    run.font.color.rgb = RGBColor(30, 41, 59)
    return p

def add_heading_3(doc, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(title)
    run.bold = True
    run.italic = True
    run.font.size = Pt(11)
    run.font.name = 'Calibri'
    run.font.color.rgb = RGBColor(51, 65, 85)
    return p

def add_callout_box(doc, title, items, box_type="A"):
    """Add XAI callout box (Box A: Explainability / Box B: Interpretability)."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(6.5)
    
    bg_color = "F0FDF4" if box_type == "A" else "F0F9FF"
    border_color = "15803D" if box_type == "A" else "0284C7"
    set_cell_background(cell, bg_color)
    set_cell_margins(cell, top=140, bottom=140, left=180, right=180)
    
    # Left border
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    b_left = OxmlElement('w:left')
    b_left.set(qn('w:val'), 'single')
    b_left.set(qn('w:sz'), '24')  # 3 pt thick bar
    b_left.set(qn('w:color'), border_color)
    tcBorders.append(b_left)
    for b_name in ['top', 'bottom', 'right']:
        b = OxmlElement(f'w:{b_name}')
        b.set(qn('w:val'), 'none')
        tcBorders.append(b)
    tcPr.append(tcBorders)

    # Content
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    r_title = p.add_run(title)
    r_title.bold = True
    r_title.font.name = 'Calibri'
    r_title.font.size = Pt(10)
    r_title.font.color.rgb = RGBColor(21, 128, 61) if box_type == "A" else RGBColor(2, 132, 199)

    for it in items:
        p_item = cell.add_paragraph()
        p_item.paragraph_format.space_before = Pt(1)
        p_item.paragraph_format.space_after = Pt(2)
        p_item.paragraph_format.line_spacing = 1.1
        r_bullet = p_item.add_run("• ")
        r_bullet.bold = True
        r_bullet.font.size = Pt(9.5)
        r_bullet.font.color.rgb = RGBColor(15, 23, 42)
        r_text = p_item.add_run(it)
        r_text.font.size = Pt(9.5)
        r_text.font.name = 'Calibri'
        r_text.font.color.rgb = RGBColor(51, 65, 85)

    p_space = doc.add_paragraph()
    p_space.paragraph_format.space_before = Pt(0)
    p_space.paragraph_format.space_after = Pt(6)

def insert_figure(doc, fig_number, title_text, img_path, note_text, width_inches=6.2):
    """Insert figure according to strict APA 7th edition standards."""
    # Label and Title
    p_num = doc.add_paragraph()
    p_num.paragraph_format.space_before = Pt(16)
    p_num.paragraph_format.space_after = Pt(2)
    p_num.paragraph_format.keep_with_next = True
    r_num = p_num.add_run(f"Figura {fig_number}")
    r_num.bold = True
    r_num.font.name = 'Calibri'
    r_num.font.size = Pt(11)
    r_num.font.color.rgb = RGBColor(15, 23, 42)

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(6)
    p_title.paragraph_format.keep_with_next = True
    r_title = p_title.add_run(title_text)
    r_title.italic = True
    r_title.font.name = 'Calibri'
    r_title.font.size = Pt(11)
    r_title.font.color.rgb = RGBColor(15, 23, 42)

    # Image
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    run_img = p_img.add_run()
    run_img.add_picture(img_path, width=Inches(width_inches))

    # Note
    p_note = doc.add_paragraph()
    p_note.paragraph_format.space_before = Pt(2)
    p_note.paragraph_format.space_after = Pt(14)
    r_note_lbl = p_note.add_run("Nota. ")
    r_note_lbl.italic = True
    r_note_lbl.bold = False
    r_note_lbl.font.size = Pt(9.5)
    r_note_lbl.font.name = 'Calibri'
    r_note_lbl.font.color.rgb = RGBColor(71, 85, 105)

    r_note_txt = p_note.add_run(note_text)
    r_note_txt.font.size = Pt(9.5)
    r_note_txt.font.name = 'Calibri'
    r_note_txt.font.color.rgb = RGBColor(71, 85, 105)

def insert_table_header_apa(doc, tbl_number, title_text):
    """Insert table label and title according to APA 7th edition."""
    p_num = doc.add_paragraph()
    p_num.paragraph_format.space_before = Pt(16)
    p_num.paragraph_format.space_after = Pt(2)
    p_num.paragraph_format.keep_with_next = True
    r_num = p_num.add_run(f"Tabla {tbl_number}")
    r_num.bold = True
    r_num.font.name = 'Calibri'
    r_num.font.size = Pt(11)
    r_num.font.color.rgb = RGBColor(15, 23, 42)

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(6)
    p_title.paragraph_format.keep_with_next = True
    r_title = p_title.add_run(title_text)
    r_title.italic = True
    r_title.font.name = 'Calibri'
    r_title.font.size = Pt(11)
    r_title.font.color.rgb = RGBColor(15, 23, 42)

def insert_table_note_apa(doc, note_text):
    """Insert table note according to APA 7th edition."""
    p_note = doc.add_paragraph()
    p_note.paragraph_format.space_before = Pt(4)
    p_note.paragraph_format.space_after = Pt(12)
    r_note_lbl = p_note.add_run("Nota. ")
    r_note_lbl.italic = True
    r_note_lbl.bold = False
    r_note_lbl.font.size = Pt(9.5)
    r_note_lbl.font.name = 'Calibri'
    r_note_lbl.font.color.rgb = RGBColor(71, 85, 105)

    r_note_txt = p_note.add_run(note_text)
    r_note_txt.font.size = Pt(9.5)
    r_note_txt.font.name = 'Calibri'
    r_note_txt.font.color.rgb = RGBColor(71, 85, 105)

print("Helper functions defined successfully!")
