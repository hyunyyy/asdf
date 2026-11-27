"""내 실제 경기를 받아와서 분석하고 reports/ 에 HTML을 만든다.

    python fetch.py "닉네임#KR1"             # 최근 20판
    python fetch.py "닉네임#KR1" -n 50 -q 420  # 솔랭만 50판

API 키는 환경변수 RIOT_API_KEY 또는 .env 파일(RIOT_API_KEY=...)에서 읽는다.
한 번 받은 경기는 data/riot/matches/ 에 저장해 두고 다시 받지 않는다.
"""
import argparse
import sys
from pathlib import Path

from lolstat import static_data as sd
from lolstat.analyze import analyze
from lolstat.render import render_index, render_match, summary
from lolstat.riot import Riot, RiotError, load_api_key

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "riot"
REPORTS = ROOT / "reports"
TIERS = {"IRON": "아이언", "BRONZE": "브론즈", "SILVER": "실버", "GOLD": "골드", "PLATINUM": "플래티넘",
         "EMERALD": "에메랄드", "DIAMOND": "다이아몬드", "MASTER": "마스터", "GRANDMASTER": "그랜드마스터",
         "CHALLENGER": "챌린저"}


def main() -> None:
    ap = argparse.ArgumentParser(description="내 전적 받아와서 단판 분석 리포트 만들기")
    ap.add_argument("riot_id", help='Riot ID, 예: "닉네임#KR1"')
    ap.add_argument("-n", "--count", type=int, default=20, help="최근 몇 판 (최대 100)")
    ap.add_argument("-q", "--queue", type=int, default=None, help="420=솔랭, 440=자랭 (생략하면 전체)")
    args = ap.parse_args()
    if "#" not in args.riot_id:
        sys.exit('Riot ID는 "닉네임#태그" 형식이어야 해요.')
    game_name, tag = args.riot_id.rsplit("#", 1)

    try:
        riot = Riot(load_api_key(ROOT), DATA)
        puuid = riot.account(game_name, tag)["puuid"]
        print(f"계정 확인: {game_name}#{tag}")
        ids = riot.match_ids(puuid, args.count, args.queue)
        new = [m for m in ids if not riot.is_cached(m)]
        print(f"경기 {len(ids)}판 (새로 받을 경기 {len(new)}판)")
        for i, mid in enumerate(new, 1):
            riot.match(mid)
            riot.timeline(mid)
            print(f"  [{i}/{len(new)}] {mid}")
        rank = ""
        try:
            solo = next((e for e in riot.league(puuid) if e["queueType"] == "RANKED_SOLO_5x5"), None)
            if solo:
                rank = (f" · 솔랭 {TIERS.get(solo['tier'], solo['tier'])} {solo['rank']} {solo['leaguePoints']}LP"
                        f" ({solo['wins']}승 {solo['losses']}패)")
        except RiotError:
            pass
    except RiotError as e:
        sys.exit(f"오류: {e}")

    sd.load_ddragon(DATA / "ddragon")
    REPORTS.mkdir(parents=True, exist_ok=True)
    rows = []
    for mid in ids:
        match, timeline = riot.match(mid), riot.timeline(mid)
        info = match["info"]
        if info.get("mapId") != 11:
            print(f"  {mid} 건너뜀 (소환사의 협곡 아님)")
            continue
        if info.get("gameDuration", 0) < 300:
            print(f"  {mid} 건너뜀 (다시하기)")
            continue
        try:
            a = analyze(match, timeline, puuid)
        except Exception as e:  # 예상 못 한 데이터 형태는 그 판만 건너뛴다
            print(f"  {mid} 분석 실패: {type(e).__name__}: {e}")
            continue
        render_match(a, REPORTS / f"{mid}.html")
        rows.append(summary(a, f"{mid}.html"))
    render_index(rows, REPORTS / "index.html", f"{game_name}#{tag}{rank}")
    print(f"\n리포트 {len(rows)}판 → {REPORTS / 'index.html'}")


if __name__ == "__main__":
    main()
