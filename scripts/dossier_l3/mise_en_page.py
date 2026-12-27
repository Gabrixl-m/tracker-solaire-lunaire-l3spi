"""Mise en page des documents du dossier L3 : un fichier Word (python-docx) dans le style du cahier des charges, puis son PDF (LibreOffice)."""
import datetime
import os
import re
import subprocess

from docx import Document as Docx
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

MARINE, GRIS, PALE, FILET = "1F3A5F", "595959", "E8EEF6", "BFC7D5"
POLICE = "Arial"
LARGEUR = 170.0                                    # mm : A4 moins deux marges de 20
DATE = datetime.datetime(2026, 12, 27)             # indice A
INSEC = "\u00a0"


def typo(t):
    """Espaces insécables et apostrophes de la typographie française."""
    t = t.replace("'", "’")
    t = re.sub(r" ([;:?!»%])", INSEC + r"\1", t)
    t = re.sub(r"« ", "«" + INSEC, t)
    t = re.sub(r"(\d) (?=(mm|cm|m|m²|kg|g|N|N·m|mN·m|MPa|kN|V|A|Ah|W|W/m²|Hz|h|min|s|°C|m/s|km/h|jours|dents|minutes|Ω|kΩ|mm²)\b)", r"\1" + INSEC, t)
    t = re.sub(r"([×±≤≥≈<>]) (?=\d)", r"\1" + INSEC, t)
    t = re.sub(r"(\d) (?=×)", r"\1" + INSEC, t)
    return re.sub(r"(§|nº|Ø|TS-) (?=\d)", r"\1" + INSEC, t)


def _fond(cellule, couleur):
    p = cellule._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    for k, v in (("val", "clear"), ("color", "auto"), ("fill", couleur)):
        s.set(qn("w:" + k), v)
    p.append(s)


def _bords(tableau, couleur=FILET, ep=4, cotes=("top", "left", "bottom", "right", "insideH", "insideV")):
    b = OxmlElement("w:tblBorders")
    for c in cotes:
        e = OxmlElement("w:" + c)
        for k, v in (("val", "single"), ("sz", str(ep)), ("space", "0"), ("color", couleur)):
            e.set(qn("w:" + k), v)
        b.append(e)
    tableau._tbl.tblPr.append(b)


def _marges(tableau, haut=45, cote=80):
    m = OxmlElement("w:tblCellMar")
    for c, v in (("top", haut), ("left", cote), ("bottom", haut), ("right", cote)):
        e = OxmlElement("w:" + c)
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    tableau._tbl.tblPr.append(m)


def _champ(par, code, taille=8):
    for genre, texte in (("begin", None), (None, code), ("end", None)):
        r = par.add_run()
        r.font.size, r.font.color.rgb = Pt(taille), RGBColor.from_string(GRIS)
        if genre:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), genre)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = texte
        r._r.append(e)


