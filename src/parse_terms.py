"""약관 PDF의 주계약 부분을 조(條) 단위로 나눠 JSONL로 저장한다.

사용법: python src/parse_terms.py <pdf> <시작쪽> <끝쪽> <회사코드> <출력.jsonl> [--gap]
  --gap : 글자 간격으로 띄어쓰기를 복원한다(교보 약관처럼 추출 시 띄어쓰기가 사라지는 PDF용).

v1에서는 page.get_text()를 그대로 썼다. 교보 약관에서 띄어쓰기가 모두 사라져
("이보험계약(이하‘계약’이라합니다)") 사람이 읽기 어렵고 인용 대조도 불안정했다.
v2에서 글자 좌표 사이 간격이 글자 크기의 18%를 넘으면 공백을 넣도록 고쳤다.
"""
import json, re, sys
import pymupdf

ART = re.compile(r'^제\s*(\d+)\s*조(?:\s*의\s*(\d+))?\s*[\(\[（]\s*(.+?)\s*[\)\]）]\s*$')


def page_text_gap(page, ratio=0.18):
    lines = []
    for b in page.get_text('rawdict')['blocks']:
        for l in b.get('lines', []):
            s, prev = '', None
            for sp in l['spans']:
                for c in sp['chars']:
                    if prev is not None and c['bbox'][0] - prev['bbox'][2] > sp['size'] * ratio:
                        s += ' '
                    s += c['c']
                    prev = c
            lines.append(s)
    return '\n'.join(lines)


def clean_lines(text):
    out = []
    for ln in text.split('\n'):
        ln = re.sub(r'[ \t ]+', ' ', ln).strip()
        if not ln or re.fullmatch(r'-?\s*\d{1,3}\s*-?', ln):  # 쪽 번호
            continue
        if re.fullmatch(r'(교보통합암보험 ?\(무배당\) ?약관|주계약 약관)', ln):  # 머리글
            continue
        out.append(ln)
    return out


def norm_heading(ln):
    return re.sub(r'\s+', ' ', ln.replace('제 ', '제').replace(' 조', '조'))


def parse(pdf, a, b, company, gap=False, bracket=None):
    d = pymupdf.open(pdf)
    rows, cur, part = [], None, None
    for i in range(a - 1, b):
        txt = page_text_gap(d[i]) if gap else d[i].get_text()
        lines = clean_lines(txt)
        j = 0
        while j < len(lines):
            ln = lines[j]
            j += 1
            # 조 제목이 두 줄로 끊긴 경우 이어 붙인다 (예: 제29조(… 계약의 해 / 지))
            if re.match(r'^제\s*\d+\s*조(\s*의\s*\d+)?\s*[\(\[（]', ln) and not ART.match(ln) and (ln.count('(') + ln.count('[')) > (ln.count(')') + ln.count(']')) and j < len(lines) and len(lines[j]) < 15 and re.search(r'[\)\]）]\s*$', lines[j]):
                ln = ln + lines[j]
                j += 1
            m = ART.match(ln)
            # 삼성 약관은 조 제목을 [ ]로 쓴다. 본문 속 '제3조(보험금의 지급사유)에 …' 같은 인용을 제목으로 오인하지 않게 한다
            if m and bracket and bracket not in ln[:ln.find(m.group(3))]:
                m = None
            if m and len(m.group(3)) < 60:
                no = m.group(1) + (('의' + m.group(2)) if m.group(2) else '')
                cur = {'cid': f'{company}-{no}', 'company': company, 'article': f'제{no}조',
                       'title': m.group(3), 'page': i + 1, 'lines': []}
                rows.append(cur)
                continue
            if re.match(r'^제\s*\d+\s*관', ln):
                part = ln
                continue
            if cur is not None:
                cur['lines'].append(ln)
    out = []
    for idx, r in enumerate(rows):
        body = join_korean(r.pop('lines'))
        # 마지막 조 뒤에 붙은 별표를 떼어 별도 단위로 만든다 (재해·장해분류표 등은 제외)
        if idx < len(rows) - 1:
            r['text'] = body.strip(); out.append(r); continue
        parts = re.split(r'(?<=[다\.\)])\s+(?=\(\s*별표\s*\d+\s*\)\s|별표\d+\s)', body)
        r['text'] = parts[0].strip()
        out.append(r)
        for ptxt in parts[1:]:
            m = re.match(r'\(?\s*별표\s*(\d+)\s*\)?\s*(.{0,80})', ptxt)
            if not m:
                continue
            n = int(m.group(1))
            title = m.group(2).split('\n')[0].strip()
            if any(k in title.replace(' ', '') for k in ('재해', '장해', '적립이율')) or n > 8:
                continue
            out.append({'cid': f'{company}-별표{n}', 'company': company, 'article': f'별표{n}',
                        'title': title[:60], 'page': r['page'], 'text': ptxt.strip()})
    # 목차에 나온 같은 조 번호(본문보다 짧음)는 버리고 본문을 남긴다
    best = {}
    for r in out:
        if r['cid'] not in best or len(r['text']) > len(best[r['cid']]['text']):
            best[r['cid']] = r
    return [r for r in out if best[r['cid']] is r]


def join_korean(lines):
    """줄바꿈으로 끊긴 문장을 잇는다. 항(①)·호(1.)·목(가.)으로 시작하는 줄은 새 줄로 둔다."""
    out = ''
    for ln in lines:
        new_item = re.match(r'^([①-⑳]|\d+\.\s|[가-하]\.\s|\[|【|※|<|\(\d+\)|-\s)', ln)
        if not out:
            out = ln
        elif new_item:
            out += '\n' + ln
        else:
            # 한글-한글 사이 줄바꿈은 대개 단어 중간에서 끊긴 것이므로 붙이고, 그 밖에는 띄운다
            glue = '' if re.search(r'[가-힣]$', out) and re.match(r'^[가-힣]', ln) else ' '
            out += glue + ln
    return re.sub(r' {2,}', ' ', out)


if __name__ == '__main__':
    pdf, a, b, company, outp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    rows = parse(pdf, a, b, company, gap='--gap' in sys.argv, bracket='[' if '--bracket' in sys.argv else None)
    with open(outp, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(outp, len(rows), 'articles', sum(len(r['text']) for r in rows), 'chars')
