"""Build the JPEE manuscript files (MS Word) from PAPER_DRAFT_JPEE.md.

The Journal of Practical Engineering Education accepts MS Word or HWP in its
own template: one column, 10 pt, 1.5 line spacing, chapter numbers I./A./1),
figures and tables after the references.  The publisher typesets the accepted
paper again, so this file only has to follow the template.

The official Korean template (template/JPEE_TEMPLATE_KO.docx) is opened and
its body replaced, so the page setup and base styles are the journal's own.

Two files are written from the same source:
  * the review version (REFOUND_JPEE_MANUSCRIPT.docx) without the author block,
    the acknowledgment and the author biographies, as the template requires
    for blind review;
  * the final version (REFOUND_JPEE_MANUSCRIPT_FINAL.docx), submitted after
    acceptance, with all of them (the acknowledgment only when the source has
    one; it was dropped on 2026-12-01).  A biography may start with a line
    ``![사진](photos/....jpg)`` to fill its photo box.  Text written as ==...== in the source is a
    value that has not been confirmed yet and is highlighted in yellow.
"""
from pathlib import Path
import copy
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.table import WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = HERE / 'PAPER_DRAFT_JPEE.md'
TEMPLATE = HERE / 'template' / 'JPEE_TEMPLATE_KO.docx'
OUT = HERE.parent / 'REFOUND_JPEE_MANUSCRIPT.docx'               # review version (blind)
OUT_FINAL = HERE.parent / 'REFOUND_JPEE_MANUSCRIPT_FINAL.docx'   # final version (after acceptance)
FINAL_ONLY = ('## 저자 정보', '# 감사의 글', '# 저 자 소 개')     # sections left out of the review version
IDENTIFYING = ('동양미래', 'Dongyang', '장진석', '권기원', '강환수', '장 진 석', 'Jinseok')
PHOTO_W, PHOTO_H = Mm(27), Mm(30)                                # photo box of the template (76.55 x 85.05 pt)
KOREAN_FONT = '휴먼명조'       # template: Korean text in Human Myeongjo
LATIN_FONT = 'Times New Roman'
BODY_PT = 10
ABSTRACT_KO_MAX, ABSTRACT_EN_MAX, KEYWORDS = 500, 200, 5
MATH_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/math'


def set_fonts(run, size=BODY_PT, bold=None, italic=None):
    run.font.name = LATIN_FONT
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn('w:rFonts'))
    if fonts is None:
        fonts = OxmlElement('w:rFonts')
        rpr.insert(0, fonts)
    fonts.set(qn('w:eastAsia'), KOREAN_FONT)
    fonts.set(qn('w:ascii'), LATIN_FONT)
    fonts.set(qn('w:hAnsi'), LATIN_FONT)
    return run


MATH_WORDS = {'\\ell': 'ℓ', '\\Delta': 'Δ', '\\tau': 'τ'}


def add_math(par, expr, size):
    """Inline symbols such as t_r-t_m: italic letters with subscripts."""
    for src, dst in MATH_WORDS.items():
        # In LaTeX the space after a control word only ends the word (\Delta a = Δa).
        expr = re.sub(re.escape(src) + r'(?![A-Za-z])\s*', dst, expr)
    expr = expr.replace('-', ' − ')
    for token in re.findall(r'[A-Za-zℓΔτ]_[A-Za-z0-9]|.', expr):
        if len(token) == 3 and token[1] == '_':
            set_fonts(par.add_run(token[0]), size, italic=True)
            set_fonts(par.add_run(token[2]), size, italic=True).font.subscript = True
        else:
            set_fonts(par.add_run(token), size, italic=token.isalpha())


INLINE = re.compile(r'(\\\(.*?\\\)|<sup>.*?</sup>|==.*?==|\*\*.*?\*\*|\*[^*]+\*)')


