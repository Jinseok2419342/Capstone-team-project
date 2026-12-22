"""최종본 워드에서 권기원의 노란 칸 줄만 뺀 '저자 정보 포함본'을 만든다(제출 화면이 요구할 때 사용)."""
from pathlib import Path

from docx import Document

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
PAPER = Path(__file__).resolve().parents[2]
SOURCE = PAPER / 'REFOUND_JPEE_MANUSCRIPT_FINAL.docx'
OUTPUT = PAPER / 'jpee' / 'submitted' / 'REFOUND_JPEE_REVISION_WITH_AUTHORS.docx'


def text(paragraph):
    return ''.join(node.text or '' for node in paragraph.iter(W + 't'))


document = Document(SOURCE)
body = document.element.body
for paragraph in list(body.iter(W + 'p')):
    if text(paragraph).startswith('권 기 원 (Kiwon Kwon)_'):
        for run in list(paragraph.iter(W + 'r')):
            if run.find('.//' + W + 'highlight') is not None:
                run.getparent().remove(run)
        for node in paragraph.iter(W + 't'):
            node.text = (node.text or '').rstrip('_')
    elif paragraph.find('.//' + W + 'highlight') is not None:
        paragraph.getparent().remove(paragraph)
assert body.find('.//' + W + 'highlight') is None
assert [text(p) for p in body.iter(W + 'p') if '권 기 원' in text(p)] == ['권 기 원 (Kiwon Kwon)']
document.save(OUTPUT)
print(OUTPUT.name)
