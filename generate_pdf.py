"""
Génère Manuel_ZVillage.pdf depuis Manuel_ZVillage.md
Lancer : python generate_pdf.py
"""

import re, os, sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak,
    Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.pdfgen import canvas

# ── Palette couleurs ────────────────────────────────────────────────────────
C_NAVY      = colors.HexColor("#1A2B45")   # fond titres principaux
C_BLUE      = colors.HexColor("#2C4A7C")   # titres de section
C_GOLD      = colors.HexColor("#D4A820")   # accent / en-têtes de tableau
C_ORANGE    = colors.HexColor("#E06020")   # titres h3
C_BG_LIGHT  = colors.HexColor("#F4F6FA")   # fond lignes paires tableau
C_BG_CODE   = colors.HexColor("#EAEEF5")   # fond blocs code
C_BORDER    = colors.HexColor("#C0CAD8")   # bordures
C_TEXT      = colors.HexColor("#1E2836")   # texte principal
C_MUTED     = colors.HexColor("#5A6A7E")   # texte secondaire
C_WHITE     = colors.white
C_PART_BG   = colors.HexColor("#0F1C30")   # fond page de partie

W, H = A4
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 2.0*cm, 2.0*cm, 2.5*cm, 2.5*cm
CONTENT_W = W - MARGIN_L - MARGIN_R

# ── Styles ───────────────────────────────────────────────────────────────────
base = getSampleStyleSheet()

S = {
    "normal": ParagraphStyle(
        "zv_normal", parent=base["Normal"],
        fontName="Helvetica", fontSize=9.5, leading=14,
        textColor=C_TEXT, spaceAfter=4),

    "bullet": ParagraphStyle(
        "zv_bullet", parent=base["Normal"],
        fontName="Helvetica", fontSize=9.5, leading=14,
        textColor=C_TEXT, leftIndent=14, firstLineIndent=-10, spaceAfter=2),

    "note": ParagraphStyle(
        "zv_note", parent=base["Normal"],
        fontName="Helvetica-Oblique", fontSize=8.5, leading=13,
        textColor=C_MUTED, leftIndent=8, spaceAfter=3),

    "code": ParagraphStyle(
        "zv_code", parent=base["Code"],
        fontName="Courier", fontSize=8, leading=11,
        textColor=C_NAVY, leftIndent=8, rightIndent=8,
        spaceBefore=2, spaceAfter=2),

    "h1": ParagraphStyle(
        "zv_h1", parent=base["Heading1"],
        fontName="Helvetica-Bold", fontSize=16, leading=20,
        textColor=C_WHITE, spaceAfter=4, spaceBefore=0),

    "h2": ParagraphStyle(
        "zv_h2", parent=base["Heading2"],
        fontName="Helvetica-Bold", fontSize=13, leading=17,
        textColor=C_WHITE, spaceAfter=4, spaceBefore=0),

    "h3": ParagraphStyle(
        "zv_h3", parent=base["Heading3"],
        fontName="Helvetica-Bold", fontSize=10.5, leading=14,
        textColor=C_ORANGE, spaceBefore=10, spaceAfter=4),

    "h4": ParagraphStyle(
        "zv_h4", parent=base["Heading4"],
        fontName="Helvetica-Bold", fontSize=9.5, leading=13,
        textColor=C_BLUE, spaceBefore=7, spaceAfter=3),

    "th": ParagraphStyle(
        "zv_th", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=8.5, leading=11,
        textColor=C_WHITE),

    "td": ParagraphStyle(
        "zv_td", parent=base["Normal"],
        fontName="Helvetica", fontSize=8.5, leading=11,
        textColor=C_TEXT),

    "td_code": ParagraphStyle(
        "zv_td_code", parent=base["Normal"],
        fontName="Courier", fontSize=8, leading=11,
        textColor=C_NAVY),

    "cover_title": ParagraphStyle(
        "zv_cover_title",
        fontName="Helvetica-Bold", fontSize=38, leading=44,
        textColor=C_GOLD, alignment=TA_CENTER, spaceAfter=6),

    "cover_sub": ParagraphStyle(
        "zv_cover_sub",
        fontName="Helvetica", fontSize=13, leading=18,
        textColor=C_WHITE, alignment=TA_CENTER, spaceAfter=4),

    "cover_ver": ParagraphStyle(
        "zv_cover_ver",
        fontName="Helvetica-Oblique", fontSize=10,
        textColor=C_MUTED, alignment=TA_CENTER),

    "part_title": ParagraphStyle(
        "zv_part_title",
        fontName="Helvetica-Bold", fontSize=28, leading=34,
        textColor=C_GOLD, alignment=TA_CENTER),

    "part_num": ParagraphStyle(
        "zv_part_num",
        fontName="Helvetica", fontSize=13,
        textColor=C_WHITE, alignment=TA_CENTER),
}


