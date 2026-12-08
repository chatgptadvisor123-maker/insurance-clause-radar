"""report.html의 자리표시자를 eval/v1_summary.json, eval/v2_summary.json 값으로 채워 report_filled.html을 만든다."""
import json, os, sys, collections
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
v1 = json.load(open(f'{R}/eval/v1_summary.json')); s = json.load(open(f'{R}/eval/v2_summary.json'))
gold = {g['id']: g for g in json.load(open(f'{R}/data/gold/gold.json'))['items']}
A1, A2 = s['v1'], s['v2']
SEV = {'high': '높음', 'medium': '중간', 'low': '낮음'}
github = sys.argv[1] if len(sys.argv) > 1 else 'https://github.com/(아이디)/insurance-clause-radar'


def summ(runs):
    t = collections.Counter(r.split()[1] for r in runs); v = collections.Counter(r.split()[0] for r in runs)
    return ' · '.join(f'{k} {n}' for k, n in t.most_common()) + ' / ' + ' · '.join(f'{SEV[k]} {n}' for k, n in v.most_common())


rows = []
for gid in ['SS-G1', 'KB-G1', 'SS-G2', 'KB-G2', 'KB-G3', 'SS-G6', 'KB-G6', 'SS-G7', 'SS-G9', 'KB-G9']:
    g = gold[gid]
    r1 = v1['gold_sev_type_by_run'][gid].split('|'); r2 = s['gold_v2'][gid]
    rows.append(f"<tr><td>{gid} {g['item']}</td><td>{'/'.join(g['expect_type'])} · {SEV[g['expect_severity']]}</td><td>{summ(r1)}</td><td>{summ(r2)}</td></tr>")

def row(name, a, b, judge):
    return f'<tr><td>{name}</td><td class="n">{a}</td><td class="n">{b}</td><td>{judge}</td></tr>'
mean = lambda x: round(sum(x) / len(x), 1)
t = ['<tr><th>지표</th><th class="n">v1 (5회)</th><th class="n">v2 (3회)</th><th>판정</th></tr>',
     row('① 정답 적중', '18/18 (5회 모두)', '18/18 (3회 모두)', '유지'),
     row('② 인용 원문 일치', f"{A1['verb_pct']}%", f"{A2['verb_pct']}%", '개선 (진짜 오류 3건 → 0건)'),
     row('③ 조항 위치 정확', f"{A1['loc_pct']}%", f"{A2['loc_pct']}%", '개선'),
     row('④ 조항·유형 일치도 (Jaccard)', A1['jacTypeLoc'], A2['jacTypeLoc'], '개선, 목표 0.8엔 못 미침'),
     row('④ 같은 인용의 위험도 일치율', f"{A1['sev_agree']}%", f"{A2['sev_agree']}%", '개선'),
     row('④ 정답 18개 중 유형이 실행마다 같은 것', f"{A1['gold_type_stable']} (앞 3회만: {A1['gold_first3']['type_stable']})", A2['gold_type_stable'], '개선'),
     row('정답 유형이 기대와 일치', f"{A1['gold_type_pct']}%", f"{A2['gold_type_pct']}%", '개선'),
     row('⑤ 실행당 표시 문장 수', A1['items_mean'], A2['items_mean'], '9.5% 감소, 여전히 많음'),
     row('⑤ 경고 붙은 조항 비율', f"{A1['arts_pct']}%", f"{A2['arts_pct']}%", '감소'),
     row('⑤ 같은 인용 중복 (실행당)', mean(A1['dup']), mean(A2['dup']), '<b>개선 안 됨</b>'),
     row("⑥ '위험 높음' 비율", f"{A1['high_pct']}%", f"{A2['high_pct']}%", '감소'),
     row("⑥ '애매해서 한 단계 높임' 설명 (실행당)", mean(A1['amb']), mean(A2['amb']), '사라짐'),
     row("⑥ '발췌문에 없음' 설명 (실행당)", mean(A1['noctx']), mean(A2['noctx']), '사라짐'),
     row('⑥ 정답 위험도가 기대와 일치', f"{A1['gold_sev_pct']}%", f"{A2['gold_sev_pct']}%", '<b>나빠짐</b> (아래 설명)'),
     row('단서(다만·단) 함께 적은 항목 (실행당)', mean(A1['exceptions']), mean(A2['exceptions']), '감소 — 확인 필요')]

