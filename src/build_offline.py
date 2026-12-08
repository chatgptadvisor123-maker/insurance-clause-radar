"""로그인 없이 더블클릭으로 열리는 단일 HTML(app/demo_offline.html)을 만든다.

app/index.html에 data.json과 (있으면) results.json을 그대로 넣어, 서버나 claude.ai 없이 동작하게 한다.
Claude 호출 기능이 없으므로 실시간 분석은 키워드 규칙으로 대체되고, 전체 실행 버튼은 숨긴다.
사용법: python src/build_offline.py [results.json 경로]
"""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(f'{R}/app/index.html', encoding='utf-8').read()
data = open(f'{R}/app/data.json', encoding='utf-8').read()
rp = sys.argv[1] if len(sys.argv) > 1 else f'{R}/app/results.json'
results = open(rp, encoding='utf-8').read() if os.path.exists(rp) else '{"runs":[]}'
n_runs = len(json.loads(results).get('runs', []))
safe = lambda s: s.replace('<', '\\u003c')
emb = (f'<script type="application/json" id="emb-data">{safe(data)}</script>\n'
       f'<script type="application/json" id="emb-results">{safe(results)}</script>\n')
rep = [
    ("try{S.d=await (await fetch('data.json')).json()}catch(e){$('#status').textContent='데이터를 불러오지 못했습니다.';return}",
     "S.d=JSON.parse(document.getElementById('emb-data').textContent);"),
    ("try{const r=await fetch('results.json');if(r.ok){const j=await r.json();for(const run of j.runs||[])S.runs[run.id]=run}}catch(e){}",
     "{const j=JSON.parse(document.getElementById('emb-results').textContent);for(const run of j.runs||[])S.runs[run.id]=run}"),
    ('<title>암보험 약관 형광펜</title>', '<title>암보험 약관 형광펜 (오프라인)</title>'),
    ('<div class="status" id="status">불러오는 중…</div>', '<div class="status" id="status">불러오는 중…</div><div class="status" style="margin-left:0;color:var(--red)">오프라인 보기 · 실시간 분석은 키워드 규칙</div>'),
    ('<div class="runbox">', '<div class="runbox" hidden>'),
    ('<p class="note">전체 실행은 조항 묶음(21개)마다', '<p class="note" hidden>전체 실행은 조항 묶음(21개)마다'),
    ('<body>', '<body>\n' + emb),
]
for a, b in rep:
    assert a in html, a[:60]
    html = html.replace(a, b, 1)
out = f'{R}/app/demo_offline.html'
open(out, 'w', encoding='utf-8').write(html)
print(out, round(len(html) / 1e6, 2), 'MB', 'runs', n_runs)
