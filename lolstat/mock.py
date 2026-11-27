"""가짜 경기 데이터 생성기.

Riot match-v5 의 경기 상세(/matches/{id})와 타임라인(/matches/{id}/timeline)과
같은 모양(분석에 쓰는 필드만)으로 만들어서, API 키 없이도 분석·화면을 개발할 수 있게 한다.
숫자는 그럴듯하게만 맞춘 것이고 실제 게임 밸런스와는 무관하다.
"""
import math
import random

from .static_data import level_from_xp, respawn_seconds

ROLES = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]
POOLS = {
    "TOP": ["Renekton", "KSante", "Garen", "Jax", "Aatrox"],
    "JUNGLE": ["LeeSin", "Viego", "Vi", "Graves", "Kindred"],
    "MIDDLE": ["Ahri", "Syndra", "Orianna", "Viktor", "Leblanc"],
    "BOTTOM": ["Jhin", "Kaisa", "Ezreal", "Jinx", "Varus"],
    "UTILITY": ["Nautilus", "Rakan", "Thresh", "Lulu", "Leona"],
}
FAKE_NAMES = [
    "새벽감자", "미드는내꺼", "정글차이", "한타장인", "와드요정", "탑솔러", "칼날바람", "고양이발",
    "포탑지킴이", "라인전신", "무지개떡", "별빛원딜", "느긋한곰", "바론스틸러", "용가리", "콩나물국밥",
]
SPELLS_BY_ROLE = {"TOP": (4, 12), "JUNGLE": (4, 11), "MIDDLE": (4, 14), "BOTTOM": (4, 7), "UTILITY": (4, 14)}
RUNES_BY_ROLE = {  # (주 룬 계열, 핵심 룬, 보조 계열)
    "TOP": (8400, 8437, 8000), "JUNGLE": (8000, 8010, 8100), "MIDDLE": (8100, 8112, 8200),
    "BOTTOM": (8000, 8021, 8300), "UTILITY": (8400, 8439, 8300),
}
FINAL_ITEMS = {  # 다른 9명은 최종 아이템만 대충 채운다
    "TOP": [3047, 6610, 3053, 3071, 3065, 3742],
    "JUNGLE": [3111, 6692, 3071, 3053, 6333, 3026],
    "MIDDLE": [3020, 6655, 4645, 3089, 3157, 3135],
    "BOTTOM": [3006, 6672, 3031, 3094, 3036, 3072],
    "UTILITY": [3047, 3190, 3109, 3050, 2065, 6617],
}

# 나(미드 AP)의 구매 순서: (아이템, 이번에 드는 골드)
ME_START = [(1056, 400), (2003, 50), (2003, 50)]
ME_PATH = [
    (1052, 400), (1001, 300), (3802, 450), (1026, 850), (6655, 1050),   # 루덴
    (3020, 800),                                                       # 마법사의 신발
    (3145, 1100), (4645, 2100),                                        # 그림자불꽃
    (1058, 1200), (1026, 850), (3089, 1450),                           # 라바돈
    (3191, 1600), (3157, 1650),                                        # 존야
    (4630, 1250), (1026, 850), (3135, 900),                            # 공허
]
RECIPES = {3802: [1052], 6655: [3802, 1026], 3020: [1001], 4645: [3145], 3089: [1058, 1026],
           3157: [3191], 3135: [4630, 1026]}
SKILL_ORDER = {"default": "QWEQQRQWQWRWWEEREE", "Viktor": "QEWEEREQEQRQQWWRWW"}

ANCHORS = {
    "top": [(2200, 12300)], "mid": [(7400, 7400)], "bot": [(12400, 2300)],
    "river_top": [(5100, 9600)], "river_bot": [(9800, 5100)],
    "dragon": [(9850, 4400)], "baron": [(5000, 10400)],
    "jg_blue": [(3800, 7000), (7700, 4100)], "jg_red": [(11000, 7800), (7100, 10800)],
    "base_100": [(1800, 1800)], "base_200": [(13000, 13000)],
}
LANE_OF_ROLE = {"TOP": "top", "MIDDLE": "mid", "BOTTOM": "bot", "UTILITY": "bot"}
DRAGON_TYPES = ["FIRE_DRAGON", "WATER_DRAGON", "EARTH_DRAGON", "AIR_DRAGON", "HEXTECH_DRAGON", "CHEMTECH_DRAGON"]


