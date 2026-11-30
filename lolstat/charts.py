"""인라인 SVG 차트. 외부 라이브러리 없이 HTML 하나로 열리게 하려고 직접 그린다."""
from html import escape


def gold_chart(a: dict) -> str:
    series = a["series"]
    dur = a["meta"]["duration_min"]
    W, PL, PR, PT, PH = 760, 64, 14, 12, 190
    x0 = PL
    x1 = W - PR
    base_y = PT + PH
    track1, track2 = base_y + 40, base_y + 66
    H = track2 + 18

    peak = max([abs(s["team"]) for s in series] + [abs(s.get("lane", 0)) for s in series] + [1000])
    step = 1000 if peak <= 4000 else 2000 if peak <= 9000 else 5000
    ymax = step * -(-peak * 1.05 // step)

    X = lambda t: x0 + t / dur * (x1 - x0)
    Y = lambda v: PT + PH / 2 - v / ymax * (PH / 2)
    zero = Y(0)
    out = [f'<svg class="gold-chart" viewBox="0 0 {W} {H}" role="img" aria-label="골드 격차 그래프">']
    out.append(f'<defs><clipPath id="clip-up"><rect x="{x0}" y="{PT}" width="{x1 - x0}" height="{zero - PT}"/></clipPath>'
               f'<clipPath id="clip-down"><rect x="{x0}" y="{zero}" width="{x1 - x0}" height="{base_y - zero}"/></clipPath></defs>')

    # 격자
    v = -ymax
    while v <= ymax:
        y = Y(v)
        out.append(f'<line class="grid{" zero" if v == 0 else ""}" x1="{x0}" x2="{x1}" y1="{y:.1f}" y2="{y:.1f}"/>')
        label = "0" if v == 0 else f"{v / 1000:+g}k"
        out.append(f'<text class="axis" x="{x0 - 8}" y="{y + 4:.1f}" text-anchor="end">{label}</text>')
        v += step
    for m in range(0, int(dur) + 1, 5):
        out.append(f'<line class="grid faint" x1="{X(m):.1f}" x2="{X(m):.1f}" y1="{PT}" y2="{base_y}"/>')
        out.append(f'<text class="axis" x="{X(m):.1f}" y="{base_y + 16}" text-anchor="middle">{m}분</text>')

    # 내 데스 세로선
    for d in a["deaths"]:
        x = X(d["ms"] / 60000)
        out.append(f'<line class="death-line" x1="{x:.1f}" x2="{x:.1f}" y1="{PT}" y2="{track1}"/>')

    # 팀 골드 격차 영역 + 선
    pts = " ".join(f"{X(s['t']):.1f},{Y(s['team']):.1f}" for s in series)
    area = f"M{X(series[0]['t']):.1f},{zero:.1f} L{pts.replace(' ', ' L')} L{X(series[-1]['t']):.1f},{zero:.1f} Z"
    out.append(f'<path class="area-up" clip-path="url(#clip-up)" d="{area}"/>')
    out.append(f'<path class="area-down" clip-path="url(#clip-down)" d="{area}"/>')
    out.append(f'<polyline class="line-up" clip-path="url(#clip-up)" points="{pts}"/>')
    out.append(f'<polyline class="line-down" clip-path="url(#clip-down)" points="{pts}"/>')
    if any("lane" in s for s in series):
        lp = " ".join(f"{X(s['t']):.1f},{Y(s['lane']):.1f}" for s in series if "lane" in s)
        out.append(f'<polyline class="line-lane" points="{lp}"/>')

    # 데이터 점 (hover 툴팁)
    for s in series:
        tip = f"{s['t']:.0f}분 · 팀 {s['team']:+,}" + (f" · {a['meta']['opp_label']} {s['lane']:+,}" if "lane" in s else "")
        out.append(f'<circle class="pt" cx="{X(s["t"]):.1f}" cy="{Y(s["team"]):.1f}" r="5"><title>{escape(tip)}</title></circle>')

    # 트랙: 킬/데스, 오브젝트
    out.append(f'<text class="track-label" x="{x0 - 8}" y="{track1 + 4}" text-anchor="end">킬·데스</text>')
    out.append(f'<text class="track-label" x="{x0 - 8}" y="{track2 + 4}" text-anchor="end">오브젝트</text>')
    out.append(f'<line class="track" x1="{x0}" x2="{x1}" y1="{track1}" y2="{track1}"/>')
    out.append(f'<line class="track" x1="{x0}" x2="{x1}" y1="{track2}" y2="{track2}"/>')
    for k in a["kills"]:
        x = X(k["ms"] / 60000)
        cls = "mk-assist" if k["assist"] else "mk-kill"
        r = 3.5 if k["assist"] else 5
        tip = f"{k['t']} {k['victim']} {'처치 관여' if k['assist'] else '처치'}"
        out.append(f'<circle class="{cls}" cx="{x:.1f}" cy="{track1}" r="{r}"><title>{escape(tip)}</title></circle>')
    for d in a["deaths"]:
        x = X(d["ms"] / 60000)
        s = 5
        tip = f"{d['t']} 사망 · {d['where']} · {d['kind']}"
        out.append(f'<g class="mk-death{" expensive" if d["expensive"] else ""}"><title>{escape(tip)}</title>'
                   f'<line x1="{x - s:.1f}" y1="{track1 - s}" x2="{x + s:.1f}" y2="{track1 + s}"/>'
                   f'<line x1="{x - s:.1f}" y1="{track1 + s}" x2="{x + s:.1f}" y2="{track1 - s}"/></g>')
    for o in a["objectives"]:
        x = X(o["ms"] / 60000)
        tip = f"{o['t']} {'아군' if o['taker'] == 'ally' else '적'} {o['label']}"
        if o["kind"] == "building":
            out.append(f'<path class="obj-{o["taker"]} tower" d="M{x - 4:.1f},{track2 + 4} L{x:.1f},{track2 - 4} L{x + 4:.1f},{track2 + 4} Z">'
                       f'<title>{escape(tip)}</title></path>')
        else:
            out.append(f'<g class="obj-{o["taker"]} monster"><title>{escape(tip)}</title>'
                       f'<rect x="{x - 7:.1f}" y="{track2 - 7}" width="14" height="14" rx="3"/>'
                       f'<text x="{x:.1f}" y="{track2 + 3.5}" text-anchor="middle">{o["code"]}</text></g>')
    out.append("</svg>")
    return "".join(out)
