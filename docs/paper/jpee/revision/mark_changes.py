"""12/7 투고본과 비교해 수정본의 바뀐 글자만 빨간색으로 표시한다(학회 수정본 제출 요건).

심사용과 저자 정보 포함본을 각각 만든다. 먼저 build_jpee_docx.py와 build_with_authors.py를 실행한다.
"""
import copy
import difflib
import re
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

PAPER = Path(__file__).resolve().parents[2]
SUBMITTED = PAPER / 'jpee' / 'submitted'
JOBS = (
    (SUBMITTED / 'REFOUND_JPEE_REVIEW_VERSION_2026-12-07.docx', PAPER / 'REFOUND_JPEE_MANUSCRIPT.docx',
     SUBMITTED / 'REFOUND_JPEE_REVISION_REVIEW_RED.docx'),
    (SUBMITTED / 'REFOUND_JPEE_ORIGINAL_WITH_AUTHORS_2026-12-07.docx', SUBMITTED / 'REFOUND_JPEE_REVISION_WITH_AUTHORS.docx',
     SUBMITTED / 'REFOUND_JPEE_REVISION_WITH_AUTHORS_RED.docx'),
)
T, R, P, MT, MR = qn('w:t'), qn('w:r'), qn('w:p'), qn('m:t'), qn('m:r')
SENTENCE = re.compile(r'(?<=[a-z다\])%]\.)\s+(?=\S)')


def text(p):
    return ''.join(n.text or '' for n in p.iter(T, MT)).replace('\xa0', ' ')


def sentences(value):
    """(start, end) spans of the sentences in a paragraph."""
    start = 0
    for m in SENTENCE.finditer(value):
        yield start, m.start()
        start = m.end()
    if start < len(value):
        yield start, len(value)


def changed(new, old):
    """Changed (start, end) spans of `new` against its counterpart, word by word."""
    a, b = [m.group() for m in re.finditer(r'\S+', old)], list(re.finditer(r'\S+', new))
    for tag, _, _, j1, j2 in difflib.SequenceMatcher(None, a, [m.group() for m in b], autojunk=False).get_opcodes():
        if tag in ('replace', 'insert'):
            yield b[j1].start(), b[j2 - 1].end()


def paint(run):
    prop = run.find(qn('w:rPr'))
    if prop is None:
        prop = OxmlElement('w:rPr')
        math = run.find(qn('m:rPr'))
        run.insert(0 if math is None else 1, prop)
    color = prop.find(qn('w:color'))
    if color is None:
        color = OxmlElement('w:color')
        after = [qn('w:' + n) for n in ('spacing', 'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect', 'bdr',
                                        'shd', 'fitText', 'vertAlign', 'rtl', 'cs', 'em', 'lang', 'eastAsianLayout')]
        spot = next((c for c in prop if c.tag in after), None)
        prop.append(color) if spot is None else spot.addprevious(color)
    for key in list(color.attrib):
        del color.attrib[key]
    color.set(qn('w:val'), 'FF0000')


def colour(p, spans):
    red = set()
    for a, b in spans:
        red.update(range(a, b))
    if not red:
        return 0
    pos = 0
    for node in list(p.iter(T, MT)):
        value = node.text or ''
        flags = [pos + i in red for i in range(len(value))]
        pos += len(value)
        if not any(flags):
            continue
        run = node.getparent()
        if all(flags) or run.tag == MR:
            paint(run)
            continue
        assert run.tag == R and len(run.findall(T)) == 1 and all(c.tag in (qn('w:rPr'), T) for c in run)
        i = 0
        while i < len(value):
            j = i
            while j < len(value) and flags[j] == flags[i]:
                j += 1
            piece = copy.deepcopy(run)
            piece.find(T).text = value[i:j]
            piece.find(T).set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            if flags[i]:
                paint(piece)
            run.addprevious(piece)
            i = j
        run.getparent().remove(run)
    return len(red)


def rows(table):
    return [[' '.join(text(p) for p in c.iter(P)) for c in r.iter(qn('w:tc'))] for r in table.iter(qn('w:tr'))]


def mark(old_path, new_path, out_path):
    old, new = Document(old_path).element.body, Document(new_path)
    old_text = [text(p) for p in old.findall(P)]
    known = [v[a:b] for v in old_text for a, b in sentences(v)]
    exact = set(known)
    old_rows = [r for t in old.findall(qn('w:tbl')) for r in rows(t)]
    before = [text(p) for p in new.element.body.iter(P)]
    total = 0
    for block in new.element.body:
        if block.tag == P:
            value, spans = text(block), []
            for a, b in sentences(value):
                s = value[a:b]
                if s in exact or not s.strip():
                    continue
                near = max(known, key=lambda k: difflib.SequenceMatcher(None, k, s, autojunk=False).ratio()
                           if abs(len(k) - len(s)) < 0.5 * max(len(k), len(s)) else 0)
                close = difflib.SequenceMatcher(None, near, s, autojunk=False).ratio() >= 0.8
                spans += [(a + x, a + y) for x, y in changed(s, near)] if close else [(a, b)]
            total += colour(block, spans)
        elif block.tag == qn('w:tbl'):
            for row in block.iter(qn('w:tr')):
                cells = list(row.iter(qn('w:tc')))
                values = [' '.join(text(p) for p in c.iter(P)) for c in cells]
                if values in old_rows:
                    continue
                near = max(old_rows, key=lambda o: (len(set(o) & set(values)), o[0] == values[0]))
                match = len(set(near) & set(values)) * 2 > len(near) or near[0] == values[0]
                for c, value in zip(cells, values):
                    if not (match and value in near):
                        for p in c.iter(P):
                            total += colour(p, [(0, len(text(p)))])
    assert [text(p) for p in new.element.body.iter(P)] == before, 'text changed while colouring'
    new.save(out_path)
    print(out_path.name, 'red characters:', total, 'of', sum(map(len, before)))


if __name__ == '__main__':
    for job in JOBS:
        mark(*job)
