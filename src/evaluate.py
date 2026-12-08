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
norm = lambda s: re.sub(r'\s+', '', str(s or ''))
ALL = [norm(c['text']) for c in D['clauses']]


def check(it):
    q = norm(it.get('quote'))
    c = BY.get(it.get('location'))
    loc = bool(c) and len(q) > 3 and q in norm(c['text'])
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
    for p in sys.argv[1:]:
        run = json.load(open(p, encoding='utf-8'))
        m = score(run['items'])
        print(os.path.basename(p), json.dumps({k: v for k, v in m.items() if k != 'gold'}, ensure_ascii=False))
        print('  missed:', [g['id'] for g in m['gold'] if not g['hit']])
