# 암보험 약관 형광펜

보험 가입자가 읽지 않는 약관에서 **보험금이 줄거나 안 나올 수 있는 문장**을 찾아 원문 그대로 보여주는 프로토타입입니다.
삼성생명·교보생명 암보험 주계약 약관 두 개를 대상으로 했습니다. 직접 만든 Claude SKILL(`insurance-clause-risk`)을 지시문으로 써서 약관을 분석하고, 결과를 검증해 SKILL을 v1에서 v2로 고쳤습니다.

- 과목: ENG3510 인공지능을 위한 데이터분석 (2026-2) 기말 프로젝트 · 김용민 (20200163)
- 라이브 데모: claude.ai 아티팩트 「암보험 약관 형광펜」 (링크는 결과보고서 1쪽)
- 결과보고서: `report/report.pdf`

## 무엇을 하나

| 화면 | 하는 일 |
|---|---|
| 두 회사 비교 | "갑상선암", "1년", "알릴 의무"처럼 궁금한 보장을 입력하면 회사마다 **기대**(지급사유 조항에 적힌 기본 보장)를 먼저 보여주고, 그 아래 **위험**(그 보장을 줄이거나 막는 문장)을 원문 하이라이트로 나란히 보여줍니다. 맨 아래에는 비슷한 쟁점의 실제 분쟁(금감원·분조위·대법원 11건) 결과를 붙입니다. |
| 실시간 분석 | 약관 문장을 붙여넣으면 Claude가 SKILL 지시문으로 위험 조항을 고릅니다. 화면은 Claude의 인용문이 입력 원문에 글자 그대로 있는지 직접 대조해, 원문에 없는 인용을 빨간색으로 표시합니다. |
| 검증 | 두 회사 약관 전체(105개 단위, 21개 묶음)를 실행하고, 보험사 상품요약서에서 뽑은 정답 18개 대비 적중·인용 일치·반복 일관성을 계산합니다. |

## 결과 요약

정답지: 두 보험사 상품요약서의 '보험금 지급 제한' 안내 18개. 두 회사 주계약 약관 전체(105개 단위, 21개 묶음)를 실행해 채점했습니다.

| 지표 | v1 = SKILL 원문 (5회) | v2 = 개선 SKILL (3회) |
|---|---:|---:|
| 정답 적중 | 18/18 (매회) | 18/18 (매회) |
| 인용 원문 일치 | 99.72% | 100% |
| 조항·유형 일치도 (실행 간 Jaccard) | 0.64 | 0.75 |
| 같은 인용의 위험도 일치율 | 87.9% | 96.2% |
| 실행당 표시 문장 | 215.8 | 195.3 |
| '위험 높음' 비율 | 42.6% | 22.2% |
| 정답 위험도가 기대와 일치 | 92.2% | 81.5% (암 정의 제외 항목이 높음→중간으로 내려간 부작용) |
| 같은 인용 중복 (실행당) | 18.6 | 15.7 (개선 안 됨) |

자세한 수치는 `eval/v2_summary.json`, 해석은 결과보고서 4~5장에 있습니다.

## 폴더 구조

```
app/            라이브 데모 (index.html + data.json). claude.ai 아티팩트로 게시해 실행
skill/          SKILL_v1.md (과제로 만든 원본), SKILL_v2.md (검증 후 개선), CHANGELOG.md
prompts/        v1.md, v2.md — 앱이 Claude에 보내는 지시문 (= SKILL 본문)
src/            parse_terms.py (PDF → 조 단위), build_app_data.py, evaluate.py, classify.py (API 재현용)
data/terms/     두 회사 주계약 약관 조 단위 JSONL (교보는 띄어쓰기 복원 전/후 둘 다)
data/gold/      정답 체크리스트 18개 (보험사 상품요약서 기준)
data/cases/     분쟁 사례 11건 (출처 링크 포함)
eval/           v1·v2 실행 요약, 파싱 점검 결과
report/         결과보고서 (report.html 틀 + fill_report.py로 수치 채움 → report.pdf)
```

## 실행해 보기

| 실행 위치 | 두 회사 비교 | 실시간 AI 분석 | 검증(전체 실행) |
|---|---|---|---|
| claude.ai 아티팩트 (발표 데모) | O | O (Claude 호출) | O |
| `app/demo_offline.html` (로그인 없이 더블클릭, 또는 아래 링크) | O | 키워드 규칙으로 대체 | 저장된 결과 보기만 |

로그인 없이 보는 링크: https://raw.githack.com/chatgptadvisor123-maker/insurance-clause-radar/main/app/demo_offline.html
(GitHub Pages를 켜면 https://chatgptadvisor123-maker.github.io/insurance-clause-radar/ 로도 열립니다.)

`app/results.json`은 claude.ai 데모에서 실제로 실행한 v1(5회)·v2(3회) 결과 전체입니다. `demo_offline.html`은 `python src/build_offline.py`로 이 결과와 약관 데이터를 HTML 한 파일에 넣어 만듭니다.
보고서의 수치는 `python src/evaluate.py app/results.json`으로 다시 계산할 수 있습니다.

## 재현 방법

```bash
pip install pymupdf
# 1) 약관 PDF → 조 단위 JSONL (PDF는 각 보험사 공시실에서 받음)
python src/parse_terms.py 삼성생명_암보험_약관.pdf 36 80 SS data/terms/samsung_main.jsonl --bracket
python src/parse_terms.py 교보통합암보험_통합약관.pdf 35 81 KB data/terms/kyobo_main.jsonl --gap
# 2) 앱 데이터 생성
python src/build_app_data.py
# 3) 앱 실행: app/ 폴더를 claude.ai 아티팩트로 게시하면 Claude 호출(sample)과 결과 저장(db)이 동작
#    일반 웹 서버에서 열면 Claude 대신 규칙 기반(키워드) 분석으로 동작
# 4) (선택) API로 같은 실행 재현
ANTHROPIC_API_KEY=... python src/classify.py v2 > data/results/v2-api.json
python src/evaluate.py data/results/v2-api.json
```

## 데이터 출처

- 삼성생명 「삼성 인터넷 비갱신 암보험(2601)(무배당,무해약환급금형)」 약관·상품요약서 (삼성생명 공시실)
- 교보생명 「교보통합암보험(무배당)」 공시용 통합약관(2026.06.29)·상품요약서 (교보생명 공시실)
- 분쟁 사례: `data/cases/cases.json`의 각 항목에 언론·법령정보 출처 URL

약관과 상품요약서 원문 PDF는 저장소에 넣지 않았습니다. 조 단위로 추출한 텍스트만 분석용으로 포함했습니다.

## AI 사용 고지

- 약관 분석: Claude (claude.ai 아티팩트의 `sample` 기능, 기본 모델 등급). 지시문은 직접 만든 SKILL.
- 개발: 파서·앱·평가 코드와 분쟁 사례 조사, 보고서 초안 작성에 Claude를 사용했습니다. 대상 상품과 회사 선택, SKILL을 그대로 쓰기로 한 결정, 실행과 결과 확인은 본인이 했습니다.
