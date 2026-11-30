"""한글 표시 이름과 게임 규칙 상수.

지금은 목업에 필요한 만큼만 손으로 적어 둔 임시 표다.
실제 API 연동 단계에서는 Data Dragon(ko_KR)에서 챔피언/아이템/룬/스펠 이름을 받아 대체한다.
"""

CHAMPIONS = {
    "Renekton": "레넥톤", "KSante": "크산테", "Garen": "가렌", "Jax": "잭스", "Aatrox": "아트록스",
    "LeeSin": "리 신", "Viego": "비에고", "Vi": "바이", "Graves": "그레이브즈", "Kindred": "킨드레드",
    "Ahri": "아리", "Syndra": "신드라", "Orianna": "오리아나", "Viktor": "빅토르", "Leblanc": "르블랑",
    "Jhin": "진", "Kaisa": "카이사", "Ezreal": "이즈리얼", "Jinx": "징크스", "Varus": "바루스",
    "Nautilus": "노틸러스", "Rakan": "라칸", "Thresh": "쓰레쉬", "Lulu": "룰루", "Leona": "레오나",
}

POSITIONS = {"TOP": "탑", "JUNGLE": "정글", "MIDDLE": "미드", "BOTTOM": "원딜", "UTILITY": "서포터"}
POSITION_ORDER = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]

QUEUES = {420: "솔로랭크", 440: "자유랭크", 400: "일반 (드래프트)", 430: "일반", 480: "신속 대전", 490: "빠른 대전", 450: "칼바람 나락"}

ITEMS = {
    # 시작 / 소모품 / 장신구
    1054: "도란의 방패", 1055: "도란의 검", 1056: "도란의 반지", 2003: "체력 물약", 2055: "제어 와드",
    3340: "투명 와드", 3363: "망원형 개조", 3364: "예언자의 렌즈",
    # 하위 아이템
    1001: "장화", 1026: "방출의 마법봉", 1052: "증폭의 고서", 1058: "쓸데없이 큰 지팡이",
    3802: "잃어버린 장", 3145: "마법공학 교류 발전기", 3191: "탐색자의 팔찌", 4630: "파멸의 보석",
    # 신발
    3006: "광전사의 군화", 3020: "마법사의 신발", 3047: "판금 장화", 3111: "헤르메스의 발걸음",
    # 완성 아이템
    6655: "루덴의 동반자", 4645: "그림자불꽃", 3089: "라바돈의 죽음모자", 3157: "존야의 모래시계",
    3135: "공허의 지팡이", 6610: "갈라진 하늘", 3053: "스테락의 도전", 3071: "칠흑의 양날 도끼",
    3065: "정령의 형상", 3742: "망자의 갑옷", 6692: "월식", 6333: "죽음의 무도", 3026: "수호 천사",
    6672: "크라켄 학살자", 3031: "무한의 대검", 3094: "고속 연사포", 3036: "도미닉 경의 인사",
    3072: "피바라기", 3190: "강철의 솔라리 펜던트", 3109: "기사의 맹세", 3050: "지크의 융합",
    2065: "슈렐리아의 군가", 6617: "월석 재생기",
}

# 완성 아이템(핵심템) 판정용. 신발은 따로 표시.
COMPLETED_ITEMS = {
    6655, 4645, 3089, 3157, 3135, 6610, 3053, 3071, 3065, 3742, 6692, 6333, 3026,
    6672, 3031, 3094, 3036, 3072, 3190, 3109, 3050, 2065, 6617,
}
BOOTS = {3006, 3020, 3047, 3111}
TRINKETS = {3340, 3363, 3364}

SPELLS = {4: "점멸", 14: "점화", 12: "순간이동", 11: "강타", 7: "회복", 3: "탈진", 21: "방어막", 6: "유체화"}

RUNES = {
    8112: "감전", 8128: "어둠의 수확", 8229: "신비로운 유성", 8214: "콩콩이 소환",
    8010: "정복자", 8005: "집중 공격", 8021: "치명적 속도", 8437: "착취의 손아귀",
    8439: "여진", 8465: "수호자",
}
RUNE_STYLES = {8000: "정밀", 8100: "지배", 8200: "마법", 8300: "영감", 8400: "결의"}