def add_text(par, text, size=BODY_PT, bold=None, italic=None, highlight=False, sup=False):
    """Markdown-lite: \\( math \\), *italic*, **bold**, <sup>superscript</sup>, ==unconfirmed== (yellow)."""
    text = text.replace('\\*', '*')
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith('\\('):
            add_math(par, part[2:-2], size)
        elif part.startswith('<sup>'):
            add_text(par, part[5:-6], size, bold, italic, highlight, sup=True)
        elif part.startswith('==') and part.endswith('==') and len(part) > 4:
            add_text(par, part[2:-2], size, bold, italic, highlight=True, sup=sup)
        elif part.startswith('**') and part.endswith('**') and len(part) > 4:
            add_text(par, part[2:-2], size, True, italic, highlight, sup)
        elif part.startswith('*') and part.endswith('*') and len(part) > 2:
            add_text(par, part[1:-1], size, bold, True, highlight, sup)
        else:
            run = set_fonts(par.add_run(part), size, bold=bold, italic=italic)
            if sup:
                run.font.superscript = True
            if highlight:
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return par


def m_run(text, upright=False):
    style = '<m:rPr><m:sty m:val="p"/></m:rPr>' if upright else ''
    return f'<m:r>{style}<m:t xml:space="preserve">{text}</m:t></m:r>'


def m_group(parts, begin='(', end=')'):
    """Delimited group; several parts are separated by commas."""
    parts = parts if isinstance(parts, list) else [parts]
    body = ''.join(f'<m:e>{part}</m:e>' for part in parts)
    return (f'<m:d><m:dPr><m:begChr m:val="{begin}"/><m:sepChr m:val=","/><m:endChr m:val="{end}"/></m:dPr>'
            f'{body}</m:d>')


def m_abs(inner):
    return m_group(inner, '|', '|')


def difference_equation():
    """D(x) = max(min(|s(x) - m - l(x)|, |s(x) - m|), |Da(x)|, |Db(x)|) as Office Math."""
    x = m_group(m_run('x'))
    first = m_abs(m_run('s') + x + m_run('−m−ℓ') + x)
    second = m_abs(m_run('s') + x + m_run('−m'))
    inner = m_run('min', True) + m_group([first, second])
    return (m_run('D') + x + m_run('=') + m_run('max', True)
            + m_group([inner, m_abs(m_run('Δa') + x), m_abs(m_run('Δb') + x)]))


