#!/usr/bin/env python3
"""
Fetches verified AI, Machine Learning, LLM, and Data Science jobs worldwide
from Karier.co API and updates README.md.
Uses only Python 3 standard library (no external dependencies).
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

API_URL = "https://api.karier.co/v1/jobs/search"
QUERIES = [
    "machine learning",
    "ai engineer",
    "llm",
    "data scientist",
    "artificial intelligence",
]

CURRENCY_SYMBOLS = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "CAD": "CA$",
    "AUD": "A$",
    "SGD": "S$",
    "INR": "₹",
    "JPY": "¥",
    "CHF": "CHF ",
    "IDR": "Rp",
}

MAX_JOBS = 100


def country_flag(cc: str) -> str:
    cc = cc.strip().upper()
    if len(cc) != 2 or not cc.isalpha():
        return "🌍"
    return "".join(chr(0x1F1E6 + ord(ch) - ord("A")) for ch in cc)


def fetch_jobs(query: str, limit: int = 50) -> list[dict[str, Any]]:
    params = urllib.parse.urlencode({"q": query, "limit": str(limit)})
    req = urllib.request.Request(
        f"{API_URL}?{params}",
        headers={
            "User-Agent": "karierco-ai-ml-jobs-bot/1.0 (+https://github.com/karierco/ai-ml-jobs)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload.get("data", {}).get("hits", [])


def escape_html(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("\n", " ")
        .replace("\r", " ")
        .strip()
    )


def format_salary(job: dict[str, Any]) -> str:
    s_min = job.get("salary_min")
    s_max = job.get("salary_max")
    currency = (job.get("salary_currency") or "").upper()
    period = (job.get("salary_period") or "").lower()

    if not s_min and not s_max:
        return "—"

    def fmt_num(val: float | int) -> str:
        val = float(val)
        if val >= 1_000_000:
            return f"{val / 1_000_000:.1f}M"
        if val >= 1000:
            return f"{val / 1000:.0f}k" if val % 1000 == 0 else f"{val / 1000:.1f}k"
        return f"{val:.0f}"

    sym = CURRENCY_SYMBOLS.get(currency, f"{currency} " if currency else "")
    if s_min and s_max and s_min != s_max:
        rng = f"{sym}{fmt_num(s_min)}–{fmt_num(s_max)}"
    else:
        rng = f"{sym}{fmt_num(s_min or s_max)}"

    suffix = ""
    if period in ("year", "yearly", "annual"):
        suffix = "/yr"
    elif period in ("month", "monthly"):
        suffix = "/mo"
    elif period in ("hour", "hourly"):
        suffix = "/hr"

    return f"{rng}{suffix}".strip()


def format_location(job: dict[str, Any]) -> str:
    countries = job.get("countries") or []
    mode = (job.get("work_mode") or "").lower()
    if not countries:
        base = "🌍 Global"
    else:
        cc = countries[0].upper()
        base = f"{country_flag(cc)}&nbsp;{cc}"
    if mode == "remote":
        return f"{base}&nbsp;·&nbsp;Remote"
    if mode == "hybrid":
        return f"{base}&nbsp;·&nbsp;Hybrid"
    return base


def job_url(job: dict[str, Any]) -> str:
    countries = job.get("countries") or []
    cc = countries[0].lower() if countries else "global"
    slug = job["public_slug"]
    return f"https://karier.co/{cc}/job/{slug}"


def format_age(iso_str: str | None) -> str:
    if not iso_str:
        return "—"
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - dt
        days = max(0, delta.days)
        if days == 0:
            return "Today"
        return f"{days}d"
    except ValueError:
        return "—"


def build_readme(jobs: list[dict[str, Any]]) -> str:
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    badge_date = urllib.parse.quote(now_str.replace("-", "--"))
    count = len(jobs)
    unique_countries = sorted({(j.get("countries") or ["global"])[0].upper() for j in jobs})
    country_count = len([c for c in unique_countries if c != "GLOBAL"])

    rows: list[str] = []
    for job in jobs:
        company = escape_html(job.get("company") or "Confidential")
        title = escape_html(job.get("title", ""))
        loc = format_location(job)
        salary = escape_html(format_salary(job))
        age = format_age(job.get("posted_at"))
        url = job_url(job)
        rows.append(
            "    <tr>\n"
            f"      <td><strong>{company}</strong></td>\n"
            f"      <td><a href=\"{url}\">{title}</a></td>\n"
            f"      <td align=\"center\">{loc}</td>\n"
            f"      <td align=\"right\"><code>{salary}</code></td>\n"
            f"      <td align=\"center\">{age}</td>\n"
            f"      <td align=\"center\"><a href=\"{url}\"><img src=\"https://img.shields.io/badge/Apply-0066FF?style=flat-square\" alt=\"Apply\" /></a></td>\n"
            "    </tr>"
        )

    table_html = "\n".join(
        [
            "<table>",
            "  <thead>",
            "    <tr>",
            "      <th align=\"left\">Company</th>",
            "      <th align=\"left\">Role</th>",
            "      <th align=\"center\">Location</th>",
            "      <th align=\"right\">Salary</th>",
            "      <th align=\"center\">Age</th>",
            "      <th align=\"center\">Apply</th>",
            "    </tr>",
            "  </thead>",
            "  <tbody>",
            *rows,
            "  </tbody>",
            "</table>",
        ]
    )

    return f"""<div align="center">