# ── En-tête / pied de page ───────────────────────────────────────────────────
class DocCanvas:
    PART = 1  # partie courante (1 = install, 2 = utilisation)

    def __call__(self, canv, doc):
        canv.saveState()
        # En-tête
        canv.setFillColor(C_NAVY)
        canv.rect(0, H - 1.2*cm, W, 1.2*cm, fill=1, stroke=0)
        canv.setFont("Helvetica-Bold", 8)
        canv.setFillColor(C_GOLD)
        canv.drawString(MARGIN_L, H - 0.75*cm, "Z-VILLAGE")
        canv.setFont("Helvetica", 8)
        canv.setFillColor(C_WHITE)
        canv.drawRightString(W - MARGIN_R, H - 0.75*cm,
                             "Manuel d'installation & d'utilisation")
        # Pied de page
        canv.setFillColor(C_NAVY)
        canv.rect(0, 0, W, 0.9*cm, fill=1, stroke=0)
        canv.setFont("Helvetica", 7.5)
        canv.setFillColor(C_MUTED)
        canv.drawString(MARGIN_L, 0.28*cm, "Z-Village v1.0 — Manuel d'installation et d'utilisation")
        canv.setFillColor(C_GOLD)
        canv.drawRightString(W - MARGIN_R, 0.28*cm, f"Page {doc.page}")
        canv.restoreState()


_doc_canvas = DocCanvas()


def page_template(canv, doc):
    _doc_canvas(canv, doc)


# ── Utilitaires de rendu ─────────────────────────────────────────────────────
def section_header(number, title, level=2):
    """Retourne un bloc header coloré pour h1/h2."""
    bg = C_NAVY if level == 1 else C_BLUE
    w  = CONTENT_W
    style = S["h1"] if level == 1 else S["h2"]
    tbl = Table(
        [[Paragraph(f"{number}. {title}", style)]],
        colWidths=[w],
        rowHeights=[None],
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), bg),
        ("LEFTPADDING",   (0,0), (-1,-1), 10),
        ("RIGHTPADDING",  (0,0), (-1,-1), 10),
        ("TOPPADDING",    (0,0), (-1,-1), 7),
        ("BOTTOMPADDING", (0,0), (-1,-1), 7),
        ("ROUNDEDCORNERS",(0,0), (-1,-1), [4,4,4,4]),
    ]))
    return tbl


def part_page(number, title):
    """Page de séparation de partie."""
    elements = [PageBreak()]
    # Grande bande colorée simulée par un tableau pleine page
    tbl = Table(
        [[Paragraph(f"PARTIE {number}", S["part_num"]),
          Paragraph(title, S["part_title"])]],
        colWidths=[CONTENT_W*0.25, CONTENT_W*0.75],
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), C_PART_BG),
        ("TOPPADDING",    (0,0), (-1,-1), 28),
        ("BOTTOMPADDING", (0,0), (-1,-1), 28),
        ("LEFTPADDING",   (0,0), (-1,-1), 16),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("LINEBEFORE",    (1,0), (1,0),   2, C_GOLD),
    ]))
    elements.append(Spacer(1, (H - MARGIN_T - MARGIN_B)*0.38))
    elements.append(tbl)
    elements.append(PageBreak())
    return elements


