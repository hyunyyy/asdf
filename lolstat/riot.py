"""Riot API 클라이언트 (호출 제한 준수 + 로컬 캐시)."""
import json
import os
import time
from collections import deque
from pathlib import Path
from urllib.parse import quote

import requests

REGIONAL = "https://asia.api.riotgames.com"   # account-v1, match-v5 (KR 계정)
PLATFORM = "https://kr.api.riotgames.com"     # league-v4


class RiotError(Exception):
    pass


def load_api_key(root: Path) -> str:
    key = os.environ.get("RIOT_API_KEY")
    env = root / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("RIOT_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        raise RiotError("RIOT_API_KEY가 없어요. .env 파일에 RIOT_API_KEY=... 를 넣거나 환경변수로 설정하세요.")
    return key


class RateLimiter:
    """개발/개인 키 기본 제한: 1초 20회, 2분 100회."""

    def __init__(self, limits=((20, 1.0), (100, 120.0))):
        self.limits = limits
        self.calls = deque()

    def wait(self):
        while True:
            now = time.monotonic()
            longest = max(w for _, w in self.limits)
            while self.calls and now - self.calls[0] > longest:
                self.calls.popleft()
            sleep = 0.0
            for n, window in self.limits:
                recent = [t for t in self.calls if now - t < window]
                if len(recent) >= n:
                    sleep = max(sleep, window - (now - recent[0]) + 0.05)
            if sleep <= 0:
                self.calls.append(now)
                return
            time.sleep(sleep)


class Riot:
    def __init__(self, api_key: str, cache_dir: Path):
        self.s = requests.Session()
        self.s.headers["X-Riot-Token"] = api_key
        self.limiter = RateLimiter()
        self.cache = cache_dir
        (self.cache / "matches").mkdir(parents=True, exist_ok=True)

    def get(self, url, params=None):
        for attempt in range(5):
            self.limiter.wait()
            try:
                r = self.s.get(url, params=params, timeout=20)
            except requests.RequestException as e:
                raise RiotError(f"네트워크 오류 ({type(e).__name__}): Riot 서버에 접속할 수 없어요. 접속이 막혀 있는지 확인하세요.") from e
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                wait = int(r.headers.get("Retry-After", "10"))
                print(f"  호출 제한 도달, {wait}초 대기…")
                time.sleep(wait)
                continue
            if r.status_code in (500, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            if r.status_code in (401, 403):
                raise RiotError(f"{r.status_code}: API 키가 없거나 만료됐어요. (개발용 키는 24시간마다 재발급 필요)")
            if r.status_code == 404:
                raise RiotError(f"404: 찾을 수 없음 — {url}")
            raise RiotError(f"{r.status_code}: {r.text[:200]}")
        raise RiotError(f"재시도 초과: {url}")

    # ----- account / league -----
    def account(self, game_name: str, tag: str) -> dict:
        return self.get(f"{REGIONAL}/riot/account/v1/accounts/by-riot-id/{quote(game_name)}/{quote(tag)}")

    def league(self, puuid: str) -> list:
        return self.get(f"{PLATFORM}/lol/league/v4/entries/by-puuid/{puuid}")

    # ----- match -----
    def match_ids(self, puuid: str, count: int = 20, queue: int | None = None) -> list:
        params = {"start": 0, "count": min(100, count)}
        if queue:
            params["queue"] = queue
        return self.get(f"{REGIONAL}/lol/match/v5/matches/by-puuid/{puuid}/ids", params)

    def _cached(self, name: str, url: str) -> dict:
        path = self.cache / "matches" / name
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        data = self.get(url)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data

    def is_cached(self, match_id: str) -> bool:
        return (self.cache / "matches" / f"{match_id}_timeline.json").exists()

    def match(self, match_id: str) -> dict:
        return self._cached(f"{match_id}.json", f"{REGIONAL}/lol/match/v5/matches/{match_id}")

    def timeline(self, match_id: str) -> dict:
        return self._cached(f"{match_id}_timeline.json", f"{REGIONAL}/lol/match/v5/matches/{match_id}/timeline")
