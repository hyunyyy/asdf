"""LLM에 복붙할 텍스트 생성. 원본 JSON 대신 비교값 위주로 압축한다."""

QUESTIONS = [
    "이 경기에서 내가 가장 크게 잘못한 판단 3가지와, 다음 판에 바로 고칠 수 있는 점을 알려줘.",
    "라인전(0~15분) 위주로 봐줘. 어디서 손해를 봤고 어떻게 했어야 했는지 알려줘.",
    "데스 하나하나를 보고 피할 수 있었던 데스와 그 이유를 알려줘.",
    "중후반 운영(오브젝트, 한타 합류) 관점에서 아쉬운 점을 알려줘.",
    "아이템 빌드와 귀환 타이밍이 적절했는지 평가해줘.",
]


def _sign(v):
    return f"{v:+,}"


def build_text(a: dict, detail: bool = False) -> str:
    m, s, b = a["meta"], a["stats"], a["build"]
    L = ["# 리그 오브 레전드 단판 분석 요청", ""]

    L += ["## 기본 정보",
          f"- 패치 {m['patch']} / {m['queue']} / {m['duration']} / {m['side']} 진영 / **{m['result']}**"]
    if a["opp"]:
        L.append(f"- 나: {m['champion']} ({m['position']}), 상대 {m['position']}: {a['opp']['champion']}")
    L.append("- 아군: " + " / ".join(f"{r['champ']}({r['pos']})" for r in a["allies"]))
    L.append("- 적군: " + " / ".join(f"{r['champ']}({r['pos']})" for r in a["enemies"]))
    L.append("")

    L += ["## 내 지표 (괄호 = 팀 내 순위)",
          f"- KDA {s['kills']}/{s['deaths']}/{s['assists']} ({s['kda']:.2f}), 킬관여율 {s['kp']:.0%}",
          f"- CS {s['cs']} (분당 {s['cspm']:.1f}), 골드 비중 {s['gold_share']:.0%} ({s['gold_rank']}위), "
          f"딜 비중 {s['dmg_share']:.0%} ({s['dmg_rank']}위), 받은 피해 비중 {s['taken_share']:.0%}",
          f"- 시야점수 {s['vision']} (분당 {s['vspm']:.2f}, {s['vision_rank']}위), 제어와드 {s['control_wards']}개", ""]

    if a["lane"]:
        L += [f"## {m['opp_label']} 비교 (나 − {a['opp']['champion']})", "| 시점 | CS | 골드 | 레벨 |", "|---|---|---|---|"]
        for r in a["lane"]:
            L.append(f"| {r['label']} | {_sign(r['cs'])} | {_sign(r['gold'])} | {_sign(r['level'])} |")
        if a["lane_verdict"]:
            L.append(f"- 요약: {a['lane_verdict']['text']}")
        L.append("")

    j = a.get("jungle")
    if j:
        L.append("## 정글 지표 (초반 = 14분 전)")
        if j["early_kp"] is not None:
            L.append(f"- 초반 킬관여 {j['early_kp']:.0%} ({j['early_kills']}/{j['early_team_kills']})"
                     + (f", 첫 관여 {j['first_kill_t']}" if j["first_kill_t"] else ""))
        L.append("- 초반 관여 위치: " + ", ".join(f"{k} {v}" for k, v in j["by_lane"].items()))
        L.append("- 상대 정글 갱 성공(아군 사망): " + ", ".join(f"{k} {v}" for k, v in j["enemy_ganks"].items()))
        L.append(f"- 아군 오브젝트 참여 {j['obj_involved']}/{j['obj_ours']}, 적 오브젝트 {j['obj_theirs']}개 (내가 죽어 있을 때 {j['obj_lost_dead']}개)")
        if j["at4"]:
            c = j["at4"]
            L.append(f"- 4분 시점: Lv{c['level']} 정글CS {c['camps']}"
                     + (f" vs 상대 Lv{c['opp_level']} 정글CS {c['opp_camps']}" if "opp_level" in c else ""))
        L.append("")

    o = a["obj_summary"]
    fmt_obj = lambda d: f"드래곤 {d['dragon']} / 유충 {d['grub']} / 전령 {d['herald']} / 바론 {d['baron']} / 포탑 {d['tower']}"
    L += ["## 오브젝트", f"- 아군: {fmt_obj(o['ally'])}", f"- 적군: {fmt_obj(o['enemy'])}", ""]

    L.append(f"## 내 데스 ({len(a['deaths'])}회)")
    for i, d in enumerate(a["deaths"], 1):
        who = d["killer"] + (f"+{'+'.join(d['helpers'])}" if d["helpers"] else "")
        line = f"{i}. {d['t']} {d['where']} — {d['kind']}, 처치: {who}"
        line += f" / 주변 아군: {', '.join(d['allies']) if d['allies'] else '기록 없음'}, 관여한 적 {d['enemies_n']}명"
        if d["prior"]:
            line += " / 직전 아군 사망: " + ", ".join(f"{p['champ']}({p['sec']}초 전 {p['where']})" for p in d["prior"])
        if d["losses"]:
            line += f" → 60초 안에 {', '.join(d['losses'])}"
        if d["shutdown"]:
            line += f" (현상금 {d['shutdown']}골드 헌납)"
        L.append(line)
    if not a["deaths"]:
        L.append("- 없음")
    L.append("")

    if a["highlights"]:
        L.append("## 주목할 장면 (자동 감지)")
        for h in a["highlights"]:
            L.append(f"- {h['t']} {h['title']}: {h['detail']}")
        L.append("")

    L.append("## 빌드")
    if b["core"]:
        L.append("- 핵심템: " + " → ".join(f"{c['name']}({c['t']})" for c in b["core"]))
    L.append("- 귀환/구매 시점: " + ", ".join(v["t"] + ("(사망 중)" if v["while_dead"] else "") for v in b["visits"][1:]))
    L.append(f"- 스킬 선마: {' → '.join(b['max_order'])} / 룬: {b['keystone']} ({b['primary']}+{b['secondary']}) / 스펠: {' · '.join(b['spells'])}")
    L.append("")

    if detail:
        L.append(f"## 분당 골드 격차 (팀 / {m['opp_label']})")
        L.append(", ".join(f"{x['t']:.0f}분 {_sign(x['team'])}/{_sign(x.get('lane', 0))}"
                           for x in a["series"] if x["t"] > 0 and round(x["t"]) % 2 == 0))
        L.append("")
        L.append("## 전체 사건 흐름")
        L += [f"- {f['t']} {f['text']}" for f in a["flow"]]
        L.append("")
        L += ["## 10인 기록", "| 팀 | 챔피언 | 포지션 | KDA | CS | 골드 | 딜량 | 시야 |", "|---|---|---|---|---|---|---|---|"]
        for team, rows in (("아군", a["allies"]), ("적", a["enemies"])):
            for r in rows:
                name = r["champ"] + (" (나)" if r["is_me"] else f" ({m['opp_label']})" if r["is_opp"] else "")
                L.append(f"| {team} | {name} | {r['pos']} | {r['k']}/{r['d']}/{r['a']} | {r['cs']} | {r['gold']:,} | {r['dmg']:,} | {r['vision']} |")
        L.append("")

    L += ["## 데이터 한계",
          "- Riot API 기록 기반이라 스킬 적중, 시야 상황, 정확한 동선은 알 수 없음",
          "- 위치는 사건 발생 지점과 1분 단위 스냅샷뿐이라 대략적임. 부활 시간은 추정값",
          "- '주변 아군'은 같은 싸움(10초·근거리)에서 킬/도움/사망 기록이 있는 아군만 셈. 기록 없이 근처에 있던 아군은 안 잡힘"]
    return "\n".join(L)