<a href="https://karier.co">
  <img src="https://karier.co/karier-logo.png" alt="Karier.co" height="44" />
</a>

# 🤖 AI & Machine Learning Jobs

**A daily auto-updated directory of verified AI, Machine Learning, LLM, MLOps, and Data Science roles from companies hiring worldwide.**

[![Last Updated](https://img.shields.io/badge/Updated-{badge_date}-0066FF?style=flat-square)](https://karier.co/jobs)
[![Active Roles](https://img.shields.io/badge/Active%20Roles-{count}-10B981?style=flat-square)](https://karier.co/jobs)
[![Countries](https://img.shields.io/badge/Countries-{country_count}%2B-6366F1?style=flat-square)](https://karier.co/jobs)
[![Powered by Karier.co](https://img.shields.io/badge/Powered%20by-Karier.co-111827?style=flat-square)](https://karier.co)

<p>
  <a href="#-latest-ai--ml-roles-{count}"><strong>Jump to Job List ↓</strong></a> ·
  <a href="https://karier.co/jobs"><strong>Search All Global Jobs →</strong></a>
</p>

</div>

---

## 💡 About This Repository

This repository curates **fresh, verified AI & Machine Learning roles** worldwide — updated automatically every day by **[Karier.co](https://karier.co)**.

- **What's Included:** Machine Learning Engineers, AI Engineers, LLM & Generative AI Specialists, Research Scientists, Data Scientists, MLOps, and Computer Vision / NLP roles.
- **Global Coverage:** Active roles across **{country_count}+ countries** (remote, hybrid, and on-site).
- **Always Fresh:** Automatically refreshed daily at **07:00 UTC** via GitHub Actions so stale postings drop off.
- **Salary Transparency:** Displays verified salary ranges whenever disclosed by the employer.

### 🧭 How to Use This List
1. **Quick Filter:** Press `Ctrl+F` (or `Cmd+F` on Mac) to filter by specialty (`LLM`, `PyTorch`, `NLP`, `Remote`), company, or country code (`US`, `GB`, `DE`, `SG`, `IN`).
2. **Apply Directly:** Click any **Role** title or the blue **Apply** button to view full job details and application links on **[Karier.co](https://karier.co)**.
3. **Stay Updated:** **Star ⭐** or **Watch 👀** this repo to get fresh AI/ML roles in your GitHub feed every day.
4. **Looking for Remote-Only Tech Roles?** Check out our sister repo: **[karierco/remote-tech-jobs](https://github.com/karierco/remote-tech-jobs)**.

### 🔎 Browse by Major Market
🇺🇸 [United States](https://karier.co/us/jobs) · 🇬🇧 [United Kingdom](https://karier.co/gb/jobs) · 🇩🇪 [Germany](https://karier.co/de/jobs) · 🇸🇬 [Singapore](https://karier.co/sg/jobs) · 🇨🇦 [Canada](https://karier.co/ca/jobs) · 🇦🇺 [Australia](https://karier.co/au/jobs) · 🇮🇳 [India](https://karier.co/in/jobs) · 🇸🇦 [Saudi Arabia](https://karier.co/sa/jobs) · 🌍 [All Countries](https://karier.co/jobs)

---

## 📋 Latest AI & ML Roles ({count})

{table_html}

---

## ⚙️ How It Works

This repository is 100% automated using GitHub Actions ([`.github/workflows/update.yml`](.github/workflows/update.yml)) and a zero-dependency Python script ([`scripts/update_jobs.py`](scripts/update_jobs.py)):
1. Every day at **07:00 UTC**, the workflow queries the live **Karier.co** job search index for active AI, ML, LLM, and Data Science roles worldwide.
2. It deduplicates listings, sorts by most recently posted, formats country flags, work modes, and salaries, and regenerates this `README.md`.
3. Changes are committed automatically so the directory stays fresh every day.

---

<div align="center">

**Maintained by [Karier.co](https://karier.co)** — Global Job Search Engine & Career Platform

[Explore All Jobs](https://karier.co/jobs) · [Remote Tech Jobs](https://github.com/karierco/remote-tech-jobs) · [GitHub Profile](https://github.com/karierco)

</div>
"""


def main() -> None:
    by_slug: dict[str, dict[str, Any]] = {}

    for query in QUERIES:
        for job in fetch_jobs(query=query, limit=50):
            slug = job.get("public_slug")
            if not slug or not job.get("title"):
                continue
            if slug not in by_slug:
                by_slug[slug] = job

    collected = sorted(
        by_slug.values(),
        key=lambda j: j.get("posted_at_ts") or 0,
        reverse=True,
    )[:MAX_JOBS]

    if not collected:
        raise RuntimeError("No AI/ML jobs returned from API; aborting update.")

    readme_path = Path(os.environ.get("README_PATH", "README.md"))
    readme_path.write_text(build_readme(collected), encoding="utf-8")
    print(f"Updated {readme_path} with {len(collected)} AI/ML jobs.")


if __name__ == "__main__":
    main()
