"""Build the reply letter (MS Word) from REPLY_LETTER.md with the layout helpers of the manuscript builder.

The reviewers read this file, so it must not contain the authors' names or the school.
Text written as ==...== is still open and is highlighted in yellow; the build reports how many are left.
"""
from pathlib import Path
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_jpee_docx import Builder, IDENTIFYING  # noqa: E402

SOURCE = HERE / 'REPLY_LETTER.md'
OUT = HERE.parents[1] / 'REFOUND_JPEE_REPLY_LETTER.docx'


def main():
    text = SOURCE.read_text(encoding='utf-8')
    blocks = [b.strip() for b in text.split('\n\n') if b.strip() and not b.strip().startswith('> ')]
    b = Builder()
    for blk in blocks:
        if blk.startswith('# '):
            b.par(blk[2:], WD_ALIGN_PARAGRAPH.CENTER, size=15, bold=True)
            b.blank()
        elif blk.startswith('## '):
            b.blank()
            b.par(blk[3:], WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True, keep_next=True)
        elif blk.startswith('|'):
            b.table('', blk)
        else:
            b.par(blk, keep_next=blk.startswith('**의견'))
            if blk.startswith('**고친 곳'):
                b.blank()
    b.drop_trailing_blanks()
    b.doc.core_properties.author = b.doc.core_properties.last_modified_by = b.doc.core_properties.title = ''
    b.doc.save(str(OUT))
    doc = Document(str(OUT))
    body = '\n'.join(p.text for p in doc.paragraphs) + '\n'.join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    found = [w for w in IDENTIFYING if w in body]
    assert not found, f'reply letter identifies authors: {found}'
    print({'docx': OUT.name, 'open_items': text.split('\n\n', 2)[2].count('==') // 2})


if __name__ == '__main__':
    main()