def hr():
    return HRFlowable(width="100%", thickness=0.5, color=C_BORDER,
                      spaceAfter=6, spaceBefore=6)


def build_table(headers, rows, col_ratios=None):
    """Tableau stylisé avec en-tête doré et alternance de couleurs."""
    n_cols = len(headers)
    if col_ratios is None:
        col_ratios = [1.0 / n_cols] * n_cols
    col_widths = [CONTENT_W * r for r in col_ratios]

    # En-tête
    header_row = [Paragraph(h, S["th"]) for h in headers]
    data = [header_row]

    # Lignes
    for r in rows:
        row = []
        for cell in r:
            txt = str(cell)
            style = S["td_code"] if txt.startswith("`") and txt.endswith("`") else S["td"]
            if txt.startswith("`") and txt.endswith("`"):
                txt = txt[1:-1]
            row.append(Paragraph(txt.replace("`", ""), style))
        data.append(row)

    tbl = Table(data, colWidths=col_widths, repeatRows=1)

    style_cmds = [
        ("BACKGROUND",    (0,0), (-1,0),   C_GOLD),
        ("TEXTCOLOR",     (0,0), (-1,0),   C_WHITE),
        ("FONTNAME",      (0,0), (-1,0),   "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1),  8.5),
        ("TOPPADDING",    (0,0), (-1,-1),  5),
        ("BOTTOMPADDING", (0,0), (-1,-1),  5),
        ("LEFTPADDING",   (0,0), (-1,-1),  8),
        ("RIGHTPADDING",  (0,0), (-1,-1),  8),
        ("GRID",          (0,0), (-1,-1),  0.4, C_BORDER),
        ("VALIGN",        (0,0), (-1,-1),  "MIDDLE"),
        ("ROWBACKGROUNDS",(0,1), (-1,-1),  [C_WHITE, C_BG_LIGHT]),
    ]
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


def code_block(lines):
    """Bloc de code gris."""
    content = "<br/>".join(ln.replace(" ", "&nbsp;").replace("<","&lt;") for ln in lines)
    p = Paragraph(content, S["code"])
    tbl = Table([[p]], colWidths=[CONTENT_W])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), C_BG_CODE),
        ("LEFTPADDING",   (0,0), (-1,-1), 10),
        ("RIGHTPADDING",  (0,0), (-1,-1), 10),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("BOX",           (0,0), (-1,-1), 0.5, C_BORDER),
        ("ROUNDEDCORNERS",(0,0), (-1,-1), [3,3,3,3]),
    ]))
    return tbl


# ── Parser Markdown minimal ──────────────────────────────────────────────────
def md_inline(txt):
    """Convertit le Markdown inline (gras, italique, code, &) en XML ReportLab."""
    txt = txt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    txt = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", txt)
    txt = re.sub(r"\*(.+?)\*",     r"<i>\1</i>", txt)
    txt = re.sub(r"`([^`]+)`",     r'<font name="Courier" color="#1A2B45">\1</font>', txt)
    txt = re.sub(r"«\s*(.+?)\s*»", r"« \1 »", txt)
    return txt