class _Sim:
    def __init__(self, seed, me, start_ts):
        self.rng = random.Random(seed)
        self.seed = seed
        self.me_info = me
        self.start_ts = start_ts
        self.duration = self.rng.randint(23 * 60, 36 * 60)          # 초
        self.strength = self.rng.uniform(-0.08, 0.08)              # 팀 100 쪽 실력 보정
        self.me_team = self.rng.choice([100, 200])
        self.events = []
        self.frames = []
        self.first_blood = None
        self._setup_players()

    # ---------- 준비 ----------
    def _setup_players(self):
        rng = self.rng
        names = rng.sample(FAKE_NAMES, 9)
        self.p = {}
        pid = 1
        for team in (100, 200):
            for role in ROLES:
                self.p[pid] = dict(pid=pid, team=team, role=role, gold=500, spent=0, cs=0, jcs=0, xp=0, level=1,
                                   k=0, d=0, a=0, streak=0, dead_until=0, dead=[], roam=0.0)
                if team == self.me_team and role == "MIDDLE":
                    self.me = pid
                    self.p[pid].update(name=self.me_info["name"], tag=self.me_info["tag"], puuid=self.me_info["puuid"])
                else:
                    self.p[pid].update(name=names.pop(), tag="KR1", puuid=f"mock-puuid-{self.seed}-{pid}")
                pid += 1
        for role in ROLES:
            a, b = rng.sample(POOLS[role], 2)
            self.pid_of(100, role)["champ"] = a
            self.pid_of(200, role)["champ"] = b
        self.me_build = list(ME_PATH)
        self.inventory = []
        self.last_shop = 0
        self.skill_order = SKILL_ORDER.get(self.p[self.me]["champ"], SKILL_ORDER["default"])

    def pid_of(self, team, role):
        return next(p for p in self.p.values() if p["team"] == team and p["role"] == role)

    def team(self, team):
        return [p["pid"] for p in self.p.values() if p["team"] == team]

    def alive(self, pid, t):
        return self.p[pid]["dead_until"] <= t

    def pick_alive(self, pids, t, exclude=()):
        c = [x for x in pids if self.alive(x, t) and x not in exclude]
        return self.rng.choice(c) if c else None

    def pos(self, key):
        x, y = self.rng.choice(ANCHORS[key])
        clamp = lambda v: max(300, min(14500, int(v)))
        return {"x": clamp(x + self.rng.gauss(0, 450)), "y": clamp(y + self.rng.gauss(0, 450))}

    def advantage(self):
        g1 = sum(p["gold"] for p in self.p.values() if p["team"] == 100)
        g2 = sum(p["gold"] for p in self.p.values() if p["team"] == 200)
        return (g1 - g2) / max(1, g1 + g2)

    def p100(self, t=None, bonus=0.0):
        """팀 100이 교전에서 이길 확률."""
        val = 0.5 + self.strength + self.advantage() * 1.6 + bonus
        if t is not None:  # 상대 쪽에 죽은 사람이 많을수록 유리
            dead100 = sum(1 for x in self.team(100) if not self.alive(x, t))
            dead200 = sum(1 for x in self.team(200) if not self.alive(x, t))
            val += (dead200 - dead100) * 0.12
        return max(0.12, min(0.88, val))

    # ---------- 사건 ----------
    def kill(self, t, killer, victim, assisters, pos):
        v = self.p[victim]
        shutdown = 0 if v["streak"] < 3 else min(1000, 150 + 100 * (v["streak"] - 3))
        assisters = [a for a in dict.fromkeys(assisters) if a and a not in (killer, victim)]
        self.events.append({
            "type": "CHAMPION_KILL", "timestamp": t, "killerId": killer, "victimId": victim,
            "assistingParticipantIds": assisters, "position": pos, "bounty": 300, "shutdownBounty": shutdown,
        })
        k = self.p[killer]
        k["gold"] += 300 + shutdown
        k["xp"] += 150 + 20 * v["level"]
        k["k"] += 1
        k["streak"] += 1
        for a in assisters:
            self.p[a]["gold"] += int(150 / len(assisters)) + 30
            self.p[a]["xp"] += 80
            self.p[a]["a"] += 1
        v["d"] += 1
        v["streak"] = 0
        wait = respawn_seconds(v["level"], t / 60000) * 1000
        v["dead_until"] = t + wait
        v["dead"].append((t, t + wait))
        if self.first_blood is None:
            self.first_blood = killer
        if victim == self.me:
            self.shop(t + self.rng.randint(3000, 9000), force=True)

    def skirmish(self, t):
        rng = self.rng
        early = t < 14 * 60000
        win = 100 if rng.random() < self.p100(t) else 200
        lose = 300 - win
        victim = self.pick_alive(self.team(lose), t)
        if victim is None:
            return
        vrole = self.p[victim]["role"]
        if early and vrole != "JUNGLE":
            lane = LANE_OF_ROLE[vrole]
            lane_opps = [self.pid_of(win, r)["pid"] for r in ROLES if LANE_OF_ROLE.get(r) == lane]
            jungler = self.pid_of(win, "JUNGLE")["pid"]
            if rng.random() < 0.55:
                killer = self.pick_alive(lane_opps, t)
                assist = [x for x in lane_opps if x != killer and rng.random() < 0.6]
                if rng.random() < 0.25:
                    assist.append(jungler)
            else:
                killer = jungler if rng.random() < 0.75 else self.pid_of(win, "MIDDLE")["pid"]
                assist = [x for x in lane_opps if rng.random() < 0.8]
            loc = lane
        else:
            if vrole == "JUNGLE" and early:
                loc = rng.choice(["river_top", "river_bot", "jg_blue", "jg_red"])
            else:
                loc = rng.choice(["mid", "river_top", "river_bot", "jg_blue", "jg_red", "top", "bot"])
            killer = self.pick_alive(self.team(win), t)
            assist = rng.sample(self.team(win), rng.randint(0, 3))
        if killer is None or not self.alive(killer, t):
            return
        assist = [a for a in assist if self.alive(a, t)]
        self.kill(t, killer, victim, assist, self.pos(loc))

    def objective_fight(self, t0, monster):
        """오브젝트 앞 교전 후 이긴 팀이 오브젝트를 가져간다."""
        rng = self.rng
        win = 100 if rng.random() < self.p100(t0) else 200
        lose = 300 - win
        pit = "baron" if monster in ("BARON_NASHOR", "RIFTHERALD", "HORDE") else "dragon"
        t = t0
        n_kills = rng.choice([0, 1, 1, 2, 2, 3, 4]) if monster != "HORDE" else rng.choice([0, 0, 1, 1, 2])
        for i in range(n_kills):
            t += rng.randint(1500, 5000)
            side_win, side_lose = (win, lose) if (i == 0 or rng.random() > 0.3) else (lose, win)
            victim = self.pick_alive(self.team(side_lose), t)
            killer = self.pick_alive(self.team(side_win), t)
            if victim is None or killer is None:
                continue
            assist = [a for a in rng.sample(self.team(side_win), rng.randint(1, 4)) if self.alive(a, t)]
            self.kill(t, killer, victim, assist, self.pos(pit))
        t += rng.randint(8000, 25000)
        if t >= self.duration * 1000:
            return None
        jg = self.pid_of(win, "JUNGLE")["pid"]
        killer = jg if self.alive(jg, t) else self.pick_alive(self.team(win), t)
        if killer is None:
            return None
        helpers = [a for a in rng.sample(self.team(win), rng.randint(1, 3)) if self.alive(a, t) and a != killer]
        count = 3 if monster == "HORDE" else 1
        for i in range(count):
            ev = {"type": "ELITE_MONSTER_KILL", "timestamp": t + i * 6000, "killerId": killer, "killerTeamId": win,
                  "monsterType": monster, "assistingParticipantIds": helpers, "position": self.pos(pit)}
            if monster == "DRAGON":
                taken = sum(1 for e in self.events if e.get("monsterType") == "DRAGON" and e["killerTeamId"] == win)
                ev["monsterSubType"] = "ELDER_DRAGON" if taken >= 4 else rng.choice(DRAGON_TYPES)
            self.events.append(ev)
        bonus = {"DRAGON": 60, "HORDE": 40, "RIFTHERALD": 120, "BARON_NASHOR": 300}[monster]
        for x in self.team(win):
            if self.alive(x, t):
                self.p[x]["gold"] += bonus
        return t

    def tower(self, t, attack, lane=None):
        defend = 300 - attack
        lanes = [ln for ln in self.structures[defend] if self.structures[defend][ln]]
        if not lanes:
            return False
        if lane not in lanes:
            lane = min(lanes, key=lambda ln: len(self.structures[defend][ln]) + self.rng.random() * 2)
        kind = self.structures[defend][lane].pop(0)
        killer = self.pick_alive(self.team(attack), t) or 0
        helpers = [a for a in self.rng.sample(self.team(attack), self.rng.randint(0, 2)) if self.alive(a, t) and a != killer]
        self.events.append({
            "type": "BUILDING_KILL", "timestamp": t, "teamId": defend, "killerId": killer,
            "assistingParticipantIds": helpers, "laneType": lane,
            "buildingType": "INHIBITOR_BUILDING" if kind == "INHIBITOR" else "TOWER_BUILDING",
            "towerType": None if kind == "INHIBITOR" else kind,
        })
        for x in self.team(attack):
            self.p[x]["gold"] += 60
        if killer:
            self.p[killer]["gold"] += 200
        return True

    def shop(self, t, force=False):
        me = self.p[self.me]
        bought = []
        while self.me_build and me["gold"] - me["spent"] >= self.me_build[0][1]:
            item, cost = self.me_build.pop(0)
            me["spent"] += cost
            bought.append(item)
        if bought and self.rng.random() < 0.45 and me["gold"] - me["spent"] >= 75:
            me["spent"] += 75
            bought.append(2055)
        if not bought and not force:
            return
        for i, item in enumerate(bought):
            self.events.append({"type": "ITEM_PURCHASED", "timestamp": t + i * 600, "participantId": self.me, "itemId": item})
            if item == 2055:
                self.control_wards = getattr(self, "control_wards", 0) + 1
                continue
            for comp in RECIPES.get(item, []):
                if comp in self.inventory:
                    self.inventory.remove(comp)
            self.inventory.append(item)
        self.inventory = [x for x in self.inventory if x != 2003] if t > 60000 else self.inventory
        self.last_shop = t

    # ---------- 진행 ----------
    def run(self):
        rng = self.rng
        self.structures = {team: {ln: ["OUTER_TURRET", "INNER_TURRET", "BASE_TURRET", "INHIBITOR"]
                                  for ln in ("TOP_LANE", "MID_LANE", "BOT_LANE")} for team in (100, 200)}
        objectives = {"DRAGON": 300, "HORDE": 360, "RIFTHERALD": 900, "BARON_NASHOR": 1500}
        herald_team, herald_until = None, 0

        # 시작 아이템
        for i, (item, cost) in enumerate(ME_START):
            self.p[self.me]["spent"] += cost
            self.inventory.append(item)
            self.events.append({"type": "ITEM_PURCHASED", "timestamp": 8000 + i * 700, "participantId": self.me, "itemId": item})
        self.events.append({"type": "SKILL_LEVEL_UP", "timestamp": 70000, "participantId": self.me,
                            "skillSlot": "QWER".index(self.skill_order[0]) + 1, "levelUpType": "NORMAL"})
        self.frames.append(self.snapshot(0))

        n_min = math.ceil(self.duration / 60)
        for m in range(1, n_min + 1):
            ws, we = (m - 1) * 60000, min(m * 60000, self.duration * 1000)
            moments = []
            lam = 0.2 if m < 4 else 0.55 if m < 14 else 0.8
            for _ in range(_poisson(rng, lam)):
                moments.append((rng.randint(ws, we - 1), "skirmish", None))
            for name, spawn in list(objectives.items()):
                if spawn is None or spawn * 1000 > we - 5000:
                    continue
                if name == "HORDE" and m > 14:
                    objectives[name] = None
                    continue
                waited = ws - spawn * 1000
                if rng.random() < (0.9 if waited > 90000 else 0.45):
                    moments.append((max(ws, spawn * 1000) + rng.randint(2000, 25000), "objective", name))
            if m >= 10 and rng.random() < 0.22 + min(0.4, abs(self.advantage()) * 4) + (0.35 if herald_until > ws else 0):
                moments.append((rng.randint(ws, we - 1), "tower", None))
            for t, kind, arg in sorted(moments, key=lambda x: x[0]):
                if t > self.duration * 1000 - 90000:  # 마지막 90초는 finish()의 마무리 한타/철거로 처리
                    continue
                if kind == "skirmish":
                    self.skirmish(t)
                elif kind == "objective" and objectives.get(arg) is not None:
                    taken = self.objective_fight(t, arg)
                    if taken is None:
                        continue
                    if arg == "DRAGON":
                        objectives[arg] = taken // 1000 + 300
                    elif arg == "BARON_NASHOR":
                        objectives[arg] = taken // 1000 + 360
                    else:
                        objectives[arg] = None
                    if arg == "RIFTHERALD":
                        herald_team = next(e for e in reversed(self.events) if e.get("monsterType") == "RIFTHERALD")["killerTeamId"]
                        herald_until = taken + 120000
                elif kind == "tower":
                    if herald_until > t and herald_team:
                        attack = herald_team
                    else:
                        attack = 100 if rng.random() < self.p100(t, 0.1 * math.copysign(1, self.advantage())) else 200
                    self.tower(t, attack)
            self.end_of_minute(m, ws, we)
            self.frames.append(self.snapshot(we))
        self.finish()

    def end_of_minute(self, m, ws, we):
        rng = self.rng
        span = (we - ws) / 60000
        for p in self.p.values():
            dead = sum(max(0, min(we, b) - max(ws, a)) for a, b in p["dead"]) / 60000
            alive = max(0.0, span - dead)
            before = p["level"]
            if m >= 2:
                p["gold"] += int(122 * span)
            if p["role"] in ("TOP", "MIDDLE", "BOTTOM") and m >= 2:
                rate = max(0.0, rng.gauss(7.4, 1.0))
                if p["pid"] == self.me:
                    if p["roam"] > 0:
                        rate *= 0.35
                        p["roam"] = 0
                    elif 4 <= m <= 16 and rng.random() < 0.12:
                        rate *= 0.4  # 로밍/라인 이탈
                cs = int(round(rate * alive))
                p["cs"] += cs
                p["gold"] += cs * (21 if m < 15 else 26)
                p["jcs"] += 1 if rng.random() < 0.3 and m > 12 else 0
            elif p["role"] == "JUNGLE" and m >= 2:
                j = int(round(max(0.0, rng.gauss(5.8, 1.0)) * alive))
                p["jcs"] += j
                p["cs"] += 1 if rng.random() < 0.4 else 0
                p["gold"] += j * 22
            elif p["role"] == "UTILITY" and m >= 2:
                p["cs"] += 1 if rng.random() < 0.6 else 0
                p["gold"] += int(55 * alive)
            xp_rate = {"TOP": 470, "JUNGLE": 420, "MIDDLE": 500, "BOTTOM": 450, "UTILITY": 340}[p["role"]]
            p["xp"] += xp_rate * alive * (0.35 if m == 1 else 1.0)
            p["level"] = level_from_xp(p["xp"])
            if p["pid"] == self.me:
                for lvl in range(before + 1, p["level"] + 1):
                    self.events.append({"type": "SKILL_LEVEL_UP", "timestamp": ws + rng.randint(5000, 55000),
                                        "participantId": self.me, "skillSlot": "QWER".index(self.skill_order[lvl - 1]) + 1,
                                        "levelUpType": "NORMAL"})
        # 귀환
        me = self.p[self.me]
        if m >= 3 and self.alive(self.me, we) and self.me_build and we - self.last_shop > 150000:
            unspent = me["gold"] - me["spent"]
            need = self.me_build[0][1]
            if unspent >= need and rng.random() < (0.65 if unspent >= need + 500 else 0.3):
                self.shop(we - rng.randint(0, 15000))
                me["roam"] = 1

    def snapshot(self, ts):
        pf = {}
        for p in self.p.values():
            key = LANE_OF_ROLE.get(p["role"]) or self.rng.choice(["jg_blue", "jg_red"])
            pf[str(p["pid"])] = {
                "participantId": p["pid"], "totalGold": p["gold"], "currentGold": max(0, p["gold"] - p["spent"]),
                "xp": int(p["xp"]), "level": p["level"], "minionsKilled": p["cs"], "jungleMinionsKilled": p["jcs"],
                "position": self.pos(key),
            }
        return {"timestamp": ts, "participantFrames": pf, "events": []}

    def finish(self):
        rng = self.rng
        end = self.duration * 1000
        g = {t: sum(p["gold"] for p in self.p.values() if p["team"] == t) for t in (100, 200)}
        towers = {t: sum(1 for e in self.events if e["type"] == "BUILDING_KILL" and e["teamId"] == 300 - t) for t in (100, 200)}
        score = (g[100] - g[200]) + 700 * (towers[100] - towers[200]) + rng.gauss(0, 1500)
        self.winner = 100 if score > 0 else 200
        lose = 300 - self.winner
        t = end - 75000
        for _ in range(rng.randint(2, 4)):  # 마지막 한타
            t += rng.randint(2000, 6000)
            victim = self.pick_alive(self.team(lose), t)
            killer = self.pick_alive(self.team(self.winner), t)
            if victim and killer:
                assist = [a for a in rng.sample(self.team(self.winner), rng.randint(1, 4)) if self.alive(a, t)]
                self.kill(t, killer, victim, assist, self.pos(f"base_{lose}"))
        lane = min(self.structures[lose], key=lambda ln: len(self.structures[lose][ln]))
        while self.structures[lose][lane]:
            t += rng.randint(4000, 9000)
            self.tower(min(t, end - 8000), self.winner, lane)
        for _ in range(2):
            t += rng.randint(3000, 6000)
            killer = self.pick_alive(self.team(self.winner), t) or 0
            self.events.append({"type": "BUILDING_KILL", "timestamp": min(t, end - 3000), "teamId": lose, "killerId": killer,
                                "assistingParticipantIds": [], "laneType": "MID_LANE", "buildingType": "TOWER_BUILDING",
                                "towerType": "NEXUS_TURRET"})
        self.events.append({"type": "GAME_END", "timestamp": end, "winningTeam": self.winner})
        # 마지막 프레임 갱신
        self.frames[-1] = self.snapshot(end)

    # ---------- 출력 ----------
    def to_riot(self):
        rng = self.rng
        self.events.sort(key=lambda e: e["timestamp"])
        for e in self.events:
            idx = min(len(self.frames) - 1, e["timestamp"] // 60000)
            self.frames[idx]["events"].append(e)
        minutes = self.duration / 60
        avg_gold = sum(p["gold"] for p in self.p.values()) / 10
        parts = []
        for p in self.p.values():
            role = p["role"]
            gold_ratio = (p["gold"] / avg_gold) ** 0.9
            dmg = {"TOP": 640, "JUNGLE": 520, "MIDDLE": 820, "BOTTOM": 860, "UTILITY": 330}[role] * minutes
            dmg = int(dmg * gold_ratio * rng.uniform(0.85, 1.15) + (p["k"] + p["a"]) * 350)
            taken = {"TOP": 1050, "JUNGLE": 980, "MIDDLE": 640, "BOTTOM": 600, "UTILITY": 780}[role] * minutes
            taken = int(taken * rng.uniform(0.85, 1.15) + p["d"] * 900)
            vision = {"TOP": 0.65, "JUNGLE": 1.1, "MIDDLE": 0.75, "BOTTOM": 0.7, "UTILITY": 2.3}[role] * minutes
            vision = int(vision * rng.uniform(0.75, 1.25))
            if p["pid"] == self.me:
                items = [x for x in self.inventory if x not in (2003,)][:6]
            else:
                n = max(1, min(6, 1 + p["gold"] // 2700))
                items = FINAL_ITEMS[role][:n]
            items = items + [0] * (6 - len(items))
            trinket = 3364 if role in ("JUNGLE", "UTILITY") else 3363 if minutes > 20 and rng.random() < 0.5 else 3340
            prim, key, sub = RUNES_BY_ROLE[role]
            s1, s2 = SPELLS_BY_ROLE[role]
            part = {
                "participantId": p["pid"], "puuid": p["puuid"], "riotIdGameName": p["name"], "riotIdTagline": p["tag"],
                "teamId": p["team"], "teamPosition": role, "individualPosition": role, "championName": p["champ"],
                "champLevel": p["level"], "win": p["team"] == self.winner,
                "kills": p["k"], "deaths": p["d"], "assists": p["a"],
                "totalMinionsKilled": p["cs"], "neutralMinionsKilled": p["jcs"], "goldEarned": p["gold"],
                "totalDamageDealtToChampions": dmg, "totalDamageTaken": taken,
                "visionScore": vision, "wardsPlaced": int(vision * 0.45), "wardsKilled": int(vision * 0.15),
                "detectorWardsPlaced": getattr(self, "control_wards", 0) if p["pid"] == self.me else rng.randint(0, 4),
                "firstBloodKill": p["pid"] == self.first_blood, "timePlayed": self.duration,
                "summoner1Id": s1, "summoner2Id": s2,
                "perks": {"styles": [
                    {"description": "primaryStyle", "style": prim, "selections": [{"perk": key}]},
                    {"description": "subStyle", "style": sub, "selections": []},
                ]},
            }
            for i, it in enumerate(items):
                part[f"item{i}"] = it
            part["item6"] = trinket
            parts.append(part)

        def count(team, pred):
            return sum(1 for e in self.events if pred(e, team))

        teams = []
        for t in (100, 200):
            mk = lambda name: count(t, lambda e, tm: e["type"] == "ELITE_MONSTER_KILL" and e["killerTeamId"] == tm and e["monsterType"] == name)
            teams.append({"teamId": t, "win": t == self.winner, "objectives": {
                "champion": {"kills": sum(p["k"] for p in self.p.values() if p["team"] == t)},
                "dragon": {"kills": mk("DRAGON")}, "horde": {"kills": mk("HORDE")},
                "riftHerald": {"kills": mk("RIFTHERALD")}, "baron": {"kills": mk("BARON_NASHOR")},
                "tower": {"kills": count(t, lambda e, tm: e["type"] == "BUILDING_KILL" and e["teamId"] != tm and e["buildingType"] == "TOWER_BUILDING")},
                "inhibitor": {"kills": count(t, lambda e, tm: e["type"] == "BUILDING_KILL" and e["teamId"] != tm and e["buildingType"] == "INHIBITOR_BUILDING")},
            }})

        match_id = f"KR_{7400000000 + self.seed * 7919}"
        puuids = [p["puuid"] for p in self.p.values()]
        match = {
            "metadata": {"matchId": match_id, "participants": puuids},
            "info": {
                "gameCreation": self.start_ts - 60000, "gameStartTimestamp": self.start_ts,
                "gameEndTimestamp": self.start_ts + self.duration * 1000, "gameDuration": self.duration,
                "gameVersion": "16.23.721.4412", "queueId": 420, "mapId": 11, "platformId": "KR",
                "participants": parts, "teams": teams,
            },
        }
        timeline = {
            "metadata": {"matchId": match_id, "participants": puuids},
            "info": {"frameInterval": 60000, "frames": self.frames,
                     "participants": [{"participantId": p["pid"], "puuid": p["puuid"]} for p in self.p.values()]},
        }
        return match, timeline


def _poisson(rng, lam):
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def generate_match(seed: int, me: dict, start_ts: int):
    """me = {"puuid", "name", "tag"} → (match, timeline)"""
    sim = _Sim(seed, me, start_ts)
    sim.run()
    return sim.to_riot()