MONSTERS = {"DRAGON": "드래곤", "BARON_NASHOR": "바론", "RIFTHERALD": "전령", "HORDE": "공허 유충", "ATAKHAN": "아타칸"}
DRAGONS = {
    "FIRE_DRAGON": "화염", "WATER_DRAGON": "바다", "EARTH_DRAGON": "대지", "AIR_DRAGON": "바람",
    "HEXTECH_DRAGON": "마법공학", "CHEMTECH_DRAGON": "화학공학", "ELDER_DRAGON": "장로",
}
LANES = {"TOP_LANE": "탑", "MID_LANE": "미드", "BOT_LANE": "봇"}
TOWERS = {"OUTER_TURRET": "1차 포탑", "INNER_TURRET": "2차 포탑", "BASE_TURRET": "3차 포탑", "NEXUS_TURRET": "쌍둥이 포탑"}

SKILL_KEYS = {1: "Q", 2: "W", 3: "E", 4: "R"}

# 레벨별 누적 경험치 (레벨 n이 되려면 XP_TABLE[n-1] 이상)
XP_TABLE = [0, 280, 660, 1140, 1720, 2400, 3180, 4060, 5040, 6120, 7300, 8580, 9960, 11440, 13020, 14700, 16480, 18360]
# 레벨별 기본 부활 대기시간(초). 15분 이후엔 시간에 비례해 늘어난다. 근삿값.
_BASE_RESPAWN = [6, 6, 8, 8, 10, 12, 16, 21, 26, 32.5, 35, 37.5, 40, 42.5, 45, 47.5, 50, 52.5]


def champ_name(champion_id: str) -> str:
    return CHAMPIONS.get(champion_id, champion_id)


def item_name(item_id: int) -> str:
    return ITEMS.get(item_id, f"아이템 #{item_id}")


def level_from_xp(xp: float) -> int:
    return sum(1 for need in XP_TABLE if xp >= need)


def respawn_seconds(level: int, minute: float) -> float:
    """부활 대기시간 근삿값(초)."""
    base = _BASE_RESPAWN[max(1, min(18, level)) - 1]
    scale = 1 + min(0.5, max(0.0, minute - 15) * 0.0425)
    return base * scale


# ---------- Data Dragon (ko_KR) ----------
DDRAGON = "https://ddragon.leagueoflegends.com"


def load_ddragon(cache_dir, version: str | None = None) -> str | None:
    """Data Dragon에서 한글 이름을 받아 위 표들을 덮어쓴다. 실패하면 None (내장 표 사용)."""
    import json
    from pathlib import Path

    import requests

    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    def fetch(name, url):
        path = cache_dir / name
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        path.write_text(r.text, encoding="utf-8")
        return r.json()

    try:
        if not version:
            version = requests.get(f"{DDRAGON}/api/versions.json", timeout=20).json()[0]
        base = f"{DDRAGON}/cdn/{version}/data/ko_KR"
        champs = fetch(f"{version}_champion.json", f"{base}/champion.json")["data"]
        items = fetch(f"{version}_item.json", f"{base}/item.json")["data"]
        runes = fetch(f"{version}_runes.json", f"{base}/runesReforged.json")
        spells = fetch(f"{version}_summoner.json", f"{base}/summoner.json")["data"]
    except Exception as e:  # 네트워크 차단 등
        print(f"  Data Dragon 사용 불가 ({type(e).__name__}) → 내장 이름표 사용")
        return None

    CHAMPIONS.update({cid: c["name"] for cid, c in champs.items()})
    CHAMPIONS["FiddleSticks"] = CHAMPIONS.get("Fiddlesticks", "피들스틱")  # 경기 데이터 쪽 표기 차이
    for iid, it in items.items():
        iid = int(iid)
        ITEMS[iid] = it["name"]
        tags, total = it.get("tags", []), it.get("gold", {}).get("total", 0)
        if "Boots" in tags and "into" not in it and total > 300:
            BOOTS.add(iid)
        elif "into" not in it and total >= 2000 and "Consumable" not in tags:
            COMPLETED_ITEMS.add(iid)
    for style in runes:
        RUNE_STYLES[style["id"]] = style["name"]
        for slot in style["slots"]:
            for rune in slot["runes"]:
                RUNES[rune["id"]] = rune["name"]
    SPELLS.update({int(s["key"]): s["name"] for s in spells.values()})
    return version