disc = f"""<p><b>좋아진 것</b>: 인용은 3회 586건 모두 원문과 일치했고 위치도 모두 맞았다. "애매해서 한 단계 높게 봤다", "발췌문에 없다" 같은 설명이 실행당 20~30건에서 0~1건으로 사라졌고, '위험 높음'은 {A1['high_pct']}%에서 {A2['high_pct']}%로 내려갔다. 반복 일관성은 조항·유형 일치도 {A1['jacTypeLoc']}→{A2['jacTypeLoc']}, 위험도 일치율 {A1['sev_agree']}%→{A2['sev_agree']}%로 올랐다. "1년 미만 50% 감액"(KB-G2)은 v1에서 LIMIT 3회·WAIT 2회로 흔들렸지만 v2에서는 3회 모두 WAIT였다. 해약환급금 항목은 v2에서 넓힌 COST로 3회 모두 분류됐다.</p>
<p><b>부작용 — 새로 생긴 문제</b>: 정답 위험도 일치율은 {A1['gold_sev_pct']}%에서 {A2['gold_sev_pct']}%로 <b>떨어졌다</b>. 원인은 가장 중요한 항목인 '암에서 제외되는 질병'(SS-G1, KB-G1)이 v1에서는 5회 모두 '높음'이었는데 v2에서는 3회 모두 '중간'이 된 것이다. 정의 조항은 "암에 해당하지 않습니다"라고만 쓰고 "보험금을 지급하지 않는다"는 결과를 다른 조(지급사유)에 적는다. v2의 "결과가 원문에 없으면 중간까지" 규칙이 이 경우를 낮춰 버렸다. 과장을 줄이려던 수정이 진짜 핵심 위험까지 낮춘 셈이다. <b>다음 수정안(v3)</b>: "정의·분류표가 어떤 질병을 '암'에서 뺀다고 쓰면, 그 질병은 암 진단보험금이 0원이므로 높음"을 위험도 기준에 명시한다.</p>
<p><b>고치지 못한 것</b>: 같은 인용 중복은 실행당 {mean(A1['dup'])}건에서 {mean(A2['dup'])}건으로 거의 그대로다. v1 결과를 직접 보면 분류표마다 반복되는 같은 안내 문구(예: 자궁암·전립선암 분류표의 "진단 이후 한국표준질병·사인분류의 개정으로…")를 조항마다 따로 넣은 경우가 많았다. 같은 묶음 안에서도 반복되어 지시를 추가해도 줄지 않았다. 지시보다는 결과를 합친 뒤 코드로 같은 문구를 하나로 묶는 후처리가 확실한 해법이다. 또 단서를 함께 적은 항목이 실행당 {mean(A1['exceptions'])}건에서 {mean(A2['exceptions'])}건으로 줄었는데, 표시 문장 자체가 줄어든 영향인지 단서를 빠뜨린 것인지는 표본을 직접 확인해야 한다. 표시 문장 수도 {A1['items_mean']}개에서 {A2['items_mean']}개로 10% 줄었을 뿐이라, 소비자 화면에서는 위험도 순 정렬과 검색으로 보완했다.</p>"""

headline = (f"경고 표시 {A1['items_mean']}→{A2['items_mean']}개, '위험 높음' {A1['high_pct']}%→{A2['high_pct']}%, 유형 일치도 {A1['jacTypeLoc']}→{A2['jacTypeLoc']}, "
            f"인용 원문 일치 {A2['verb_pct']}%로 좋아졌지만, 가장 중요한 '암 정의 제외' 항목의 위험도가 '높음'에서 '중간'으로 내려가는 부작용과 중복이 줄지 않는 문제가 남았다")
h = open(f'{R}/report/report.html', encoding='utf-8').read()
for k, v in {'{{GITHUB}}': github, '{{V2_HEADLINE}}': headline, '{{V1_VERB_FIXED}}': f"{A1['verb_pct']}%({A1['verb']})",
             '{{GOLD_ROWS}}': '\n'.join(rows), '{{V1V2_TABLE}}': '\n'.join(t), '{{V2_DISCUSSION}}': disc}.items():
    h = h.replace(k, v)
assert '{{' not in h
open(f'{R}/report/report_filled.html', 'w', encoding='utf-8').write(h)
print('ok')
