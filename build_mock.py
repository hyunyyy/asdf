"""목업: 가짜 경기 몇 판을 만들어 분석하고 reports/ 에 HTML을 생성한다.

    python build_mock.py
    → reports/index.html 을 브라우저로 열기
"""
import json
import time
from pathlib import Path

from lolstat.analyze import analyze
from lolstat.mock import generate_match
from lolstat.render import render_index, render_match, summary

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "mock"
REPORTS = ROOT / "reports" / "mock"
ME = {"puuid": "mock-puuid-me", "name": "테스트소환사", "tag": "KR1"}


def main(n: int = 6) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    now = int(time.time() * 1000)
    rows = []
    for seed in range(1, n + 1):
        start = now - seed * 9 * 3600 * 1000 - seed * 1234567
        match, timeline = generate_match(seed, ME, start)
        mid = match["metadata"]["matchId"]
        # 실제 버전에서도 이렇게 원본을 그대로 캐시해 둘 예정
        (DATA / f"{mid}.json").write_text(json.dumps(match, ensure_ascii=False), encoding="utf-8")
        (DATA / f"{mid}_timeline.json").write_text(json.dumps(timeline, ensure_ascii=False), encoding="utf-8")

        a = analyze(match, timeline, ME["puuid"])
        render_match(a, REPORTS / f"{mid}.html")
        rows.append(summary(a, f"{mid}.html"))
        print(f"{mid}  {a['meta']['result']}  {a['meta']['champion']}  "
              f"{a['stats']['kills']}/{a['stats']['deaths']}/{a['stats']['assists']}")
    render_index(rows, REPORTS / "index.html", f"{ME['name']}#{ME['tag']}", mock=True)
    print(f"\n→ {REPORTS / 'index.html'}")


if __name__ == "__main__":
    main()