def parse_markdown(md_text):
    """
    Parse simplifié : retourne une liste d'objets Flowable reportlab.
    Gère : # h1-h4, tableaux |, blocs ```, listes - * >, paragraphes.
    """
    elements = []
    lines = md_text.splitlines()
    i = 0

    sec_num  = [0, 0, 0, 0]   # compteurs h1/h2/h3/h4
    part_idx = 0

    # indicateurs de numérotation auto des sections
    NUMBERED_H3 = True

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # ── Ligne vide ──────────────────────────────────────────────────────
        if not stripped:
            elements.append(Spacer(1, 4))
            i += 1
            continue

        # ── Séparateur --- ──────────────────────────────────────────────────
        if re.match(r"^-{3,}$", stripped):
            elements.append(hr())
            i += 1
            continue

        # ── Titre h1 ────────────────────────────────────────────────────────
        if stripped.startswith("# ") and not stripped.startswith("## "):
            # Page de couverture uniquement pour le premier H1
            title = stripped[2:].strip()
            elements.append(Spacer(1, 0.5*cm))
            elements.append(Paragraph(title.split("—")[0].strip(), S["cover_title"]))
            if "—" in title:
                sub = title.split("—", 1)[1].strip()
                elements.append(Paragraph(sub, S["cover_sub"]))
            i += 1
            continue

        # ── PARTIE (## PARTIE …) ────────────────────────────────────────────
        if re.match(r"^## PARTIE \d+", stripped):
            part_idx += 1
            part_title = re.sub(r"^## PARTIE \d+\s*—?\s*", "", stripped)
            _doc_canvas.PART = part_idx
            elements.extend(part_page(part_idx,
                "MANUEL D'INSTALLATION" if part_idx == 1 else "MANUEL D'UTILISATION"))
            sec_num = [0, 0, 0, 0]
            i += 1
            continue

        # ── Titre h2 (##) ───────────────────────────────────────────────────
        if stripped.startswith("## "):
            raw = stripped[3:].strip()
            # Extraire numéro de section s'il existe
            m = re.match(r"^(\d+)\.\s+(.*)", raw)
            if m:
                num_str, ttl = m.group(1), m.group(2)
            else:
                sec_num[0] += 1
                num_str, ttl = str(sec_num[0]), raw
            elements.append(Spacer(1, 0.35*cm))
            elements.append(section_header(num_str, ttl, level=2))
            elements.append(Spacer(1, 0.15*cm))
            i += 1
            continue

        # ── Titre h3 (###) ──────────────────────────────────────────────────
        if stripped.startswith("### "):
            ttl = stripped[4:].strip()
            elements.append(Spacer(1, 0.15*cm))
            elements.append(Paragraph(md_inline(ttl), S["h3"]))
            i += 1
            continue

        # ── Titre h4 (####) ─────────────────────────────────────────────────
        if stripped.startswith("#### "):
            ttl = stripped[5:].strip()
            elements.append(Paragraph(md_inline(ttl), S["h4"]))
            i += 1
            continue

        # ── Bloc de code (```) ───────────────────────────────────────────────
        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # ferme ```
            elements.append(code_block(code_lines))
            elements.append(Spacer(1, 4))
            continue

        # ── Tableau (|…|) ────────────────────────────────────────────────────
        if stripped.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            if len(table_lines) >= 2:
                # Ligne 1 = headers, ligne 2 = séparateur (---|---), reste = données
                def split_row(l):
                    return [c.strip() for c in l.strip("|").split("|")]
                headers = split_row(table_lines[0])
                data_rows = [split_row(r) for r in table_lines[2:]]
                # Calcul heuristique des largeurs de colonne
                n = len(headers)
                ratios = []
                for j, h in enumerate(headers):
                    # 1ère colonne un peu plus large si elle sert de clé
                    if j == 0 and n >= 2:
                        ratios.append(0.32)
                    else:
                        ratios.append((1.0 - 0.32) / (n - 1) if n > 1 else 1.0)
                if n == 2:
                    ratios = [0.35, 0.65]
                elif n == 3:
                    ratios = [0.25, 0.45, 0.30]
                elif n == 4:
                    ratios = [0.22, 0.33, 0.25, 0.20]
                tbl = build_table(headers, data_rows, ratios)
                elements.append(tbl)
                elements.append(Spacer(1, 6))
            continue

        # ── Bloc > (citation / note) ─────────────────────────────────────────
        if stripped.startswith(">"):
            txt = stripped.lstrip(">").strip()
            elements.append(Paragraph("→ " + md_inline(txt), S["note"]))
            i += 1
            continue

        # ── Liste - ou * ─────────────────────────────────────────────────────
        if re.match(r"^[-*]\s+", stripped):
            txt = re.sub(r"^[-*]\s+", "", stripped)
            elements.append(Paragraph("•  " + md_inline(txt), S["bullet"]))
            i += 1
            continue

        # ── Numérotée 1. ─────────────────────────────────────────────────────
        if re.match(r"^\d+\.\s+", stripped):
            txt = re.sub(r"^\d+\.\s+", "", stripped)
            num = re.match(r"^(\d+)\.", stripped).group(1)
            elements.append(Paragraph(f"{num}.  " + md_inline(txt), S["bullet"]))
            i += 1
            continue

        # ── Paragraphe normal ─────────────────────────────────────────────────
        elements.append(Paragraph(md_inline(stripped), S["normal"]))
        i += 1

    return elements