class Builder:
    def __init__(self, final=False):
        self.final = final
        self.doc = Document(str(TEMPLATE))
        body = self.doc.element.body
        for child in list(body):
            if child.tag != qn('w:sectPr'):
                body.remove(child)
        self.text_width = self.doc.sections[0].page_width - self.doc.sections[0].left_margin - self.doc.sections[0].right_margin

    def par(self, text='', align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=BODY_PT, bold=None, indent=0, spacing=1.5,
            keep_next=False, style=None):
        p = self.doc.add_paragraph(style=style)
        p.alignment = align
        fmt = p.paragraph_format
        fmt.line_spacing = spacing
        fmt.space_before = fmt.space_after = Pt(0)
        if indent:
            fmt.first_line_indent = Pt(indent)
        fmt.keep_with_next = keep_next
        if text:
            add_text(p, text, size, bold)
        return p

    def blank(self):
        return self.par()

    def drop_trailing_blanks(self):
        """Remove empty spacer paragraphs at the end of the body (they can spill onto an otherwise empty page)."""
        body = self.doc.element.body
        while len(body) > 1 and body[-2].tag == qn('w:p') and not ''.join(body[-2].itertext()).strip():
            body.remove(body[-2])

    def heading1(self, text):
        self.blank()
        self.par(text, WD_ALIGN_PARAGRAPH.CENTER, bold=True, keep_next=True)

    def heading2(self, text):
        self.par(text, WD_ALIGN_PARAGRAPH.JUSTIFY, bold=True, keep_next=True)

    def equation(self, omml, number):
        p = self.par(align=WD_ALIGN_PARAGRAPH.RIGHT)
        math = parse_xml(f'<m:oMath xmlns:m="{MATH_NS}">{omml}</m:oMath>')
        p._element.append(math)
        set_fonts(p.add_run(f'               ({number})'))

    def reference(self, text):
        m = re.match(r'\[(\d+)\]\s+(.*)', text, flags=re.S)
        p = self.par(align=WD_ALIGN_PARAGRAPH.LEFT)
        p.paragraph_format.left_indent = Pt(21.3)
        p.paragraph_format.first_line_indent = Pt(-21.3)
        add_text(p, f'[{m[1]}] {m[2]}')

    def authors(self, blocks):
        """Author names and affiliations (template: line spacing 1.0; names centred, affiliations left)."""
        aligns = [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER]
        for k, blk in enumerate(blocks):
            align = aligns[k] if k < len(aligns) else WD_ALIGN_PARAGRAPH.JUSTIFY
            if k in (1, 2, 3, len(blocks) - 1):
                self.blank()
            self.par(blk, align, spacing=1.0, size=BODY_PT if k != len(blocks) - 1 else 9)
        self.blank()

    def biography(self, block):
        """One author: photo box on the left, name line and career lines on the right (template layout).

        A first line ``![사진](path)`` puts that photo in the box; without it the empty box of the template is kept.
        """
        lines = [line.rstrip() for line in block.splitlines() if line.strip()]
        photo_file = None
        if lines and lines[0].startswith('!['):
            photo_file = HERE / re.search(r'\((.*?)\)', lines.pop(0))[1]
        gap = Mm(5)
        widths = [PHOTO_W, gap, self.text_width - PHOTO_W - gap]
        table = self.doc.add_table(rows=1, cols=3)
        table.autofit = False
        row = table.rows[0]
        row.height, row.height_rule = PHOTO_H, WD_ROW_HEIGHT_RULE.AT_LEAST
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for j, column in enumerate(table.columns):
            column.width = widths[j]
        photo, _, text = row.cells
        for cell, width in zip(row.cells, widths):
            cell.width = width
        if photo_file is None:  # empty photo box with a frame, as in the template
            photo._tc.get_or_add_tcPr().append(parse_xml(
                '<w:tcBorders xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                + ''.join(f'<w:{side} w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                          for side in ('top', 'left', 'bottom', 'right'))
                + '</w:tcBorders>'))
        else:                   # the photo fills the box height without margins, as in published papers
            photo._tc.get_or_add_tcPr().append(parse_xml(
                '<w:tcMar xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                + ''.join(f'<w:{side} w:w="0" w:type="dxa"/>' for side in ('top', 'left', 'bottom', 'right'))
                + '</w:tcMar>'))
        photo._tc.get_or_add_tcPr().append(parse_xml(   # a photo lines up with the name line, as in published papers
            '<w:vAlign xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:val="%s"/>'
            % ('center' if photo_file is None else 'top')))
        bp = photo.paragraphs[0]
        bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if photo_file is None:
            set_fonts(bp.add_run('사 진'), 9)
        else:
            bp.paragraph_format.space_before = bp.paragraph_format.space_after = Pt(0)
            bp.paragraph_format.line_spacing = 1.0
            bp.add_run().add_picture(str(photo_file), height=PHOTO_H)
        for k, line in enumerate(lines):
            p = text.paragraphs[0] if k == 0 else text.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(0)
            add_text(p, line)
        self.blank()
        self.blank()

    def captions(self, block, align, keep_last):
        lines = block.splitlines()
        for k, line in enumerate(lines):
            m = re.fullmatch(r'\*\*(.*?)\*\*', line.strip())
            self.par(m[1], align, keep_next=keep_last or k < len(lines) - 1)

    def figure(self, path, caption):
        p = self.par(align=WD_ALIGN_PARAGRAPH.CENTER, keep_next=True, spacing=1.0)
        shape = p.add_run().add_picture(str(path), width=self.text_width)
        limit = Mm(105)  # keep a figure and its two caption lines on one page
        if shape.height > limit:
            shape.width, shape.height = int(shape.width * limit / shape.height), limit
        self.captions(caption, WD_ALIGN_PARAGRAPH.CENTER, keep_last=False)
        self.blank()

    def table(self, caption, block):
        self.captions(caption, WD_ALIGN_PARAGRAPH.LEFT, keep_last=True)
        rows = [[c.strip() for c in line.strip().strip('|').split('|')] for line in block.splitlines()]
        rows = [r for r in rows if not all(re.fullmatch(r'[-:]+', c) for c in r)]
        table = self.doc.add_table(rows=len(rows), cols=len(rows[0]))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        borders = parse_xml(
            '<w:tblBorders xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            + ''.join(f'<w:{side} w:val="single" w:sz="{size}" w:space="0" w:color="000000"/>'
                      for side, size in (('top', 8), ('bottom', 8), ('insideH', 4), ('insideV', 4)))
            + '</w:tblBorders>')
        table._element.tblPr.append(borders)
        table.autofit = False
        plain = [[re.sub(r'\\[()]|_', '', c) for c in row] for row in rows]
        longest = [max(max(len(w) for w in r[j].split() or ['']) for r in plain) + 2 for j in range(len(rows[0]))]
        total = [max(len(r[j]) for r in plain) + 2 for j in range(len(rows[0]))]
        weight = [max(lo, min(to, 34)) for lo, to in zip(longest, total)]
        widths = [int(self.text_width * w / sum(weight)) for w in weight]
        for j, column in enumerate(table.columns):
            column.width = widths[j]
        for i, row in enumerate(rows):
            tr_pr = table.rows[i]._tr.get_or_add_trPr()
            tr_pr.append(OxmlElement('w:cantSplit'))
            for j, cell_text in enumerate(row):
                cell = table.cell(i, j)
                cell.width = widths[j]
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.keep_with_next = i < len(rows) - 1
                add_text(p, cell_text, 9, bold=True if i == 0 else None)
        self.blank()


