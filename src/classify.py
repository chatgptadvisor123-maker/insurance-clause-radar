"""앱의 '전체 실행'과 같은 방식으로 Anthropic API를 직접 호출해 재현한다 (선택 사항).

사용법: ANTHROPIC_API_KEY=... python src/classify.py v2 > data/results/v2-api.json
앱과 같은 프롬프트(prompts/vX.md), 같은 입력 묶음(약 6,500자 단위), 같은 안내문을 쓴다.
실제 보고서의 수치는 앱(claude.ai 아티팩트)에서 실행해 저장한 결과로 계산했다.
"""
import json, os, sys, re
import anthropic

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(R, 'app/data.json'), encoding='utf-8'))
HARNESS = ('\n\n## 입력 형식 안내\n입력은 조항 단위로 "### [조항ID] 조 제목" 머리줄 아래에 원문이 이어진다. '
           'location에는 대괄호 안 조항ID(예: SS-3)를 그대로 쓴다. 출력은 JSON 배열 하나뿐이다.\n\n## 입력 약관\n')


def batches():
    for co in D['companies']:
        cur, ln = [], 0
        for c in [x for x in D['clauses'] if x['company'] == co['id']]:
            blk = f"### [{c['cid']}] {c['article']} ({c['title']})\n{c['text']}\n"
            if ln + len(blk) > 6500 and cur:
                yield '\n'.join(cur); cur, ln = [], 0
            cur.append(blk); ln += len(blk)
        if cur:
            yield '\n'.join(cur)


def parse(t):
    t = t.replace('```json', '').replace('```', '')
    a, b = t.find('['), t.rfind(']')
    return json.loads(t[a:b + 1]) if a >= 0 and b > a else []


if __name__ == '__main__':
    v = sys.argv[1]
    model = os.environ.get('MODEL', 'claude-sonnet-5-5')
    client = anthropic.Anthropic()
    items = []
    for i, text in enumerate(batches()):
        msg = client.messages.create(model=model, max_tokens=16000,
                                     messages=[{'role': 'user', 'content': D['prompts'][v] + HARNESS + text}])
        out = ''.join(b.text for b in msg.content if b.type == 'text')
        items += [{**x, 'batch': i} for x in parse(out)]
    print(json.dumps({'id': f'{v}-api', 'version': v, 'model': model, 'items': items}, ensure_ascii=False))
