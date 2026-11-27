# 내 전적 분석 (LoL)

Riot API 기반 개인용 단판 분석 도구. 지금은 **목업 단계**로, 가짜 경기 데이터로 화면을 확인한다.

## 실행

```bash
pip install -r requirements.txt

# 목업 (API 키 없이 화면 확인)
python build_mock.py                      # → reports/mock/index.html

# 실제 내 경기
echo RIOT_API_KEY=RGAPI-... > .env        # https://developer.riotgames.com 에서 발급
python fetch.py "닉네임#KR1"               # 최근 20판 → reports/index.html
python fetch.py "닉네임#KR1" -n 50 -q 420  # 솔랭만 50판
```

- 한 번 받은 경기는 `data/riot/matches/`에 저장되고 다시 받지 않는다 (새 경기만 호출).
- 호출 제한(1초 20회, 2분 100회)을 지키도록 자동으로 기다린다.
- 챔피언/아이템/룬 한글 이름은 Data Dragon(ko_KR)에서 받아오고, 접속이 안 되면 내장 표를 쓴다.

## 구조

```
lolstat/
  mock.py         가짜 경기 생성 (Riot match-v5 / timeline과 같은 형태)
  analyze.py      단판 분석: 경기+타임라인 → 분석 결과 dict
  charts.py       골드 흐름 SVG 차트
  llm_text.py     LLM 복붙용 텍스트 (짧게/상세)
  render.py       HTML 생성 (jinja2)
  riot.py         Riot API 클라이언트 (호출 제한, 캐시)
  static_data.py  한글 이름표, 부활시간 등 (임시 → 나중에 Data Dragon)
templates/        HTML 템플릿, CSS
build_mock.py     목업 실행 스크립트
fetch.py          실제 경기 받아서 리포트 생성
```

데이터 흐름: `경기 JSON + 타임라인 JSON → analyze() → render_match() → reports/{matchId}.html`

`analyze()`는 실제 Riot API 응답과 같은 형식을 받으므로, 다음 단계에서는 `mock.py` 대신
API에서 받아온 JSON을 넣기만 하면 된다.

## 단판 분석 화면

- 요약 지표 (KDA, 킬관여, CS, 딜/골드 비중과 팀 내 순위, 시야)
- 맞라이너 비교 (5/10/15/20/25분·종료 시점 CS·골드·레벨 차이 + 한 줄 요약)
- 골드 흐름 그래프 (팀/맞라이너 격차, 내 킬·데스, 오브젝트)
- 주목할 장면 자동 감지 (비싼 데스, 골드 급변, 라인 주도권 역전, CS 손실 구간, 킬→오브젝트 연결)
- 데스 분석 (위치, 유형: 솔킬/갱킹/교전, 직후 60초 오브젝트 손실)
- 오브젝트 타임라인, 빌드(구매 기록·스킬 순서·룬·스펠), 10인 기록
- LLM 복붙용 텍스트 (짧게/상세, 질문 프리셋, 복사 버튼)

## 다음 단계

1. 실제 데이터로 검증하며 분석 규칙 다듬기
2. 챔피언 아이콘 표시 (Data Dragon 이미지)
3. 여러 판 경향 분석
