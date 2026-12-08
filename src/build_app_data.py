"""앱이 읽는 app/data.json을 만든다: 두 회사 주계약 조항, 정답 체크리스트, 분쟁 사례, 프롬프트."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def jl(p): return [json.loads(l) for l in open(os.path.join(R, p), encoding='utf-8')]
data = {
  'companies': [
    {'id': 'SS', 'name': '삼성생명', 'product': '삼성 인터넷 비갱신 암보험(2601)(무배당,무해약환급금형)', 'doc': '주계약 약관 (공시 PDF 36~80쪽)'},
    {'id': 'KB', 'name': '교보생명', 'product': '교보통합암보험(무배당)', 'doc': '주계약 약관 (공시용 통합약관 2026.06.29, 35~81쪽)'}],
  'clauses': jl('data/terms/samsung_main.jsonl') + jl('data/terms/kyobo_main.jsonl'),
  'gold': json.load(open(os.path.join(R, 'data/gold/gold.json'), encoding='utf-8'))['items'],
  'cases': json.load(open(os.path.join(R, 'data/cases/cases.json'), encoding='utf-8')),
  'prompts': {v: open(os.path.join(R, f'prompts/{v}.md'), encoding='utf-8').read()
              for v in ('v1', 'v2') if os.path.exists(os.path.join(R, f'prompts/{v}.md'))},
}
for c in data['clauses']:
    c.pop('page', None) if False else None
out = os.path.join(R, 'app/data.json')
json.dump(data, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print(out, os.path.getsize(out), 'bytes', len(data['clauses']), 'clauses', list(data['prompts']))
