"""분석 결과 → HTML 파일."""
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .charts import gold_chart
from .llm_text import QUESTIONS, build_text

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
_env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["j2", "html"]))


def render_match(a: dict, out: Path) -> None:
    html = _env.get_template("match.html.j2").render(
        **a, s=a["stats"], chart=gold_chart(a), questions=QUESTIONS,
        llm_short=build_text(a), llm_detail=build_text(a, detail=True),
    )
    out.write_text(html, encoding="utf-8")


def summary(a: dict, file: str) -> dict:
    m, s = a["meta"], a["stats"]
    return {"file": file, "win": m["win"], "result": m["result"], "duration": m["duration"], "champion": m["champion"],
            "position": m["position"], "k": s["kills"], "d": s["deaths"], "a": s["assists"], "cs": s["cs"],
            "cspm": s["cspm"], "opp": a["opp"]["champion"] if a["opp"] else "-", "queue": m["queue"],
            "date": m["date_short"], "sort": m["date"]}


def render_index(rows: list, out: Path, player: str, mock: bool = False) -> None:
    rows = sorted(rows, key=lambda r: r["sort"], reverse=True)
    out.write_text(_env.get_template("index.html.j2").render(matches=rows, player=player, mock=mock), encoding="utf-8")