# ── Page de couverture ───────────────────────────────────────────────────────
def cover_page():
    elems = []
    elems.append(Spacer(1, 3.5*cm))
    # Bande titre
    tbl = Table(
        [[Paragraph("Z-VILLAGE", S["cover_title"])]],
        colWidths=[CONTENT_W],
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), C_NAVY),
        ("TOPPADDING",    (0,0), (-1,-1), 24),
        ("BOTTOMPADDING", (0,0), (-1,-1), 24),
        ("LEFTPADDING",   (0,0), (-1,-1), 16),
        ("RIGHTPADDING",  (0,0), (-1,-1), 16),
    ]))
    elems.append(tbl)
    elems.append(Spacer(1, 0.5*cm))
    sub_tbl = Table(
        [[Paragraph(
            "Manuel d'installation et d'utilisation",
            S["cover_sub"])]],
        colWidths=[CONTENT_W],
    )
    sub_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), C_BLUE),
        ("TOPPADDING",    (0,0), (-1,-1), 10),
        ("BOTTOMPADDING", (0,0), (-1,-1), 10),
    ]))
    elems.append(sub_tbl)
    elems.append(Spacer(1, 0.8*cm))

    # Infos
    info_data = [
        ["Version", "1.0"],
        ["Moteur",  "Panda3D — Python 3"],
        ["Réseau",  "LAN — jusqu'à 4 joueurs"],
        ["OS",      "Windows 10 / 11  (64 bits)"],
    ]
    rows = [[Paragraph(k, S["td"]), Paragraph(v, S["td"])] for k,v in info_data]
    info_tbl = Table(rows, colWidths=[CONTENT_W*0.35, CONTENT_W*0.65])
    info_tbl.setStyle(TableStyle([
        ("ROWBACKGROUNDS",(0,0),(-1,-1), [C_BG_LIGHT, C_WHITE]),
        ("GRID",          (0,0),(-1,-1), 0.4, C_BORDER),
        ("TOPPADDING",    (0,0),(-1,-1), 6),
        ("BOTTOMPADDING", (0,0),(-1,-1), 6),
        ("LEFTPADDING",   (0,0),(-1,-1), 10),
        ("FONTNAME",      (0,0),(0,-1),  "Helvetica-Bold"),
        ("TEXTCOLOR",     (0,0),(0,-1),  C_BLUE),
    ]))
    elems.append(info_tbl)
    elems.append(PageBreak())
    return elems


# ── Génération ───────────────────────────────────────────────────────────────
def main():
    src  = os.path.join(os.path.dirname(__file__), "Manuel_ZVillage.md")
    dest = os.path.join(os.path.dirname(__file__), "Manuel_ZVillage.pdf")

    with open(src, encoding="utf-8") as f:
        md_text = f.read()

    doc = SimpleDocTemplate(
        dest,
        pagesize=A4,
        leftMargin=MARGIN_L, rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 1.2*cm,   # espace pour l'en-tête
        bottomMargin=MARGIN_B + 0.9*cm, # espace pour le pied
        title="Z-Village — Manuel d'installation et d'utilisation",
        author="Z-Village",
        subject="Manuel complet",
    )

    story = []
    story.extend(cover_page())

    # Retirer le H1 du MD (déjà géré par la couverture)
    md_body = re.sub(r"^# .+\n", "", md_text, count=1).lstrip()
    # Retirer les lignes > (intro) du tout début
    md_body = re.sub(r"^> .+\n", "", md_body)

    story.extend(parse_markdown(md_body))

    doc.build(story, onFirstPage=page_template, onLaterPages=page_template)
    print(f"[OK] PDF généré : {dest}")


if __name__ == "__main__":
    main()