class Document:
    def __init__(self, dossier, nom, titre, sous_titre):
        self.chemin, self.titre_, self.nfig = os.path.join(dossier, nom + ".docx"), titre, 0
        d = self.d = Docx()
        p = d.core_properties
        p.author, p.title, p.subject, p.comments, p.keywords = "Projet tracker solaire, L3 SPI, coloration Matière", titre, "Tracker solaire 2 axes, cas terrestre", "", ""
        p.last_modified_by, p.created, p.modified, p.revision, p.language = "", DATE, DATE, 1, "fr-FR"
        s = d.sections[0]
        s.page_width, s.page_height = Mm(210), Mm(297)
        s.left_margin = s.right_margin = Mm(20)
        s.top_margin, s.bottom_margin, s.footer_distance = Mm(18), Mm(18), Mm(9)
        self._styles()
        p = self._par("LICENCE SCIENCES POUR L'INGÉNIEUR  |  L3 – COLORATION MATIÈRE  |  2026–2027", 8, GRIS, gras=True, apres=2)
        p = self._par(titre, 19, MARINE, gras=True, apres=2)
        p = self._par(sous_titre, 9, GRIS, apres=8)
        bord = OxmlElement("w:pBdr")
        b = OxmlElement("w:bottom")
        for k, v in (("val", "single"), ("sz", "10"), ("space", "5"), ("color", MARINE)):
            b.set(qn("w:" + k), v)
        bord.append(b)
        p._p.get_or_add_pPr().append(bord)
        f = s.footer.paragraphs[0]
        f.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = f.add_run(typo(f"Tracker solaire 2 axes, cas terrestre · {titre} · page "))
        r.font.size, r.font.color.rgb = Pt(8), RGBColor.from_string(GRIS)
        _champ(f, "PAGE")
        r = f.add_run(" / ")
        r.font.size, r.font.color.rgb = Pt(8), RGBColor.from_string(GRIS)
        _champ(f, "NUMPAGES")

    def _styles(self):
        st = self.d.styles
        n = st["Normal"]
        n.font.name, n.font.size = POLICE, Pt(10)
        n.element.rPr.rFonts.set(qn("w:eastAsia"), POLICE)
        n.paragraph_format.space_after, n.paragraph_format.line_spacing = Pt(5), 1.08
        for k, t, av, ap in ((1, 13, 13, 4), (2, 10.5, 9, 3)):
            h = st[f"Heading {k}"]
            h.font.name, h.font.size, h.font.bold, h.font.italic, h.font.color.rgb = POLICE, Pt(t), True, False, RGBColor.from_string(MARINE)
            h.element.rPr.rFonts.set(qn("w:ascii"), POLICE)
            h.element.rPr.rFonts.set(qn("w:hAnsi"), POLICE)
            for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
                h.element.rPr.rFonts.attrib.pop(qn("w:" + a), None)
            h.paragraph_format.space_before, h.paragraph_format.space_after, h.paragraph_format.keep_with_next = Pt(av), Pt(ap), True
        for nom in ("List Bullet", "List Number"):
            st[nom].paragraph_format.space_after = Pt(2.5)

    # ---- texte
    def _ecrire(self, par, texte, taille=None, couleur=None, gras=False, italique=False):
        """Texte avec du **gras** dedans."""
        for i, m in enumerate(re.split(r"\*\*", typo(texte))):
            if m:
                r = par.add_run(m)
                r.bold = gras or i % 2 == 1
                r.italic = italique
                if taille:
                    r.font.size = Pt(taille)
                if couleur:
                    r.font.color.rgb = RGBColor.from_string(couleur)
        return par

    def _par(self, texte, taille=None, couleur=None, gras=False, italique=False, avant=None, apres=None, centre=False, suite=False, style=None):
        p = self.d.add_paragraph(style=style)
        self._ecrire(p, texte, taille, couleur, gras, italique)
        f = p.paragraph_format
        if avant is not None:
            f.space_before = Pt(avant)
        if apres is not None:
            f.space_after = Pt(apres)
        if centre:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        f.keep_with_next = suite
        return p

    def h1(self, t, page=False):
        p = self.d.add_heading(typo(t), 1)
        p.paragraph_format.page_break_before = page

    def h2(self, t):
        self.d.add_heading(typo(t), 2)

    def p(self, *textes, suite=False):
        for t in textes:
            self._par(t, suite=suite)

    def puces(self, *textes, style="List Bullet"):
        for t in textes:
            self._par(t, style=style)

    def etapes(self, *textes):
        """Liste numérotée, qui repart de 1."""
        for i, t in enumerate(textes):
            p = self._par(f"{i + 1}.\t{t}", apres=2.5)
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Mm(7), Mm(-7)
            p.paragraph_format.tab_stops.add_tab_stop(Mm(7))

    def formule(self, t):
        self._par(t, 10.5, couleur=MARINE, centre=True, avant=2, apres=6)

    def encadre(self, *textes, fond=PALE):
        t = self.d.add_table(1, 1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        _marges(t, 90, 140)
        _bords(t, MARINE, 18, ("left",))
        c = t.cell(0, 0)
        c.width = Mm(LARGEUR)
        _fond(c, fond)
        for i, x in enumerate(textes):
            p = c.paragraphs[0] if i == 0 else c.add_paragraph()
            self._ecrire(p, x)
            p.paragraph_format.space_after = Pt(3 if i < len(textes) - 1 else 0)
        self._apres_tableau()

    def _apres_tableau(self, pt=6):
        p = self.d.add_paragraph()
        p.paragraph_format.space_after, p.paragraph_format.space_before, p.paragraph_format.line_spacing = Pt(0), Pt(0), Pt(pt)

    # ---- tableaux
    def tableau(self, entetes, lignes, largeurs, taille=8.5, centre=(), gras=(0,), hauteur=None, pale=()):
        """entetes : textes ou None ; largeurs en mm ; centre, gras : numéros de colonnes ; hauteur : hauteur minimale des lignes (mm) ; pale : lignes grisées.
        Jusqu'à dix lignes, le tableau reste d'un seul tenant sur une page."""
        t = self.d.add_table(0, len(largeurs))
        t.alignment, t.autofit = WD_TABLE_ALIGNMENT.CENTER, False
        _bords(t)
        _marges(t)
        k = LARGEUR / sum(largeurs) if sum(largeurs) > LARGEUR else 1
        for col, w in zip(t.columns, largeurs):
            col.width = Mm(w * k)

        def ligne(textes, tete=False, fond=None):
            r = t.add_row()
            pr = r._tr.get_or_add_trPr()
            pr.append(OxmlElement("w:cantSplit"))
            if tete:
                pr.append(OxmlElement("w:tblHeader"))
            if hauteur and not tete:
                r.height = Mm(hauteur)
            for i, (x, w) in enumerate(zip(textes, largeurs)):
                c = r.cells[i]
                c.width, c.vertical_alignment = Mm(w * k), WD_CELL_VERTICAL_ALIGNMENT.CENTER
                p = c.paragraphs[0]
                p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(0), 1.0
                for j, morceau in enumerate(str(x).split("\n")):
                    if j:
                        p = c.add_paragraph()
                        p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(0), 1.0
                    self._ecrire(p, morceau, taille, "FFFFFF" if tete else None, gras=tete or i in gras)
                    if i in centre:
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                if tete or fond:
                    _fond(c, MARINE if tete else fond)
        if entetes:
            ligne(entetes, True)
        for i, l in enumerate(lignes):
            ligne(l, fond=PALE if i in pale else None)
        n = 1 if entetes else 0
        for i, r in enumerate(t.rows):                             # lignes à ne pas séparer de la suivante
            if not (i < len(t.rows) - 1 and (len(lignes) <= 10 or i < n or i - n in pale)):
                continue
            for x in r.cells:
                for p in x.paragraphs:
                    p.paragraph_format.keep_with_next = True
        self._apres_tableau()
        return t

    def champs(self, *noms, colonnes=2, hauteur=8):
        """Cases à remplir : « Groupe : », « Date : »..."""
        lignes = [noms[i:i + colonnes] + ("",) * (colonnes - len(noms[i:i + colonnes])) for i in range(0, len(noms), colonnes)]
        self.tableau(None, [[x for n in l for x in (n, "")] for l in lignes], [30, LARGEUR / colonnes - 30] * colonnes, gras=tuple(range(0, 2 * colonnes, 2)), hauteur=hauteur)

    # ---- images
    def image(self, fichier, largeur=165.0, legende=None):
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before, p.paragraph_format.space_after, p.paragraph_format.keep_with_next = Pt(4), Pt(2), bool(legende)
        p.paragraph_format.line_spacing = 1.0
        p.add_run().add_picture(fichier, width=Mm(largeur))
        if legende:
            self.nfig += 1
            self._par(f"Figure {self.nfig}. {legende}", 8.5, GRIS, italique=True, centre=True, apres=8)

    def saut(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def signatures(self, *equipes, hauteur=15, titre=""):
        n = len(equipes)
        t = self.tableau([titre] + list(equipes), [["Nom"] + [""] * n, ["Date"] + [""] * n, ["Signature"] + [""] * n], [20] + [150 / n] * n, taille=8.5)
        for r, h in zip(t.rows[1:], (8, 7, hauteur)):
            r.height = Mm(h)

    def _ranger(self):
        """Word refuse un fichier dont les réglages ne sont pas dans l'ordre de sa norme : les remettre dans cet ordre."""
        ordre = {"w:tblPr": "tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize tblW jc tblCellSpacing tblInd tblBorders shd tblLayout tblCellMar tblLook",
                 "w:tcPr": "cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText vAlign hideMark",
                 "w:pPr": "pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE "
                          "autoSpaceDN bidi adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection textAlignment textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange"}
        for parent, noms in ordre.items():
            rang = {qn("w:" + n): i for i, n in enumerate(noms.split())}
            for e in self.d.element.iter(qn(parent)):
                e[:] = sorted(e, key=lambda x: rang[x.tag])
        for e in self.d.styles.element.iter(qn("w:lang")):
            e.set(qn("w:val"), "fr-FR")
        for e in self.d.settings.element.iter(qn("w:zoom")):
            e.set(qn("w:percent"), "100")

    def fermer(self):
        self._ranger()
        self.d.save(self.chemin)
        dossier = os.path.dirname(self.chemin)
        o = subprocess.run(["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", dossier, self.chemin], capture_output=True, text=True)
        pdf = self.chemin[:-5] + ".pdf"
        assert os.path.exists(pdf), o.stderr[-500:]
        return pdf
