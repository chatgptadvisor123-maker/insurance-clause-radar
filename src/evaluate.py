"""실행 결과(앱이 저장한 run)를 앱과 같은 규칙으로 채점한다.

사용법: python src/evaluate.py data/results/<run>.json [<run2>.json ...]
- 인용 원문 일치: 공백을 모두 지운 뒤 인용문이 약관 원문(105개 조항 중 어디든)에 그대로 들어 있는가
- 조항 위치 정확: 인용문이 모델이 적은 조항(location) 원문 안에 있는가
- 정답 적중: 상품요약서에서 뽑은 18개 항목마다, 해당 조항(targets)을 가리키는 원문 일치 인용 중
  인용+설명에 키워드가 하나라도 들어간 것이 있는가
"""
import json, re, sys, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(R, 'app/data.json'), encoding='utf-8'))
BY = {c['cid']: c for c in D['clauses']}
TYPES = {'EXCL', 'WAIT', 'LIMIT', 'DEF', 'DUTY', 'COST', 'PROC'}
import unicodedata
# PDF가 일부 한자를 호환용 코드(U+F900~FAFF, 예: 連=U+F99A)로 담고 있어 표준 한자로 맞춘 뒤 대조한다 (앱과 같은 규칙)
norm = lambda s: re.sub(r'\s+', '', re.sub(r'[\uF900-\uFAFF]', lambda m: unicodedata.normalize('NFKC', m.group()), str(s or '')))
ALL = [norm(c['text']) for c in D['clauses']]


def stated_cid(it):
    """SKILL이 적은 위치('제4조②', '별표1')를 조항ID로 바꾼다. 앱의 resolve()와 같은 규칙."""
    raw = str(it.get('loc_raw') or '')
    m = re.search(r'제\s*(\d+)\s*조(?:\s*의\s*(\d+))?|별표\s*(\d+)', raw)
    co = str(it.get('location', '')).split('-')[0]
    if not m or co not in ('SS', 'KB'):
        return it.get('loc_stated')
    return f"{co}-별표{m.group(3)}" if m.group(3) else f"{co}-{m.group(1)}" + (f"의{m.group(2)}" if m.group(2) else '')


def check(it):
    q = norm(it.get('quote'))
    c = BY.get(it.get('location'))
    # SKILL이 적은 조 번호(loc_stated)와 인용이 실제로 있는 조항이 같아야 위치 정확으로 본다 (앱과 같은 규칙)
    loc = bool(c) and len(q) > 3 and q in norm(c['text']) and (not stated_cid(it) or stated_cid(it) == it.get('location'))
    anyw = loc or (len(q) > 3 and any(q in t for t in ALL))
    return {**it, 'verbatim': anyw, 'locOk': loc, 'typeOk': it.get('risk_type') in TYPES}


def score(items):
    items = [check(i) for i in items]
    gold = []
    for g in D['gold']:
        hit = next((i for i in items if i['verbatim'] and i.get('location') in g['targets']
                    and any(norm(k) in norm(i.get('quote', '') + ' ' + str(i.get('plain', ''))) for k in g['keywords'])), None)
        gold.append({'id': g['id'], 'hit': bool(hit), 'severity': hit and hit.get('severity'), 'type': hit and hit.get('risk_type'),
                     'expect_severity': g['expect_severity']})
    n = len(items)
    sev = {k: sum(i.get('severity') == k for i in items) for k in ('high', 'medium', 'low')}
    return {
        'items': n, 'verbatim': sum(i['verbatim'] for i in items), 'loc_ok': sum(i['locOk'] for i in items),
        'type_ok': sum(i['typeOk'] for i in items), 'severity': sev,
        'proc_high': sum(i.get('risk_type') == 'PROC' and i.get('severity') == 'high' for i in items),
        'gold_hit': sum(g['hit'] for g in gold), 'gold_n': len(gold),
        'gold_sev_match': sum(g['hit'] and g['severity'] == g['expect_severity'] for g in gold),
        'articles_flagged': len({i.get('location') for i in items}),
        'by_company': {co: sum(i.get('location', '').startswith(co + '-') for i in items) for co in ('SS', 'KB')},
        'gold': gold,
    }


if __name__ == '__main__':
    # 인자: 실행 결과 JSON (앱이 저장한 results.json처럼 runs 배열을 담은 파일도 됨)
    for p in sys.argv[1:]:
        j = json.load(open(p, encoding='utf-8'))
        for run in j.get('runs', [j]):
            m = score(run['items'])
            print(run.get('id', os.path.basename(p)), json.dumps({k: v for k, v in m.items() if k != 'gold'}, ensure_ascii=False))
            print('  missed:', [g['id'] for g in m['gold'] if not g['hit']])
