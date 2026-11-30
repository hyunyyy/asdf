"""단판 분석: match-v5 경기 상세 + 타임라인 → 화면/LLM 텍스트용 dict."""
from datetime import datetime, timedelta, timezone
from statistics import median

from . import static_data as sd

KST = timezone(timedelta(hours=9))


def fmt_t(ms: float) -> str:
    s = int(ms // 1000)
    return f"{s // 60}:{s % 60:02d}"


def fmt_k(v: float) -> str:
    return f"{v / 1000:.1f}k"


def region(pos: dict, my_team: int) -> str:
    """맵 좌표 → 구역 이름 (내 팀 기준으로 아군/적 표시)."""
    if not pos:
        return "위치 불명"
    x, y = pos["x"], pos["y"]
    if (x - 9850) ** 2 + (y - 4400) ** 2 < 1300 ** 2:
        return "드래곤 둥지"
    if (x - 5000) ** 2 + (y - 10400) ** 2 < 1300 ** 2:
        return "바론 둥지"
    blue = x + y < 14800
    mine = blue == (my_team == 100)
    if x + y < 5200 or x + y > 24400:
        return "아군 본진" if mine else "적 본진"
    if x < 2800 or y > 12000:
        return "탑 라인"
    if y < 2800 or x > 12000:
        return "봇 라인"
    if abs(x - y) < 1500:
        return "미드 라인"
    if abs(x + y - 14800) < 1600:
        return "탑 쪽 강" if y > x else "봇 쪽 강"
    return "아군 정글" if mine else "적 정글"


def analyze(match: dict, timeline: dict, puuid: str) -> dict:
    info = match["info"]
    parts = info["participants"]
    by_pid = {p["participantId"]: p for p in parts}
    me = next(p for p in parts if p["puuid"] == puuid)
    me_id = me["participantId"]
    my_team = me["teamId"]
    en_team = 300 - my_team
    opp = next((p for p in parts if p["teamId"] == en_team and p["teamPosition"] == me["teamPosition"]), None)
    opp_id = opp["participantId"] if opp else None
    allies = [p for p in parts if p["teamId"] == my_team]
    enemies = [p for p in parts if p["teamId"] == en_team]

    dur = info["gameDuration"]
    if dur > 100000:  # 아주 오래된 경기는 ms 단위
        dur //= 1000
    dur_min = dur / 60

    def champ(pid):
        if not pid:
            return "포탑/미니언"
        return sd.champ_name(by_pid[pid]["championName"])

    def name(p):
        return f"{p.get('riotIdGameName') or p.get('summonerName') or '?'}#{p.get('riotIdTagline', '')}"

    def cs(p):
        return p["totalMinionsKilled"] + p["neutralMinionsKilled"]

    def rank(key):
        order = sorted(allies, key=key, reverse=True)
        return order.index(me) + 1

    # ---------- 기본 지표 ----------
    team_kills = sum(p["kills"] for p in allies)
    team_gold = sum(p["goldEarned"] for p in allies)
    team_dmg = sum(p["totalDamageDealtToChampions"] for p in allies)
    team_taken = sum(p["totalDamageTaken"] for p in allies)
    stats = {
        "kills": me["kills"], "deaths": me["deaths"], "assists": me["assists"],
        "kda": (me["kills"] + me["assists"]) / max(1, me["deaths"]),
        "kp": (me["kills"] + me["assists"]) / max(1, team_kills),
        "cs": cs(me), "cspm": cs(me) / dur_min,
        "gold": me["goldEarned"], "gold_share": me["goldEarned"] / team_gold, "gold_rank": rank(lambda p: p["goldEarned"]),
        "dmg": me["totalDamageDealtToChampions"], "dmg_share": me["totalDamageDealtToChampions"] / max(1, team_dmg),
        "dmg_rank": rank(lambda p: p["totalDamageDealtToChampions"]),
        "taken": me["totalDamageTaken"], "taken_share": me["totalDamageTaken"] / max(1, team_taken),
        "vision": me["visionScore"], "vspm": me["visionScore"] / dur_min, "vision_rank": rank(lambda p: p["visionScore"]),
        "control_wards": me.get("detectorWardsPlaced", 0), "level": me["champLevel"],
        "dmg_per_gold": me["totalDamageDealtToChampions"] / max(1, me["goldEarned"]),
    }

    # ---------- 타임라인 ----------
    frames = timeline["info"]["frames"]
    events = sorted((e for f in frames for e in f["events"]), key=lambda e: e["timestamp"])
    kills = [e for e in events if e["type"] == "CHAMPION_KILL"]

    def pf(frame, pid):
        return frame["participantFrames"][str(pid)]

    def frame_near(ms):
        f = min(frames, key=lambda fr: abs(fr["timestamp"] - ms))
        return f if abs(f["timestamp"] - ms) <= 30000 else None

    def level_at(pid, ms):
        idx = max(0, min(len(frames) - 1, int(ms // 60000)))
        return pf(frames[idx], pid)["level"]

    def team_gold_at(frame, team):
        return sum(pf(frame, p["participantId"])["totalGold"] for p in parts if p["teamId"] == team)

    series = []
    for f in frames:
        row = {"t": f["timestamp"] / 60000, "team": team_gold_at(f, my_team) - team_gold_at(f, en_team),
               "me_gold": pf(f, me_id)["totalGold"],
               "me_cs": pf(f, me_id)["minionsKilled"] + pf(f, me_id)["jungleMinionsKilled"]}
        if opp_id:
            row["lane"] = pf(f, me_id)["totalGold"] - pf(f, opp_id)["totalGold"]
        series.append(row)

    # 맞라이너 비교
    lane_rows = []
    if opp_id:
        checkpoints = [(m * 60000, f"{m}분") for m in (5, 10, 15, 20, 25) if m * 60 <= dur - 45]
        checkpoints.append((frames[-1]["timestamp"], "종료"))
        for ms, label in checkpoints:
            f = frame_near(ms)
            if not f:
                continue
            a, b = pf(f, me_id), pf(f, opp_id)
            lane_rows.append({
                "label": label,
                "cs_me": a["minionsKilled"] + a["jungleMinionsKilled"], "cs_opp": b["minionsKilled"] + b["jungleMinionsKilled"],
                "gold_me": a["totalGold"], "gold_opp": b["totalGold"],
                "cs": (a["minionsKilled"] + a["jungleMinionsKilled"]) - (b["minionsKilled"] + b["jungleMinionsKilled"]),
                "gold": a["totalGold"] - b["totalGold"], "level": a["level"] - b["level"], "xp": a["xp"] - b["xp"],
            })
    lane_verdict = _lane_verdict(lane_rows, series)

    # 내 사망 구간 (부활 시간은 추정)
    dead_spans = []
    for e in kills:
        if e["victimId"] == me_id:
            t = e["timestamp"]
            dead_spans.append((t, t + sd.respawn_seconds(level_at(me_id, t), t / 60000) * 1000))

    def me_dead(ms):
        return any(a <= ms <= b for a, b in dead_spans)

    # ---------- 오브젝트 ----------
    objectives = []
    for e in events:
        if e["type"] == "ELITE_MONSTER_KILL":
            taker = "ally" if e["killerTeamId"] == my_team else "enemy"
            mtype = e["monsterType"]
            if mtype == "DRAGON":
                label, code = f"{sd.DRAGONS.get(e.get('monsterSubType'), '')} 드래곤".strip(), "D"
            else:
                label, code = sd.MONSTERS.get(mtype, mtype), {"HORDE": "G", "RIFTHERALD": "H", "BARON_NASHOR": "B", "ATAKHAN": "A"}.get(mtype, "?")
            prev = objectives[-1] if objectives else None
            if mtype == "HORDE" and prev and prev["code"] == "G" and prev["taker"] == taker and e["timestamp"] - prev["ms"] < 60000:
                prev["count"] += 1
                prev["label"] = f"공허 유충 {prev['count']}마리"
                prev["involved"] = prev["involved"] or me_id in [e["killerId"], *e.get("assistingParticipantIds", [])]
                continue
            objectives.append({"ms": e["timestamp"], "t": fmt_t(e["timestamp"]), "kind": "monster", "code": code,
                               "label": label, "taker": taker, "count": 1,
                               "involved": me_id in [e["killerId"], *e.get("assistingParticipantIds", [])],
                               "me_dead": me_dead(e["timestamp"])})
        elif e["type"] == "BUILDING_KILL":
            taker = "ally" if e["teamId"] == en_team else "enemy"
            lane = sd.LANES.get(e.get("laneType"), "")
            if e["buildingType"] == "INHIBITOR_BUILDING":
                label, code = f"{lane} 억제기", "I"
            elif e.get("towerType") == "NEXUS_TURRET":
                label, code = "쌍둥이 포탑", "T"
            else:
                label, code = f"{lane} {sd.TOWERS.get(e.get('towerType'), '포탑')}", "T"
            objectives.append({"ms": e["timestamp"], "t": fmt_t(e["timestamp"]), "kind": "building", "code": code,
                               "label": label, "taker": taker, "count": 1,
                               "involved": me_id in [e.get("killerId"), *e.get("assistingParticipantIds", [])],
                               "me_dead": me_dead(e["timestamp"])})

    def obj_count(team_key, code):
        return sum(o["count"] for o in objectives if o["taker"] == team_key and o["code"] == code)

    obj_summary = {k: {"dragon": obj_count(k, "D"), "grub": obj_count(k, "G"), "herald": obj_count(k, "H"),
                       "baron": obj_count(k, "B"), "tower": obj_count(k, "T"), "inhib": obj_count(k, "I")}
                   for k in ("ally", "enemy")}

    # ---------- 데스 ----------
    enemy_jg = next((p["participantId"] for p in enemies if p["teamPosition"] == "JUNGLE"), None)
    deaths = []
    for e in kills:
        if e["victimId"] != me_id:
            continue
        t = e["timestamp"]
        killer = e["killerId"]
        involved = [x for x in [killer, *e.get("assistingParticipantIds", [])] if x]
        where = region(e.get("position"), my_team)
        fight = _same_fight(e, kills)
        # 같은 싸움에 기록이 남은 아군/적 (킬·도움·사망). 기록이 없으면 근처에 있었어도 안 보인다.
        near_allies, near_enemies = [], set()
        for k in fight:
            for pid in [k["killerId"], *k.get("assistingParticipantIds", []), k["victimId"]]:
                if not pid or pid == me_id:
                    continue
                if by_pid[pid]["teamId"] == my_team:
                    if pid not in near_allies:
                        near_allies.append(pid)
                else:
                    near_enemies.add(pid)
        prior = [k for k in kills if t - 20000 <= k["timestamp"] < t
                 and by_pid[k["victimId"]]["teamId"] == my_team and k["victimId"] != me_id]
        ally_dead = sum(1 for k in fight if by_pid[k["victimId"]]["teamId"] == my_team)
        enemy_dead = sum(1 for k in fight if by_pid[k["victimId"]]["teamId"] == en_team)
        if not killer:
            kind = "처형 (포탑/미니언)"
        elif len(fight) >= 3:
            kind = f"교전 (아군 {ally_dead} : 적 {enemy_dead})"
        elif enemy_dead >= 1:
            kind = "맞교환 (1 : 1)"
        elif len(involved) == 1:
            kind = "솔킬"
        elif enemy_jg in involved and t < 15 * 60000 and ("라인" in where or "강" in where):
            kind = "갱킹"
        else:
            kind = f"{len(involved)}명에게 끊김"
        losses = []
        for o in objectives:
            if o["taker"] == "enemy" and t < o["ms"] <= t + 60000:
                losses.append(f"적 {o['label']}")
        respawn = next(b for a, b in dead_spans if a == t)
        deaths.append({
            "ms": t, "t": fmt_t(t), "where": where, "kind": kind,
            "killer": champ(killer), "helpers": [champ(x) for x in involved if x != killer],
            "by_opp": opp_id in involved, "shutdown": e.get("shutdownBounty", 0),
            "allies": [champ(x) for x in near_allies], "enemies_n": len(near_enemies | set(involved)),
            "prior": [{"champ": champ(k["victimId"]), "sec": round((t - k["timestamp"]) / 1000),
                       "where": region(k.get("position"), my_team)} for k in prior],
            "losses": losses, "expensive": bool(losses), "dead_for": round((respawn - t) / 1000),
        })

    my_kills = []
    for e in kills:
        if e["killerId"] == me_id or me_id in e.get("assistingParticipantIds", []):
            my_kills.append({"ms": e["timestamp"], "t": fmt_t(e["timestamp"]), "victim": champ(e["victimId"]),
                             "solo": e["killerId"] == me_id and not e.get("assistingParticipantIds"),
                             "assist": e["killerId"] != me_id, "where": region(e.get("position"), my_team)})

    # ---------- 빌드 ----------
    build = _build(events, me, me_id, dead_spans)

    position = me["teamPosition"]
    opp_label = "상대 정글" if position == "JUNGLE" else "맞라이너"
    jungle = None
    if position == "JUNGLE":
        jungle = _jungle(kills, objectives, frames, by_pid, me, opp, my_team, enemy_jg, region, frame_near, pf)

    # ---------- 주목할 장면 ----------
    highlights = _highlights(series, deaths, my_kills, objectives, build, dead_spans, dur, position, opp_label)

    # ---------- 전체 사건 흐름 (상세 텍스트용) ----------
    flow = []
    for e in events:
        if e["type"] == "CHAMPION_KILL":
            victim_team = by_pid[e["victimId"]]["teamId"]
            side = "적" if victim_team == my_team else "아군"
            mark = lambda pid: champ(pid) + ("(나)" if pid == me_id else f"({opp_label})" if pid == opp_id else "")
            helpers = [mark(x) for x in e.get("assistingParticipantIds", [])]
            flow.append({"ms": e["timestamp"], "text": f"[{side}] {mark(e['killerId'])} → {mark(e['victimId'])} 처치"
                         + (f" (도움: {', '.join(helpers)})" if helpers else "")
                         + f" @{region(e.get('position'), my_team)}"})
    for o in objectives:
        who = "아군" if o["taker"] == "ally" else "적"
        flow.append({"ms": o["ms"], "text": f"[{who}] {o['label']} 획득"
                     + (" (나 참여)" if o["involved"] else "") + (" (나 사망 중)" if o["me_dead"] else "")})
    for v in build["visits"]:
        names = ", ".join(i["name"] for i in v["items"])
        flow.append({"ms": v["ms"], "text": f"[나] 상점: {names}" + (" (사망 중 구매)" if v["while_dead"] else "")})
    flow.sort(key=lambda x: x["ms"])
    for x in flow:
        x["t"] = fmt_t(x["ms"])

    # ---------- 스코어보드 ----------
    def row(p):
        return {"champ": sd.champ_name(p["championName"]), "name": name(p),
                "pos": sd.POSITIONS.get(p["teamPosition"], "-"), "k": p["kills"], "d": p["deaths"], "a": p["assists"],
                "cs": cs(p), "gold": p["goldEarned"], "dmg": p["totalDamageDealtToChampions"], "vision": p["visionScore"],
                "level": p["champLevel"], "is_me": p["participantId"] == me_id, "is_opp": p["participantId"] == opp_id}

    pos_key = lambda p: sd.POSITION_ORDER.index(p["teamPosition"]) if p["teamPosition"] in sd.POSITION_ORDER else 9
    start = datetime.fromtimestamp(info["gameStartTimestamp"] / 1000, KST)
    meta = {
        "match_id": match["metadata"]["matchId"], "date": start.strftime("%Y-%m-%d %H:%M"),
        "date_short": start.strftime("%m/%d %H:%M"),
        "duration": fmt_t(dur * 1000), "duration_min": dur_min,
        "patch": ".".join(info.get("gameVersion", "?").split(".")[:2]),
        "queue": sd.QUEUES.get(info.get("queueId"), f"큐 {info.get('queueId')}"),
        "win": me["win"], "result": "승리" if me["win"] else "패배",
        "champion": sd.champ_name(me["championName"]), "position": sd.POSITIONS.get(me["teamPosition"], "-"),
        "side": "블루" if my_team == 100 else "레드",
        "name": name(me), "opp_label": opp_label, "is_jungle": position == "JUNGLE",
    }
    return {
        "meta": meta, "stats": stats,
        "opp": {"champion": champ(opp_id), "name": name(opp)} if opp else None,
        "lane": lane_rows, "lane_verdict": lane_verdict, "series": series,
        "deaths": deaths, "kills": my_kills, "objectives": objectives, "obj_summary": obj_summary,
        "build": build, "highlights": highlights, "flow": flow, "jungle": jungle,
        "allies": [row(p) for p in sorted(allies, key=pos_key)],
        "enemies": [row(p) for p in sorted(enemies, key=pos_key)],
    }


def _lane_verdict(rows, series):
    if not rows:
        return None
    by = {r["label"]: r for r in rows}
    g10 = by.get("10분", rows[0])["gold"]
    g15 = by.get("15분", rows[-1])["gold"]
    lane = [(s["t"], s["lane"]) for s in series if "lane" in s and s["t"] <= 15.5]
    best = max(lane, key=lambda x: x[1]) if lane else (0, 0)
    worst = min(lane, key=lambda x: x[1]) if lane else (0, 0)
    if g10 >= 300 and g15 >= 300:
        text, tone = "라인전 우세를 15분까지 유지", "good"
    elif g10 >= 300 and g15 < 0:
        text, tone = "10분까지 앞섰지만 10~15분 사이 역전당함", "bad"
    elif g10 <= -300 and g15 <= -300:
        text, tone = "라인전 내내 열세", "bad"
    elif g10 <= -300 and g15 > 0:
        text, tone = "초반 열세를 15분 전에 뒤집음", "good"
    elif g15 >= 500:
        text, tone = "비슷하게 가다가 10분 이후 앞서기 시작", "good"
    elif g15 <= -500:
        text, tone = "비슷하게 가다가 10분 이후 밀리기 시작", "bad"
    else:
        text, tone = "라인전은 비슷하게 마무리", "neutral"
    return {"text": text, "tone": tone, "best": {"t": fmt_t(best[0] * 60000), "gold": best[1]},
            "worst": {"t": fmt_t(worst[0] * 60000), "gold": worst[1]}}


def _build(events, me, me_id, dead_spans):
    purchases = []
    for e in events:
        if e.get("participantId") != me_id:
            continue
        if e["type"] == "ITEM_PURCHASED":
            purchases.append({"ms": e["timestamp"], "id": e["itemId"]})
        elif e["type"] == "ITEM_UNDO":
            for i in range(len(purchases) - 1, -1, -1):
                if purchases[i]["id"] == e.get("beforeId"):
                    purchases.pop(i)
                    break
    visits = []
    for p in purchases:
        item = {"id": p["id"], "name": sd.item_name(p["id"]), "completed": p["id"] in sd.COMPLETED_ITEMS,
                "boots": p["id"] in sd.BOOTS}
        if visits and p["ms"] - visits[-1]["last"] <= 30000:
            visits[-1]["items"].append(item)
            visits[-1]["last"] = p["ms"]
        else:
            visits.append({"ms": p["ms"], "last": p["ms"], "items": [item],
                           "while_dead": any(a <= p["ms"] <= b for a, b in dead_spans)})
    for v in visits:
        v["t"] = fmt_t(v["ms"])
    core = [{"name": sd.item_name(p["id"]), "t": fmt_t(p["ms"])} for p in purchases
            if p["id"] in sd.COMPLETED_ITEMS or p["id"] in sd.BOOTS]

    skills = [sd.SKILL_KEYS.get(e["skillSlot"], "?") for e in events
              if e["type"] == "SKILL_LEVEL_UP" and e.get("participantId") == me_id and e.get("levelUpType", "NORMAL") == "NORMAL"]
    counts, max_order = {"Q": 0, "W": 0, "E": 0}, []
    for s in skills:
        if s in counts:
            counts[s] += 1
            if counts[s] == 5:
                max_order.append(s)
    max_order += [s for s in sorted(counts, key=lambda k: -counts[k]) if s not in max_order]

    styles = me.get("perks", {}).get("styles", [])
    keystone = styles[0]["selections"][0]["perk"] if styles and styles[0].get("selections") else None
    return {
        "visits": visits, "core": core, "skills": skills, "max_order": max_order,
        "final": [sd.item_name(me[f"item{i}"]) for i in range(6) if me.get(f"item{i}")],
        "trinket": sd.item_name(me["item6"]) if me.get("item6") else None,
        "spells": [sd.SPELLS.get(me["summoner1Id"], "?"), sd.SPELLS.get(me["summoner2Id"], "?")],
        "keystone": sd.RUNES.get(keystone, str(keystone)),
        "primary": sd.RUNE_STYLES.get(styles[0]["style"]) if styles else None,
        "secondary": sd.RUNE_STYLES.get(styles[1]["style"]) if len(styles) > 1 else None,
    }


def _highlights(series, deaths, my_kills, objectives, build, dead_spans, dur, position, opp_label):
    cands = []

    # 1) 1분 사이 팀 골드 격차가 크게 움직인 구간
    swings = [(series[i]["t"], series[i]["team"] - series[i - 1]["team"]) for i in range(1, len(series))]
    for pick, tone in ((min(swings, key=lambda x: x[1], default=None), "bad"),
                       (max(swings, key=lambda x: x[1], default=None), "good")):
        if pick and abs(pick[1]) >= 1500 and (pick[1] < 0) == (tone == "bad"):
            t_end = pick[0] * 60000
            objs = [o["label"] for o in objectives if t_end - 60000 < o["ms"] <= t_end]
            my_d = [d for d in deaths if t_end - 60000 < d["ms"] <= t_end]
            detail = f"{fmt_t(t_end - 60000)}~{fmt_t(t_end)} 사이 팀 골드 격차 {pick[1]:+,}"
            if objs:
                detail += f" · 같은 시간 오브젝트: {', '.join(objs)}"
            if my_d:
                detail += " · 이 구간에 내 데스 있음"
            cands.append({"ms": t_end - 60000, "tone": tone, "score": abs(pick[1]) / 1000,
                          "title": "골드 격차 급변" + (" (손해)" if tone == "bad" else " (이득)"), "detail": detail})

    # 2) 비싼 데스
    for d in deaths:
        if d["expensive"]:
            cands.append({"ms": d["ms"], "tone": "bad", "score": 2 + len(d["losses"]),
                          "title": "비싼 데스",
                          "detail": f"{d['where']}에서 {d['kind']}"
                                    + (f", 주변 아군 {', '.join(d['allies'])}" if d["allies"] else ", 주변 아군 기록 없음")
                                    + (f", 직전에 {', '.join(p['champ'] for p in d['prior'])} 먼저 사망" if d["prior"] else "")
                                    + f" → 60초 안에 {', '.join(d['losses'])}"})
        elif d["shutdown"] >= 300:
            cands.append({"ms": d["ms"], "tone": "bad", "score": 1.8, "title": "현상금 헌납",
                          "detail": f"{d['where']}에서 사망, 상대가 현상금 {d['shutdown']}골드 획득"})

    # 3) 라인 주도권 변화
    lane = [(s["t"], s["lane"]) for s in series if "lane" in s and s["t"] <= dur / 60]
    early = [x for x in lane if x[0] <= 16]
    if early:
        best = max(early, key=lambda x: x[1])
        worst = min(early, key=lambda x: x[1])
        if best[1] >= 400 and worst[1] <= -400:
            first, second = sorted([best, worst])
            tone = "bad" if first == best else "good"
            cands.append({"ms": second[0] * 60000, "tone": tone, "score": 2.5,
                          "title": "정글 주도권 역전" if position == "JUNGLE" else "라인 주도권 역전",
                          "detail": f"{opp_label} 대비 {fmt_t(first[0] * 60000)} {first[1]:+,} → {fmt_t(second[0] * 60000)} {second[1]:+,}"})

    # 4) CS 손실 구간
    deltas = [(series[i]["t"], series[i]["me_cs"] - series[i - 1]["me_cs"]) for i in range(1, len(series))]
    laning = [d for t, d in deltas if 3 <= t <= 20]
    if len(laning) >= 4 and position not in ("JUNGLE", "UTILITY"):  # 정글/서폿은 CS가 들쭉날쭉해서 제외
        base = median(laning)
        low = [(t, d) for t, d in deltas if 3 <= t <= 20 and d < base * 0.55]
        groups = []
        for t, d in low:
            if groups and t - groups[-1][-1][0] <= 1.01:
                groups[-1].append((t, d))
            else:
                groups.append([(t, d)])
        for g in groups:
            start, end = (g[0][0] - 1) * 60000, g[-1][0] * 60000
            lost = round(sum(base - d for _, d in g))
            if lost < 5:
                continue
            if any(a < end and b > start for a, b in dead_spans):
                reason, score = "사망", 1.0
            elif any(start - 30000 <= v["ms"] <= end for v in build["visits"]):
                reason, score = "귀환", 1.2
            else:
                reason, score = "로밍/라인 이탈 추정", 1.6
            cands.append({"ms": start, "tone": "bad", "score": score + lost / 10,
                          "title": "CS 손실",
                          "detail": f"{fmt_t(start)}~{fmt_t(end)} 동안 평소 분당 {base:.0f}개 대비 약 {lost}개 손실 (원인: {reason})"})

    # 5) 내 킬이 오브젝트로 이어진 장면
    for k in my_kills:
        follow = [o for o in objectives if o["taker"] == "ally" and k["ms"] < o["ms"] <= k["ms"] + 60000]
        if follow:
            cands.append({"ms": k["ms"], "tone": "good", "score": 1.5 + 0.5 * len(follow),
                          "title": "킬 → 오브젝트 연결",
                          "detail": f"{k['victim']} {'처치' if not k['assist'] else '처치 관여'} 후 {', '.join(o['label'] for o in follow)} 획득"})

    picked = sorted(cands, key=lambda c: -c["score"])[:5]
    for c in picked:
        c["t"] = fmt_t(c["ms"])
    return sorted(picked, key=lambda c: c["ms"])


def _same_fight(e, kills, window=10000, radius=2500):
    """같은 싸움으로 볼 킬들: 10초 안 + 2500 거리 안 (자기 자신 포함)."""
    pos = e.get("position")

    def close(k):
        if abs(k["timestamp"] - e["timestamp"]) > window:
            return False
        p2 = k.get("position")
        return not pos or not p2 or (p2["x"] - pos["x"]) ** 2 + (p2["y"] - pos["y"]) ** 2 < radius ** 2

    return [k for k in kills if close(k)]


def _lane_bucket(where: str) -> str:
    for key in ("탑", "미드", "봇"):
        if where.startswith(key + " 라인"):
            return key
    return "정글·강"


def _jungle(kills, objectives, frames, by_pid, me, opp, my_team, enemy_jg, region, frame_near, pf):
    """정글 전용 지표."""
    me_id = me["participantId"]
    EARLY = 14 * 60000
    early_team_kills = [k for k in kills if k["timestamp"] < EARLY and by_pid[k["victimId"]]["teamId"] != my_team]
    my_early = [k for k in early_team_kills if me_id in (k["killerId"], *k.get("assistingParticipantIds", []))]
    by_lane = {"탑": 0, "미드": 0, "봇": 0, "정글·강": 0}
    for k in my_early:
        by_lane[_lane_bucket(region(k.get("position"), my_team))] += 1

    enemy_ganks = {"탑": 0, "미드": 0, "봇": 0}
    for k in kills:
        if (k["timestamp"] < EARLY and by_pid[k["victimId"]]["teamId"] == my_team and k["victimId"] != me_id
                and enemy_jg in (k["killerId"], *k.get("assistingParticipantIds", []))):
            lane = _lane_bucket(region(k.get("position"), my_team))
            if lane in enemy_ganks:
                enemy_ganks[lane] += 1

    monsters = [o for o in objectives if o["kind"] == "monster"]
    ours = [o for o in monsters if o["taker"] == "ally"]
    theirs = [o for o in monsters if o["taker"] == "enemy"]

    clear = None
    f4 = frame_near(4 * 60000)
    if f4:
        a = pf(f4, me_id)
        clear = {"level": a["level"], "camps": a["jungleMinionsKilled"]}
        if opp:
            b = pf(f4, opp["participantId"])
            clear.update(opp_level=b["level"], opp_camps=b["jungleMinionsKilled"])

    first = min((k["timestamp"] for k in my_early), default=None)
    return {
        "early_kp": len(my_early) / len(early_team_kills) if early_team_kills else None,
        "early_kills": len(my_early), "early_team_kills": len(early_team_kills),
        "first_kill_t": fmt_t(first) if first is not None else None,
        "by_lane": by_lane, "enemy_ganks": enemy_ganks,
        "obj_ours": len(ours), "obj_involved": sum(1 for o in ours if o["involved"]),
        "obj_theirs": len(theirs), "obj_lost_dead": sum(1 for o in theirs if o["me_dead"]),
        "camps": me["neutralMinionsKilled"], "opp_camps": opp["neutralMinionsKilled"] if opp else None,
        "at4": clear,
    }
