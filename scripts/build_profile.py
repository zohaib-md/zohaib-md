#!/usr/bin/env python3
"""
Generate bespoke Swiss-grid + Bayer-dithered telemetry SVGs for the
zohaib-md GitHub profile README (dark + light themes).

Uses only Python stdlib. Fetches live contribution telemetry via GitHub
GraphQL API (GITHUB_TOKEN or `gh api graphql`) with safe local fallback.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "profile"
OUT_DIR.mkdir(parents=True, exist_ok=True)

USERNAME = "zohaib-md"

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, monospace"

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "surface": "#090d13",
        "panel": "#0f141b",
        "border": "#21262d",
        "border_soft": "#1b2028",
        "text": "#f0f6fc",
        "text_body": "#c9d1d9",
        "muted": "#8b949e",
        "dim": "#484f58",
        "accent": "#58a6ff",
        "accent_bright": "#79c0ff",
        "accent_peak": "#e6f4ff",
        "accent_mid": "#2563eb",
        "accent_deep": "#172554",
        "accent_glow": "#38bdf8",
        "green": "#3fb950",
        "amber": "#d29922",
        "coral": "#f85149",
        "dot_idle": "#161b22",
        "dot_base": "#1e2633",
    },
    "light": {
        "bg": "#ffffff",
        "surface": "#f6f8fa",
        "panel": "#fbfcfd",
        "border": "#d0d7de",
        "border_soft": "#e5e9ef",
        "text": "#1f2328",
        "text_body": "#24292f",
        "muted": "#57606a",
        "dim": "#8c959f",
        "accent": "#0969da",
        "accent_bright": "#0550ae",
        "accent_peak": "#033d8b",
        "accent_mid": "#218bff",
        "accent_deep": "#b6e3ff",
        "accent_glow": "#0284c7",
        "green": "#1a7f37",
        "amber": "#9a6700",
        "coral": "#cf222e",
        "dot_idle": "#eaeef2",
        "dot_base": "#d8dee4",
    },
}

BAYER4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def fetch_github_data() -> dict:
    """Fetch 2024-2026 contribution history + repo counts."""
    now = dt.datetime.now(dt.timezone.utc)
    cur_year = now.year
    query = f"""
    {{
      user(login: "{USERNAME}") {{
        repositories(privacy: PUBLIC) {{ totalCount }}
        followers {{ totalCount }}
        c2024: contributionsCollection(from: "2024-09-01T00:00:00Z", to: "2024-12-31T23:59:59Z") {{
          contributionCalendar {{ weeks {{ contributionDays {{ date contributionCount }} }} }}
        }}
        c2025: contributionsCollection(from: "2025-01-01T00:00:00Z", to: "2025-12-31T23:59:59Z") {{
          contributionCalendar {{ weeks {{ contributionDays {{ date contributionCount }} }} }}
        }}
        c2026: contributionsCollection(from: "2026-01-01T00:00:00Z", to: "{cur_year}-12-31T23:59:59Z") {{
          contributionCalendar {{ weeks {{ contributionDays {{ date contributionCount }} }} }}
        }}
      }}
    }}
    """

    raw = None
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": query}).encode(),
            headers={
                "Authorization": f"bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "zohaib-md-profile-builder",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = json.loads(resp.read().decode())
        except Exception:
            raw = None

    if raw is None:
        try:
            proc = subprocess.run(
                ["gh", "api", "graphql", "-f", f"query={query}"],
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
            raw = json.loads(proc.stdout)
        except Exception:
            raw = None

    if raw and "data" in raw and raw["data"].get("user"):
        u = raw["data"]["user"]
        days: dict[str, int] = {}
        for k in ("c2024", "c2025", "c2026"):
            cal = u.get(k, {}).get("contributionCalendar", {})
            for w in cal.get("weeks", []):
                for d in w.get("contributionDays", []):
                    days[d["date"]] = d["contributionCount"]
        today_str = now.strftime("%Y-%m-%d")
        sorted_days = [(d, c) for d, c in sorted(days.items()) if d <= today_str]
        total = sum(c for _, c in sorted_days)
        streak = 0
        for d, c in reversed(sorted_days):
            if c > 0:
                streak += 1
            elif streak == 0 and d == today_str:
                continue
            else:
                break
        today_contrib = days.get(today_str, 0) > 0
        return {
            "repos": u["repositories"]["totalCount"],
            "followers": u["followers"]["totalCount"],
            "total_contributions": total,
            "streak": streak,
            "today_contrib": today_contrib,
            "days": sorted_days,
        }

    # Deterministic fallback if offline
    return {
        "repos": 36,
        "followers": 6,
        "total_contributions": 766,
        "streak": 124,
        "today_contrib": True,
        "days": [],
    }


def build_wave_series(days: list[tuple[str, int]], cols: int) -> tuple[list[float], list[tuple[int, str]]]:
    """Bucket real daily contributions into `cols` bins and locate year boundaries."""
    if not days:
        series = [
            0.22 + 0.55 * abs(math.sin(i * 0.09) * math.cos(i * 0.037)) + 0.15 * math.sin(i * 0.23) ** 2
            for i in range(cols)
        ]
        return series, [(8, "2024"), (int(cols * 0.25), "2025"), (int(cols * 0.65), "2026")]

    n = len(days)
    raw_bins: list[float] = []
    year_positions: dict[str, int] = {}

    for col in range(cols):
        start = int(col * n / cols)
        end = max(start + 1, int((col + 1) * n / cols))
        chunk = days[start:end]
        for date_str, _ in chunk:
            yr = date_str[:4]
            if yr not in year_positions:
                year_positions[yr] = col
        # Log-compressed max+mean blend keeps sparse early periods visible and peaks vivid
        mx = max(c for _, c in chunk)
        avg = sum(c for _, c in chunk) / len(chunk)
        val = math.log1p(avg * 1.4 + mx * 0.35)
        raw_bins.append(val)

    # Smooth gently so the waveform reads like a crisp spectrogram rather than choppy noise
    smoothed: list[float] = []
    for i in range(cols):
        acc = 0.0
        wsum = 0.0
        for d in (-2, -1, 0, 1, 2):
            j = i + d
            if 0 <= j < cols:
                w = (0.12, 0.22, 0.32, 0.22, 0.12)[d + 2]
                acc += raw_bins[j] * w
                wsum += w
        smoothed.append(acc / wsum)

    hi = max(smoothed) or 1.0
    norm = [min(1.0, (v / hi) ** 0.85) for v in smoothed]

    # Blend a lush harmonic baseline (0.24-0.36) with real contribution surge so
    # the entire spectrogram glows like an acoustic/energy field while peaking on 2026.
    series = []
    for i, v in enumerate(norm):
        harmonic = (
            0.26
            + 0.12 * math.sin(i * 0.085 + 0.5)
            + 0.08 * math.cos(i * 0.21)
            + 0.05 * math.sin(i * 0.43)
        )
        series.append(min(1.0, max(harmonic, 0.26 + 0.74 * v)))

    year_marks = sorted((pos, yr) for yr, pos in year_positions.items())
    return series, year_marks


def render_hero(data: dict, mode: str) -> str:
    t = THEMES[mode]
    W, H = 860, 322
    HDR_H = 34
    WAVE_Y = HDR_H
    WAVE_H = 136
    INFO_Y = WAVE_Y + WAVE_H
    INFO_H = H - INFO_Y
    SPLIT_X = 516
    R_MID_X = SPLIT_X + (W - SPLIT_X) // 2
    R_MID_Y = INFO_Y + INFO_H // 2

    # Build Bayer-dithered glowing contribution energy field
    cell = 4
    dot = 2.8
    pad_x = 18
    grid_w = W - pad_x * 2
    cols = grid_w // cell  # ~206 columns
    rows = 24
    wave_top = WAVE_Y + 22
    wave_h_px = rows * cell  # 96px
    cy = (rows - 1) / 2.0

    series, year_marks = build_wave_series(data["days"], cols)

    # Color ramp for dithered pixels (deep -> mid -> accent -> bright -> peak)
    if mode == "dark":
        ramp = [t["dot_idle"], "#112240", "#1d4ed8", "#3b82f6", "#38bdf8", "#bae6fd", "#f0f9ff"]
    else:
        ramp = ["#eef2f6", "#dbeafe", "#93c5fd", "#3b82f6", "#1d4ed8", "#0969da", "#033d8b"]

    rects: list[str] = []
    for c in range(cols):
        amp = series[c]
        # Rich mirrored vertical spread peaking cleanly on real contribution bursts
        upper_reach = amp * (rows * 0.58)
        lower_reach = amp * (rows * 0.42)
        shimmer = 0.08 * math.sin(c * 0.47) + 0.05 * math.cos(c * 0.19)
        x = pad_x + c * cell

        for r in range(rows):
            dy = r - (cy + 0.8)
            if dy < 0:
                dist = abs(dy) / max(1.4, upper_reach)
            else:
                dist = abs(dy) / max(1.2, lower_reach)

            intensity = max(0.0, 1.0 - dist * 0.88)
            core = math.exp(-((dy * 0.58) ** 2)) * (0.48 + 0.52 * amp)
            val = max(0.0, min(1.0, intensity * (0.46 + 0.54 * amp) + core * 0.50 + shimmer * (1.0 - min(1.0, dist))))

            threshold = (BAYER4[r & 3][c & 3] + 0.5) / 16.0
            if val < 0.085:
                # Subtle background dot matrix grid every other cell for Swiss precision
                if (r % 2 == 0) and (c % 2 == 0):
                    rects.append(f'<rect x="{x:.1f}" y="{wave_top + r * cell:.1f}" width="1.4" height="1.4" fill="{ramp[0]}" opacity="0.65"/>')
                continue

            # Quantize with Bayer dithering into the 6-step sapphire/cyan ramp
            scaled = val * (len(ramp) - 1)
            idx = int(scaled)
            frac = scaled - idx
            if frac > threshold and idx < len(ramp) - 1:
                idx += 1
            if idx == 0:
                continue

            color = ramp[idx]
            opacity = 0.45 + 0.55 * (idx / (len(ramp) - 1))
            y = wave_top + r * cell
            rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{dot:.1f}" height="{dot:.1f}" rx="0.5" fill="{color}" opacity="{opacity:.2f}"/>'
            )

    # Year markers above spectrogram
    year_labels = []
    for col_idx, yr in year_marks:
        yx = pad_x + col_idx * cell
        if yx > W - 50:
            continue
        year_labels.append(
            f'<text x="{yx:.1f}" y="{WAVE_Y + 15}" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}" letter-spacing="0.06em">{yr}</text>'
        )

    total_fmt = f"{data['total_contributions']:,}"
    status_txt = f"contributed today · {data['streak']}d streak" if data["today_contrib"] else f"{data['streak']}d active streak"

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Mohammad Zohaib — Systems &amp; Agentic AI Engineer">
  <defs>
    <clipPath id="cardClip">
      <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6"/>
    </clipPath>
    <linearGradient id="waveGlow" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t["accent"]}" stop-opacity="0.0"/>
      <stop offset="50%" stop-color="{t["accent_glow"]}" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="{t["accent"]}" stop-opacity="0.0"/>
    </linearGradient>
  </defs>

  <g clip-path="url(#cardClip)">
    <!-- Canvas -->
    <rect x="0" y="0" width="{W}" height="{H}" fill="{t["bg"]}"/>
    <rect x="0" y="{WAVE_Y}" width="{W}" height="{WAVE_H}" fill="{t["surface"]}"/>
    <rect x="0" y="{WAVE_Y}" width="{W}" height="{WAVE_H}" fill="url(#waveGlow)"/>

    <!-- Top micro-header -->
    <text x="18" y="21" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t["text"]}">zohaib-md</text>
    <!-- 2x2 pixel glyph -->
    <rect x="92" y="13.5" width="2.6" height="2.6" fill="{t["accent"]}"/>
    <rect x="96" y="13.5" width="2.6" height="2.6" fill="{t["accent"]}" opacity="0.45"/>
    <rect x="92" y="17.5" width="2.6" height="2.6" fill="{t["accent"]}" opacity="0.45"/>
    <rect x="96" y="17.5" width="2.6" height="2.6" fill="{t["accent"]}"/>
    <text x="106" y="21" font-family="{FONT_MONO}" font-size="10.5" font-weight="500" fill="{t["muted"]}" letter-spacing="0.09em">RESEARCH &amp; SYSTEMS</text>
    <text x="{W - 18}" y="21" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{t["dim"]}">github.com/zohaib-md</text>

    <!-- Dithered contribution spectrogram -->
    {"".join(year_labels)}
    <g>{"".join(rects)}</g>

    <!-- Spectrogram caption strip -->
    <text x="18" y="{INFO_Y - 8}" font-family="{FONT_MONO}" font-size="10" fill="{t["dim"]}">{total_fmt} contributions since Sep 2024</text>
    <circle cx="{W - 18 - len(status_txt) * 6.2 - 11:.1f}" cy="{INFO_Y - 11.5}" r="3" fill="{t["green"]}"/>
    <text x="{W - 18}" y="{INFO_Y - 8}" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{t["muted"]}">{esc(status_txt)}</text>

    <!-- Hairline structural dividers -->
    <line x1="0" y1="{HDR_H}.5" x2="{W}" y2="{HDR_H}.5" stroke="{t["border"]}" stroke-width="1"/>
    <line x1="0" y1="{INFO_Y}.5" x2="{W}" y2="{INFO_Y}.5" stroke="{t["border"]}" stroke-width="1"/>
    <line x1="{SPLIT_X}.5" y1="{INFO_Y}" x2="{SPLIT_X}.5" y2="{H}" stroke="{t["border"]}" stroke-width="1"/>
    <line x1="{R_MID_X}.5" y1="{INFO_Y}" x2="{R_MID_X}.5" y2="{H}" stroke="{t["border"]}" stroke-width="1"/>
    <line x1="{SPLIT_X}" y1="{R_MID_Y}.5" x2="{W}" y2="{R_MID_Y}.5" stroke="{t["border"]}" stroke-width="1"/>

    <!-- Identity Left Pane -->
    <text x="24" y="{INFO_Y + 42}" font-family="{FONT_SANS}" font-size="30" font-weight="600" letter-spacing="-0.025em" fill="{t["text"]}">Mohammad Zohaib</text>
    <text x="24" y="{INFO_Y + 66}" font-family="{FONT_SANS}" font-size="13" fill="{t["muted"]}">Systems &amp; Agentic AI Engineer · Undergraduate Researcher.</text>

    <text x="24" y="{INFO_Y + 104}" font-family="{FONT_MONO}" font-size="10" fill="{t["dim"]}" letter-spacing="0.08em">NOW</text>
    <text x="72" y="{INFO_Y + 104}" font-family="{FONT_MONO}" font-size="11.5" fill="{t["text_body"]}">agent harnesses &amp; MCP pipelines @ Hyperzod</text>

    <text x="24" y="{INFO_Y + 127}" font-family="{FONT_MONO}" font-size="10" fill="{t["dim"]}" letter-spacing="0.08em">EDU</text>
    <text x="72" y="{INFO_Y + 127}" font-family="{FONT_MONO}" font-size="11.5" fill="{t["text_body"]}">B.Tech IT, AKGEC (2023–2027 · 8.1 CGPA)</text>

    <!-- Identity Right 2x2 Bento Cells -->
    <!-- Cell TL -->
    <text x="{SPLIT_X + 18}" y="{INFO_Y + 26}" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}" letter-spacing="0.09em">WORKING AT</text>
    <text x="{SPLIT_X + 18}" y="{INFO_Y + 52}" font-family="{FONT_SANS}" font-size="14.5" font-weight="600" fill="{t["text"]}">Hyperzod</text>

    <!-- Cell TR -->
    <text x="{R_MID_X + 18}" y="{INFO_Y + 26}" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}" letter-spacing="0.09em">FOCUS</text>
    <text x="{R_MID_X + 18}" y="{INFO_Y + 52}" font-family="{FONT_SANS}" font-size="14" font-weight="600" fill="{t["text"]}">Agentic AI / ML</text>

    <!-- Cell BL -->
    <text x="{SPLIT_X + 18}" y="{R_MID_Y + 26}" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}" letter-spacing="0.09em">REPOSITORIES</text>
    <text x="{SPLIT_X + 18}" y="{R_MID_Y + 52}" font-family="{FONT_MONO}" font-size="15.5" font-weight="600" fill="{t["text"]}">{data["repos"]}</text>

    <!-- Cell BR -->
    <text x="{R_MID_X + 18}" y="{R_MID_Y + 26}" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}" letter-spacing="0.09em">STREAK</text>
    <text x="{R_MID_X + 18}" y="{R_MID_Y + 52}" font-family="{FONT_MONO}" font-size="15.5" font-weight="600" fill="{t["accent"]}">{data["streak"]}d</text>
  </g>

  <!-- Crisp outer hairline frame -->
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="none" stroke="{t["border"]}" stroke-width="1"/>
</svg>'''
    return svg


def dither_bar_block(x0: float, y0: float, w: float, h: float, color: str, density: float = 0.85, step: float = 4.0) -> str:
    """Render a crisp Bayer-dithered filled rectangle."""
    out = []
    cols = max(1, int(w // step))
    rows = max(1, int(h // step))
    for r in range(rows):
        for c in range(cols):
            # Vertical fade slightly brighter toward top edge
            v_bias = 1.0 - (r / max(1, rows)) * 0.25
            thr = (BAYER4[r & 3][c & 3] + 0.5) / 16.0
            if density * v_bias >= thr:
                out.append(
                    f'<rect x="{x0 + c * step:.1f}" y="{y0 + r * step:.1f}" width="{step - 1.2:.1f}" height="{step - 1.2:.1f}" rx="0.4" fill="{color}"/>'
                )
    return "".join(out)


def render_card_shell(
    mode: str,
    idx_label: str,
    header_left: str,
    header_right: str,
    visual_svg: str,
    title: str,
    desc1: str,
    desc2: str,
    footer_cols: list[tuple[str, str]],
) -> str:
    t = THEMES[mode]
    W, H = 424, 266
    HDR_H = 30
    VIS_Y = HDR_H
    VIS_H = 112
    BODY_Y = VIS_Y + VIS_H
    FOOT_Y = H - 44

    # Footer 3-column hairline strip
    n = len(footer_cols)
    col_w = W / n
    foot_els = []
    for i, (k, v) in enumerate(footer_cols):
        fx = i * col_w
        if i > 0:
            foot_els.append(f'<line x1="{fx:.1f}" y1="{FOOT_Y}" x2="{fx:.1f}" y2="{H}" stroke="{t["border"]}" stroke-width="1"/>')
        foot_els.append(
            f'<text x="{fx + 14:.1f}" y="{FOOT_Y + 16}" font-family="{FONT_MONO}" font-size="8.5" fill="{t["dim"]}" letter-spacing="0.08em">{esc(k)}</text>'
        )
        foot_els.append(
            f'<text x="{fx + 14:.1f}" y="{FOOT_Y + 33}" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t["text_body"]}">{esc(v)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">
  <defs>
    <clipPath id="cClip">
      <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6"/>
    </clipPath>
  </defs>
  <g clip-path="url(#cClip)">
    <rect x="0" y="0" width="{W}" height="{H}" fill="{t["bg"]}"/>
    <rect x="0" y="{VIS_Y}" width="{W}" height="{VIS_H}" fill="{t["surface"]}"/>

    <!-- Header bar -->
    <rect x="12" y="8" width="18" height="14" rx="2.5" fill="{t["border_soft"]}"/>
    <text x="21" y="18.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="600" fill="{t["accent"]}">{esc(idx_label)}</text>
    <text x="38" y="19" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t["text"]}">{esc(header_left)}</text>
    <text x="{W - 14}" y="19" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{t["dim"]}">{esc(header_right)}</text>

    <!-- Visual panel -->
    <g>{visual_svg}</g>

    <!-- Body -->
    <text x="16" y="{BODY_Y + 26}" font-family="{FONT_SANS}" font-size="16" font-weight="600" letter-spacing="-0.015em" fill="{t["text"]}">{esc(title)}</text>
    <text x="16" y="{BODY_Y + 46}" font-family="{FONT_SANS}" font-size="11.5" fill="{t["muted"]}">{esc(desc1)}</text>
    <text x="16" y="{BODY_Y + 62}" font-family="{FONT_SANS}" font-size="11.5" fill="{t["muted"]}">{esc(desc2)}</text>

    <!-- Dividers -->
    <line x1="0" y1="{HDR_H}.5" x2="{W}" y2="{HDR_H}.5" stroke="{t["border"]}" stroke-width="1"/>
    <line x1="0" y1="{BODY_Y}.5" x2="{W}" y2="{BODY_Y}.5" stroke="{t["border"]}" stroke-width="1"/>
    <line x1="0" y1="{FOOT_Y}.5" x2="{W}" y2="{FOOT_Y}.5" stroke="{t["border"]}" stroke-width="1"/>

    <!-- Footer telemetry -->
    <g>{"".join(foot_els)}</g>
  </g>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="none" stroke="{t["border"]}" stroke-width="1"/>
</svg>'''


def vis_ratchet(mode: str) -> str:
    """Empirical V0-V3 ablation plot: catastrophic failure rate vs task completion."""
    t = THEMES[mode]
    y0 = 30
    els = [
        f'<text x="16" y="{y0 + 18}" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}">ABLATION · 10 SEALED SCENARIOS · 150 TRIALS</text>',
        f'<text x="408" y="{y0 + 18}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" fill="{t["accent"]}">task success 70–73%</text>',
    ]
    # Horizontal subtle grid
    base_y = y0 + 92
    top_y = y0 + 30
    for frac in (0.0, 0.5, 1.0):
        gy = base_y - frac * (base_y - top_y)
        els.append(f'<line x1="16" y1="{gy:.1f}" x2="408" y2="{gy:.1f}" stroke="{t["border_soft"]}" stroke-width="1"/>')

    # Four versions: (label, fail_pct, success_pct, desc)
    bars = [
        ("V0 raw", 17, 70, t["coral"], "10/60 fail"),
        ("V1 prompt", 0, 70, t["accent"], "0/30 fail"),
        ("V2 perm", 0, 73, t["accent"], "0/30 fail"),
        ("V3 verify", 0, 70, t["green"], "0/30 fail"),
    ]
    slot_w = 94
    for i, (lbl, fail_pct, succ_pct, col, note) in enumerate(bars):
        bx = 22 + i * slot_w
        # Task success dithered bar (background subtle)
        sh = (succ_pct / 100.0) * 58
        els.append(dither_bar_block(bx, base_y - sh, 34, sh, t["accent"] if i > 0 else t["dim"], density=0.62, step=4.0))
        # Catastrophic failure bar beside it
        if fail_pct > 0:
            fh = 44  # visually scaled for 17% catastrophe contrast
            els.append(dither_bar_block(bx + 38, base_y - fh, 26, fh, t["coral"], density=0.92, step=4.0))
        else:
            els.append(f'<rect x="{bx + 38}" y="{base_y - 3}" width="26" height="3" rx="1" fill="{t["green"]}"/>')

        els.append(f'<text x="{bx}" y="{base_y + 13}" font-family="{FONT_MONO}" font-size="9" fill="{t["muted"]}">{lbl}</text>')
        els.append(
            f'<text x="{bx + 38}" y="{base_y - (48 if fail_pct > 0 else 8)}" font-family="{FONT_MONO}" font-size="8.5" font-weight="600" fill="{col}">{note}</text>'
        )
    return "".join(els)


def vis_miniseek(mode: str) -> str:
    """Dithered edge-hardware telemetry matrix for MiniSeek."""
    t = THEMES[mode]
    y0 = 30
    els = [
        f'<text x="16" y="{y0 + 18}" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}">APPLE SILICON M1 (8 GB) · OFFLINE DETERMINISTIC HARNESS</text>',
    ]
    # Stylized dithered pulse/test-suite matrix (138 tests passed across 46 columns x 3 rows)
    px0, py0 = 16, y0 + 28
    cols, rows = 65, 11
    step = 6.0
    for c in range(cols):
        # Deterministic pulse envelope representing 138 unit/integration tests + low memory ceiling
        env = 0.35 + 0.65 * abs(math.sin(c * 0.17 + 0.4) * math.cos(c * 0.07))
        active_rows = max(2, int(env * rows))
        for r in range(rows):
            from_bottom = rows - 1 - r
            x = px0 + c * step
            y = py0 + r * step
            if from_bottom < active_rows:
                ratio = from_bottom / max(1, active_rows)
                if ratio > 0.72:
                    col = t["accent_bright"]
                elif ratio > 0.35:
                    col = t["accent"]
                else:
                    col = t["accent_mid"]
                thr = (BAYER4[r & 3][c & 3] + 0.5) / 16.0
                if (0.95 - ratio * 0.35) >= thr * 0.7:
                    els.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="3.8" height="3.8" rx="0.6" fill="{col}" opacity="{0.45 + 0.5 * ratio:.2f}"/>')
            else:
                if (r % 2 == 0) and (c % 2 == 0):
                    els.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="2" height="2" fill="{t["dot_idle"]}"/>')

    # Clean floating telemetry callout
    els.append(f'<rect x="16" y="{y0 + 96}" width="392" height="1" fill="{t["border_soft"]}"/>')
    els.append(f'<text x="16" y="{y0 + 106}" font-family="{FONT_MONO}" font-size="9" fill="{t["green"]}">● 138/138 tests passing (0.13s)</text>')
    els.append(f'<text x="408" y="{y0 + 106}" text-anchor="end" font-family="{FONT_MONO}" font-size="9" fill="{t["dim"]}">0 cloud APIs · stdlib only</text>')
    return "".join(els)


def vis_orchestra(mode: str) -> str:
    """Minimalist Swiss architectural DAG: Events -> Router -> Isolated Workers -> Durable State."""
    t = THEMES[mode]
    y0 = 30
    els = [
        f'<text x="16" y="{y0 + 18}" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}">EVENT INGESTION → DETERMINISTIC ROUTER → ISOLATED WORKERS</text>',
    ]
    # Background subtle dot grid
    for gx in range(20, 410, 12):
        for gy in range(y0 + 28, y0 + 106, 12):
            els.append(f'<rect x="{gx}" y="{gy}" width="1.4" height="1.4" fill="{t["dot_idle"]}"/>')

    mid_y = y0 + 66
    # Connecting hairline paths
    els.append(f'<line x1="92" y1="{mid_y}" x2="154" y2="{mid_y}" stroke="{t["accent"]}" stroke-width="1.2" stroke-dasharray="3,2"/>')
    for wy in (y0 + 40, mid_y, y0 + 92):
        els.append(f'<path d="M 234 {mid_y} C 260 {mid_y}, 260 {wy}, 288 {wy}" fill="none" stroke="{t["accent"]}" stroke-width="1.2" opacity="0.8"/>')
        els.append(f'<circle cx="288" cy="{wy}" r="2.2" fill="{t["accent_bright"]}"/>')

    # Node 1: Events
    els.append(f'<rect x="18" y="{mid_y - 16}" width="74" height="32" rx="4" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>')
    els.append(f'<text x="55" y="{mid_y + 3.5}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" fill="{t["text_body"]}">EVENTS</text>')

    # Node 2: Central Router (highlighted)
    els.append(f'<rect x="154" y="{mid_y - 20}" width="80" height="40" rx="4" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="1.2"/>')
    els.append(f'<text x="194" y="{mid_y - 2}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="600" fill="{t["accent"]}">ROUTER</text>')
    els.append(f'<text x="194" y="{mid_y + 11}" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.5" fill="{t["dim"]}">filter + state</text>')

    # Nodes 3: 3 Isolated Worker Lanes
    workers = [
        (y0 + 40, "worker-01 · task", t["accent"]),
        (mid_y, "worker-02 · tool", t["accent_glow"]),
        (y0 + 92, "worker-03 · eval", t["green"]),
    ]
    for wy, wlabel, wcol in workers:
        els.append(f'<rect x="288" y="{wy - 11}" width="118" height="22" rx="3.5" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>')
        els.append(f'<circle cx="298" cy="{wy}" r="2.5" fill="{wcol}"/>')
        els.append(f'<text x="307" y="{wy + 3.5}" font-family="{FONT_MONO}" font-size="9.2" fill="{t["text_body"]}">{wlabel}</text>')

    return "".join(els)


def vis_ai_explainer(mode: str) -> str:
    """Dithered autoregressive LLM inference pipeline + next-token probability bars."""
    t = THEMES[mode]
    y0 = 30
    els = [
        f'<text x="16" y="{y0 + 18}" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}">AUTOREGRESSIVE INFERENCE · NEXT-TOKEN DISTRIBUTION</text>',
    ]
    # Mini pipeline pills along top
    stages = [("TOKENIZE", 16, 68), ("EMBED", 96, 54), ("ATTEND", 162, 60), ("SOFTMAX", 234, 66), ("SAMPLE", 312, 60)]
    sy = y0 + 28
    for idx, (lbl, sx, sw) in enumerate(stages):
        is_hi = idx in (2, 3)
        els.append(
            f'<rect x="{sx}" y="{sy}" width="{sw}" height="18" rx="3" fill="{t["bg"]}" stroke="{t["accent"] if is_hi else t["border"]}" stroke-width="1"/>'
        )
        els.append(
            f'<text x="{sx + sw / 2:.1f}" y="{sy + 12}" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.5" font-weight="{"600" if is_hi else "400"}" fill="{t["accent"] if is_hi else t["muted"]}">{lbl}</text>'
        )
        if idx < len(stages) - 1:
            nx = stages[idx + 1][1]
            els.append(f'<line x1="{sx + sw + 2}" y1="{sy + 9}" x2="{nx - 2}" y2="{sy + 9}" stroke="{t["dim"]}" stroke-width="1"/>')

    # Dithered top-k token probability bars below
    tokens = [
        ('"deterministic"', 0.64, 210, t["accent"], True),
        ('"bounded"', 0.21, 92, t["accent_mid"], False),
        ('"verifiable"', 0.10, 48, t["dim"], False),
    ]
    for i, (tok, prob, bw, col, is_top) in enumerate(tokens):
        ry = y0 + 56 + i * 17
        els.append(
            f'<text x="16" y="{ry + 9}" font-family="{FONT_MONO}" font-size="9" font-weight="{"600" if is_top else "400"}" fill="{t["text"] if is_top else t["muted"]}">{tok}</text>'
        )
        els.append(dither_bar_block(122, ry + 1, bw, 10, col, density=0.95 if is_top else 0.65, step=3.6))
        els.append(
            f'<text x="{122 + bw + 8}" y="{ry + 9}" font-family="{FONT_MONO}" font-size="9" fill="{t["accent"] if is_top else t["dim"]}">p = {prob:.2f}</text>'
        )

    return "".join(els)


def render_index(mode: str) -> str:
    """Sleek Swiss-grid hairline index table (Sequela02-inspired)."""
    t = THEMES[mode]
    W = 860
    rows = [
        ("UXRay", "System-wide Android AccessibilityService HUD flagging manipulative UI dark patterns", "Kotlin", "#A97BFF", "Sep 2026"),
        ("JevPhishGuard", "On-device SMS phishing classifier applying local OTP masking prior to inference", "Kotlin", "#A97BFF", "Sep 2026"),
        ("jobbie", "Privacy-first local CLI & agent skill for résumé onboarding and keyword-gap checks", "JavaScript", "#f1e05a", "Nov 2026"),
        ("inbox-triage", "Policy-constrained SaaS support triage agent built with Google ADK (10/10 evals)", "Python", "#3572A5", "Sep 2026"),
        ("AvatarX", "Real-time on-device body tracking and digital identity via MediaPipe & ML Kit", "Kotlin", "#A97BFF", "Jun 2026"),
        ("writing", "Architecture Behind AI Agents · The Secret Life of a Web Page (8-part browser series)", "Hashnode", t["accent"], "2026"),
    ]
    HDR_H = 30
    ROW_H = 32
    H = HDR_H + len(rows) * ROW_H

    els = [
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="{t["bg"]}"/>',
        f'<rect x="0" y="0" width="{W}" height="{HDR_H}" fill="{t["surface"]}"/>',
        f'<text x="18" y="19" font-family="{FONT_MONO}" font-size="10" font-weight="600" fill="{t["muted"]}" letter-spacing="0.09em">INDEX · ADDITIONAL SYSTEMS &amp; WRITING</text>',
        f'<text x="{W - 18}" y="19" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" fill="{t["dim"]}">HYPERZOD · EX-LETTRBLACK · AI MOBILE HACKATHON 2026</text>',
        f'<line x1="0" y1="{HDR_H}.5" x2="{W}" y2="{HDR_H}.5" stroke="{t["border"]}" stroke-width="1"/>',
    ]

    for i, (name, desc, lang, lcol, date_lbl) in enumerate(rows):
        ry = HDR_H + i * ROW_H
        if i > 0:
            els.append(f'<line x1="0" y1="{ry}.5" x2="{W}" y2="{ry}.5" stroke="{t["border_soft"]}" stroke-width="1"/>')
        ty = ry + 20
        els.append(f'<text x="18" y="{ty}" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t["text"]}">{esc(name)}</text>')
        els.append(f'<text x="148" y="{ty}" font-family="{FONT_SANS}" font-size="11.5" fill="{t["muted"]}">{esc(desc)}</text>')
        els.append(f'<circle cx="688" cy="{ty - 3.5}" r="3.2" fill="{lcol}"/>')
        els.append(f'<text x="698" y="{ty}" font-family="{FONT_MONO}" font-size="10.5" fill="{t["text_body"]}">{esc(lang)}</text>')
        els.append(f'<text x="{W - 18}" y="{ty}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{t["dim"]}">{esc(date_lbl)}</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Additional systems and writing index">
  <defs>
    <clipPath id="idxClip"><rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6"/></clipPath>
  </defs>
  <g clip-path="url(#idxClip)">
    {"".join(els)}
  </g>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="none" stroke="{t["border"]}" stroke-width="1"/>
</svg>'''


def render_pill_button(label: str, icon: str, mode: str, width: int = 160) -> str:
    """Crisp dark/light architectural hairline pill button (screen-gd / Sequela02 style)."""
    t = THEMES[mode]
    H = 34
    icon_svg = ""
    if icon == "globe":
        icon_svg = f'<circle cx="19" cy="17" r="5.5" fill="none" stroke="{t["muted"]}" stroke-width="1.2"/><ellipse cx="19" cy="17" rx="2.6" ry="5.5" fill="none" stroke="{t["muted"]}" stroke-width="1.1"/><line x1="13.5" y1="17" x2="24.5" y2="17" stroke="{t["muted"]}" stroke-width="1.1"/>'
    elif icon == "book":
        icon_svg = f'<path d="M14.5 12.5h4.5a2 2 0 0 1 2 2v7.5a1.5 1.5 0 0 0-1.5-1.5h-5v-8zm9.5 0h-4.5a2 2 0 0 0-2 2v7.5a1.5 1.5 0 0 1 1.5-1.5h5v-8z" fill="none" stroke="{t["muted"]}" stroke-width="1.2" stroke-linejoin="round"/>'
    elif icon == "in":
        icon_svg = f'<rect x="13.5" y="11.5" width="11" height="11" rx="2" fill="none" stroke="{t["muted"]}" stroke-width="1.2"/><text x="19" y="20" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.5" font-weight="700" fill="{t["muted"]}">in</text>'
    elif icon == "x":
        icon_svg = f'<path d="M14.5 12.5l9 9M23.5 12.5l-9 9" stroke="{t["muted"]}" stroke-width="1.4" stroke-linecap="round"/>'
    elif icon == "mail":
        icon_svg = f'<rect x="13" y="12.5" width="12" height="9" rx="1.5" fill="none" stroke="{t["muted"]}" stroke-width="1.2"/><path d="M13.5 13.5l5.5 4 5.5-4" fill="none" stroke="{t["muted"]}" stroke-width="1.2"/>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{H}" viewBox="0 0 {width} {H}" role="img" aria-label="{esc(label)}">
  <rect x="0.5" y="0.5" width="{width - 1}" height="{H - 1}" rx="5" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>
  {icon_svg}
  <text x="33" y="20.5" font-family="{FONT_MONO}" font-size="11" fill="{t["text_body"]}">{esc(label)}</text>
  <text x="{width - 13}" y="20.5" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t["dim"]}">↗</text>
</svg>'''


def main() -> None:
    data = fetch_github_data()
    print(
        f"Fetched telemetry: repos={data['repos']}, contrib={data['total_contributions']}, "
        f"streak={data['streak']}d, days={len(data['days'])}"
    )

    for mode in ("dark", "light"):
        (OUT_DIR / f"hero-{mode}.svg").write_text(render_hero(data, mode), encoding="utf-8")

        (OUT_DIR / f"card-ratchet-{mode}.svg").write_text(
            render_card_shell(
                mode,
                "01",
                "ratchet",
                "benchmark · 150 trials",
                vis_ratchet(mode),
                "ratchet",
                "Controlled agent-safety benchmark isolating harness",
                "constraints vs. prompt rules across 10 sealed scenarios.",
                [("LANGUAGE", "Python"), ("TRIALS", "150"), ("FAIL RATE", "17% → 0%")],
            ),
            encoding="utf-8",
        )

        (OUT_DIR / f"card-miniseek-{mode}.svg").write_text(
            render_card_shell(
                mode,
                "02",
                "Miniseek",
                "edge agent lab",
                vis_miniseek(mode),
                "Miniseek",
                "Local-first deterministic AI agent laboratory for Apple",
                "Silicon (M1 8 GB) built purely on Python stdlib.",
                [("LANGUAGE", "Python"), ("TESTS", "138 pass"), ("DEPS", "0 (stdlib)")],
            ),
            encoding="utf-8",
        )

        (OUT_DIR / f"card-orchestra-{mode}.svg").write_text(
            render_card_shell(
                mode,
                "03",
                "orchestra",
                "agent runtime",
                vis_orchestra(mode),
                "orchestra",
                "Event-driven multi-agent orchestration engine with",
                "centralized routing, isolated execution & durable state.",
                [("LANGUAGE", "TypeScript"), ("MODEL", "Event-Driven"), ("STATE", "Durable")],
            ),
            encoding="utf-8",
        )

        (OUT_DIR / f"card-ai-explainer-{mode}.svg").write_text(
            render_card_shell(
                mode,
                "04",
                "ai-explainer",
                "visual ml · interactive",
                vis_ai_explainer(mode),
                "ai-explainer",
                "Interactive scroll-driven visual explainer tracing how",
                "an autoregressive LLM generates one answer end-to-end.",
                [("LANGUAGE", "JavaScript"), ("FORMAT", "Interactive"), ("TOPIC", "LLM Internals")],
            ),
            encoding="utf-8",
        )

        (OUT_DIR / f"index-{mode}.svg").write_text(render_index(mode), encoding="utf-8")

        pills = [
            ("website", "mohdzohaib.com", "globe", 162),
            ("writing", "hashnode", "book", 122),
            ("linkedin", "linkedin", "in", 118),
            ("x", "@zohaib_kt", "x", 126),
            ("email", "email", "mail", 104),
        ]
        for slug, label, icon, w in pills:
            (OUT_DIR / f"btn-{slug}-{mode}.svg").write_text(
                render_pill_button(label, icon, mode, width=w),
                encoding="utf-8",
            )

    print(f"Wrote {len(list(OUT_DIR.glob('*.svg')))} SVGs to {OUT_DIR}")


if __name__ == "__main__":
    main()