def build(final):
    text = SOURCE.read_text(encoding='utf-8')
    blocks = [b.strip() for b in text.split('\n\n') if b.strip()]
    blocks = [x for x in blocks if not x.startswith('> ')]  # editorial notes are not part of the paper
    if not final:  # blind review: drop the author block, the acknowledgment and the biographies
        kept, skipping = [], False
        for blk in blocks:
            if blk.startswith('#'):
                skipping = blk in FINAL_ONLY
            if not skipping:
                kept.append(blk)
        blocks = kept
    b = Builder(final)
    info = {'figures': 0, 'tables': 0, 'references': 0, 'biographies': 0}
    i, tail = 0, False
    while i < len(blocks):
        blk = blocks[i]
        i += 1
        if blk.startswith('# ') and not re.match(r'# ([IVX]+\.|참 고 문 헌|그림과 표|감사의 글|저 자 소 개)', blk):
            b.blank()
            b.par(blk[2:], WD_ALIGN_PARAGRAPH.CENTER, size=16, bold=True)
            b.blank()
            b.par(blocks[i], WD_ALIGN_PARAGRAPH.CENTER, size=14)   # English title
            i += 1
            b.blank()
            if not final:
                b.blank()  # author names and affiliations are added only in the final version
        elif blk == '## 저자 정보':
            end = next(k for k in range(i, len(blocks)) if blocks[k].startswith('#'))
            b.authors(blocks[i:end])
            i = end
        elif blk == '# 감사의 글':
            b.heading1('감사의 글')
            b.par(blocks[i], indent=10)
            i += 1
        elif blk == '# 저 자 소 개':
            b.drop_trailing_blanks()
            b.par('저 자 소 개', WD_ALIGN_PARAGRAPH.LEFT, bold=True).paragraph_format.page_break_before = True
            b.blank()
            tail = 'bios'
        elif tail == 'bios':
            b.biography(blk)
            info['biographies'] += 1
        elif blk == '## 요 약':
            info['abstract_ko'] = blocks[i]
            b.par('요 약', WD_ALIGN_PARAGRAPH.CENTER, bold=True)
            b.par(blocks[i])
            i += 1
            b.blank()
        elif blk == '## ABSTRACT':
            info['abstract_en'] = blocks[i]
            b.par('ABSTRACT', WD_ALIGN_PARAGRAPH.CENTER, bold=True)
            b.par(blocks[i])
            i += 1
            b.blank()
        elif blk.startswith('Key Words :'):
            info['keywords'] = [k.strip(' .') for k in blk.split(':', 1)[1].split(';')]
            p = b.par(align=WD_ALIGN_PARAGRAPH.LEFT)
            add_text(p, 'Key Words : ', bold=True)
            add_text(p, blk.split(':', 1)[1].strip())
        elif blk == '# 참 고 문 헌':
            b.heading1('참 고 문 헌')
            tail = 'refs'
        elif blk == '# 그림과 표':
            b.drop_trailing_blanks()
            b.par('그림과 표', WD_ALIGN_PARAGRAPH.CENTER, bold=True).paragraph_format.page_break_before = True
            b.blank()
            tail = 'floats'
        elif blk.startswith('# '):
            b.heading1(blk[2:])
        elif blk.startswith('## '):
            b.heading2(blk[3:])
        elif blk.startswith('\\['):
            n = int(re.search(r'\\tag\{(\d+)\}', blk)[1])
            b.equation(difference_equation(), n)
        elif blk.startswith('![그림'):
            path = HERE / re.search(r'\((.*?)\)', blk)[1]
            b.figure(path, blocks[i])
            i += 1
            info['figures'] += 1
        elif blk.startswith('**표 '):
            b.table(blk, blocks[i])
            i += 1
            info['tables'] += 1
        elif tail == 'refs':
            b.reference(blk)
            info['references'] += 1
        else:
            b.par(blk, indent=10)
    ko, en = info['abstract_ko'], info['abstract_en']
    assert len(ko) <= ABSTRACT_KO_MAX, f'Korean abstract has {len(ko)} characters (limit {ABSTRACT_KO_MAX})'
    assert len(en.split()) <= ABSTRACT_EN_MAX, f'English abstract has {len(en.split())} words (limit {ABSTRACT_EN_MAX})'
    assert len(info['keywords']) == KEYWORDS and info['keywords'] == sorted(info['keywords'], key=str.lower)
    assert info['references'] >= 10
    b.drop_trailing_blanks()   # a spacer after the last table must not spill onto an empty page
    b.doc.core_properties.author = ''
    b.doc.core_properties.last_modified_by = ''
    b.doc.core_properties.title = ''
    out = OUT_FINAL if final else OUT
    b.doc.save(str(out))
    body = '\n'.join(p.text for p in Document(str(out)).paragraphs)
    body += '\n'.join(c.text for t in Document(str(out)).tables for r in t.rows for c in r.cells)
    if final:
        assert info['biographies'] >= 1
    else:  # nothing that identifies the authors may remain in the blind version
        found = [w for w in IDENTIFYING if w in body]
        assert not found and '==' not in body and '감사의 글' not in body, f'review version identifies authors: {found}'
    print({'docx': out.relative_to(ROOT).as_posix(), 'abstract_ko_chars': len(ko), 'abstract_en_words': len(en.split()),
           'keywords': info['keywords'], 'figures': info['figures'], 'tables': info['tables'],
           'references': info['references'], 'biographies': info['biographies']})


if __name__ == '__main__':
    build(final=False)
    build(final=True)
