#!/usr/bin/env python3
"""Generate an animated, brain-shaped knowledge graph of the JRS stack as one SVG.

Pure standard library. Usage:
    python scripts/make_brain_graph.py                 # writes docs/jrs-knowledge-graph.svg
    python scripts/make_brain_graph.py --seed 11       # different random layout
"""
import argparse
import math
import random
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 960, 560
BG = "#070b17"
FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
SATELLITES = 9  # small unlabeled nodes per cluster

CLUSTERS = {
    "interface": ("Interface", "#9b8cff"),
    "api": ("API", "#4da3ff"),
    "parse": ("Resume parsing", "#ffd166"),
    "retrieval": ("Retrieval", "#ff9f43"),
    "ai": ("Embeddings", "#2ed8a3"),
    "graph": ("Knowledge graph", "#ff7eb6"),
    "data": ("Storage", "#ff5d6c"),
}

# id, label, cluster, x, y, radius, label position (t/b/l/r)
HUBS = [
    ("ui", "Next.js · React", "interface", 280, 190, 8, "t"),
    ("api", "FastAPI", "api", 340, 285, 8, "b"),
    ("parser", "Manual parser", "parse", 410, 168, 7, "t"),
    ("bm25", "BM25 · FTS5", "retrieval", 505, 138, 8, "t"),
    ("faiss", "FAISS", "retrieval", 585, 190, 8, "t"),
    ("rrf", "RRF fusion", "retrieval", 545, 250, 9, "b"),
    ("gate", "Eligibility gate", "retrieval", 470, 232, 6, "b"),
    ("rerank", "Explainable reranker", "retrieval", 625, 285, 7, "b"),
    ("st", "Sentence-Transformers", "ai", 690, 168, 8, "t"),
    ("nx", "NetworkX", "graph", 430, 292, 7, "b"),
    ("onto", "Skill ontology", "graph", 385, 235, 6, "b"),
    ("sqlite", "SQLite · 3 DBs", "data", 640, 390, 8, "b"),
    ("kaggle", "Kaggle 1.3M jobs", "data", 560, 325, 6, "b"),
]

EDGES = [
    ("ui", "api"), ("ui", "parser"), ("api", "parser"), ("api", "gate"),
    ("api", "nx"), ("parser", "onto"), ("parser", "bm25"), ("parser", "gate"),
    ("onto", "nx"), ("nx", "rrf"), ("bm25", "rrf"), ("faiss", "rrf"),
    ("st", "faiss"), ("rrf", "gate"), ("rrf", "rerank"), ("gate", "rerank"),
    ("sqlite", "rerank"), ("sqlite", "rrf"), ("sqlite", "kaggle"), ("kaggle", "nx"),
]

# Brain outline (side view, frontal lobe on the left), clockwise control points
CEREBRUM_CTRL = [
    (215, 255), (212, 215), (232, 170), (275, 128), (335, 98), (410, 82),
    (490, 76), (570, 82), (645, 100), (705, 135), (738, 185), (745, 240),
    (728, 290), (690, 322), (640, 335), (585, 330), (545, 342), (500, 362),
    (445, 372), (390, 366), (340, 350), (300, 330), (262, 312), (232, 288),
]
CB = (655, 372, 80, 40)  # cerebellum: centre x, centre y, radius x, radius y


def fx(v):
    return f"{v:.1f}"


def catmull_rom_closed(pts, n=14):
    out, m = [], len(pts)
    for i in range(m):
        p0, p1, p2, p3 = pts[(i - 1) % m], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * (2 * p1[a] + (-p0[a] + p2[a]) * t
                       + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t2
                       + (-p0[a] + 3 * p1[a] - 3 * p2[a] + p3[a]) * t3)
                for a in (0, 1)))
    return out


def inside(x, y, poly):
    c, j = False, len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def resample(poly, step):
    pts = poly + [poly[0]]
    out, carry = [], 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg == 0:
            continue
        d = step - carry
        while d <= seg:
            t = d / seg
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
            d += step
        carry = seg - (d - step)
    return out


CEREBRUM = catmull_rom_closed(CEREBRUM_CTRL)
CENTER = (sum(p[0] for p in CEREBRUM_CTRL) / len(CEREBRUM_CTRL),
          sum(p[1] for p in CEREBRUM_CTRL) / len(CEREBRUM_CTRL))


def in_brain(x, y):
    cx, cy, rx, ry = CB
    return inside(x, y, CEREBRUM) or ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1


def snap(x, y):
    for _ in range(60):
        if in_brain(x, y):
            break
        x += (CENTER[0] - x) * 0.04
        y += (CENTER[1] - y) * 0.04
    return x, y


def brain_dots(rng):
    cx, cy = CENTER
    outline = [(x + rng.uniform(-.8, .8), y + rng.uniform(-.8, .8))
               for x, y in resample(CEREBRUM, 4.6)]
    inner = []
    for s, step, amp, k, ph in [(0.82, 8, 5, 9, 0.0), (0.62, 9, 5, 7, 1.3), (0.42, 10, 4, 6, 2.1)]:
        contour = [(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in CEREBRUM]
        pts = resample(contour, step)
        for i, (x, y) in enumerate(pts):
            off = amp * math.sin(2 * math.pi * k * i / len(pts) + ph)
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy) or 1
            inner.append((x + dx / d * off, y + dy / d * off))
    scatter = []
    while len(scatter) < 260:
        x, y = rng.uniform(210, 748), rng.uniform(70, 380)
        if inside(x, y, CEREBRUM):
            scatter.append((x, y))

    ccx, ccy, rx, ry = CB

    def ellipse(sx, sy, a0, a1, step):
        n = max(2, int((a1 - a0) * max(sx, sy) / step))
        return [(ccx + sx * math.cos(a0 + (a1 - a0) * i / n),
                 ccy + sy * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

    cb = ellipse(rx, ry, 0, 2 * math.pi, 4.8)
    for k in (0.8, 0.6, 0.4):
        cb += ellipse(rx * k, ry * k, 0.05 * math.pi, 0.95 * math.pi, 7)
    stem = []
    for i in range(22):
        t = i / 21
        x, y, w = 518 + t * 30, 362 + t * 118, 13 * (1 - 0.45 * t)
        stem += [(x - w + rng.uniform(-.6, .6), y), (x + w + rng.uniform(-.6, .6), y)]
        if i % 3 == 0:
            stem.append((x + rng.uniform(-w * .6, w * .6), y))
    outside = lambda pts: [p for p in pts if not inside(p[0], p[1], CEREBRUM)]
    return {"outline": outline + outside(cb[:len(ellipse(rx, ry, 0, 2 * math.pi, 4.8))]) + outside(stem),
            "inner": inner + outside(cb[len(ellipse(rx, ry, 0, 2 * math.pi, 4.8)):]),
            "scatter": scatter}


def make_nodes(rng):
    nodes = {}
    for hid, label, cl, x, y, r, lp in HUBS:
        x, y = snap(x, y)
        nodes[hid] = dict(id=hid, label=label, cluster=cl, x=x, y=y, r=r, lp=lp, hub=True)
    k = 0
    for cl in CLUSTERS:
        hs = [n for n in nodes.values() if n["cluster"] == cl]
        mx, my = sum(n["x"] for n in hs) / len(hs), sum(n["y"] for n in hs) / len(hs)
        placed = tries = 0
        while placed < SATELLITES and tries < 600:
            tries += 1
            x, y = rng.gauss(mx, 36), rng.gauss(my, 30)
            if not in_brain(x, y):
                continue
            if any(math.hypot(x - n["x"], y - n["y"]) < 15 for n in nodes.values()):
                continue
            nodes[f"s{k}"] = dict(id=f"s{k}", label=None, cluster=cl, x=x, y=y,
                                  r=rng.uniform(2.2, 3.6), lp="b", hub=False)
            k += 1
            placed += 1
    return nodes


def make_edges(rng, nodes):
    edges = {}

    def add(a, b, strong):
        edges.setdefault(frozenset((a, b)), (a, b, strong))

    def dist(a, b):
        return math.hypot(nodes[a]["x"] - nodes[b]["x"], nodes[a]["y"] - nodes[b]["y"])

    for a, b in EDGES:
        add(a, b, True)
    for i, n in nodes.items():
        if n["hub"]:
            continue
        same = sorted((o for o in nodes if o != i and nodes[o]["cluster"] == n["cluster"]),
                      key=lambda o: dist(i, o))
        add(i, same[0], False)
        if len(same) > 1 and rng.random() < 0.55:
            add(i, same[1], False)
        other = sorted((o for o in nodes if nodes[o]["cluster"] != n["cluster"]),
                       key=lambda o: dist(i, o))
        if other and dist(i, other[0]) < 95 and rng.random() < 0.35:
            add(i, other[0], False)
    return list(edges.values())


def curve(a, b, bend):
    mx, my = (a["x"] + b["x"]) / 2, (a["y"] + b["y"]) / 2
    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
    length = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / length * bend * length, my + dx / length * bend * length
    return f"M{fx(a['x'])} {fx(a['y'])}Q{fx(cx)} {fx(cy)} {fx(b['x'])} {fx(b['y'])}"


def dots(pts):
    return "".join(f"M{fx(x)} {fx(y)}h.01" for x, y in pts)


def build(seed):
    rng = random.Random(seed)
    layers = brain_dots(rng)
    nodes = make_nodes(rng)
    edges = make_edges(rng, nodes)
    color = lambda i: CLUSTERS[nodes[i]["cluster"]][1]

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-labelledby="t d">',
         '<title id="t">JRS knowledge graph</title>',
         '<desc id="d">A brain-shaped knowledge graph of the JRS job recommendation stack: '
         'interface, API, resume parsing, retrieval, embeddings, skill graph and storage.</desc>',
         '<defs><radialGradient id="bg" cx="50%" cy="48%" r="70%">'
         '<stop offset="0" stop-color="#0e1630"/><stop offset="1" stop-color="#060914"/></radialGradient>']
    for cl, (_, col) in CLUSTERS.items():
        p.append(f'<radialGradient id="glow-{cl}"><stop offset="0" stop-color="{col}" stop-opacity=".55"/>'
                 f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
    p.append('</defs>')
    p.append(f'<rect width="{W}" height="{H}" rx="16" fill="url(#bg)"/>')
    p.append(f'<g font-family="{FONT}">')
    p.append('<text x="40" y="46" font-size="20" font-weight="600" fill="#f1f4ff">'
             'JRS · Knowledge Graph</text>')
    p.append('<text x="40" y="68" font-size="12" fill="#8b96bd">'
             'BM25 · FAISS · skill graph · RRF fusion · 100% local</text>')
    p.append('</g>')

    # brain structure
    p.append(f'<path d="{dots(layers["scatter"])}" stroke="#7f8bb5" stroke-width="1.2" '
             f'stroke-linecap="round" fill="none" opacity=".35">'
             '<animate attributeName="opacity" values=".25;.5;.25" dur="5s" repeatCount="indefinite"/></path>')
    p.append(f'<path d="{dots(layers["inner"])}" stroke="#8f9bc4" stroke-width="1.5" '
             f'stroke-linecap="round" fill="none" opacity=".55"/>')
    p.append(f'<path d="{dots(layers["outline"])}" stroke="#c9d2ee" stroke-width="1.9" '
             f'stroke-linecap="round" fill="none" opacity=".85"/>')

    # links
    strong_paths = []
    p.append('<g fill="none" stroke-width=".6" opacity=".32" stroke-linecap="round">')
    for a, b, strong in edges:
        if not strong:
            p.append(f'<path d="{curve(nodes[a], nodes[b], rng.uniform(-.18, .18))}" stroke="{color(a)}"/>')
    p.append('</g>')
    p.append('<g fill="none" stroke-width="1" opacity=".6" stroke-linecap="round">')
    for a, b, strong in edges:
        if strong:
            d = curve(nodes[a], nodes[b], rng.uniform(-.14, .14))
            strong_paths.append((d, color(a)))
            p.append(f'<path d="{d}" stroke="{color(a)}"/>')
    p.append('</g>')

    # firing pulses travelling along the main links
    for d, col in strong_paths:
        dur, begin = rng.uniform(3, 6), rng.uniform(0, 5)
        p.append(f'<circle r="2.1" fill="{col}" opacity="0">'
                 f'<animateMotion path="{d}" dur="{fx(dur)}s" begin="{fx(begin)}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.15;.85;1" '
                 f'dur="{fx(dur)}s" begin="{fx(begin)}s" repeatCount="indefinite"/></circle>')

    # glows, cores, labels
    for n in nodes.values():
        g = n["r"] * (5 if n["hub"] else 4)
        pulse = ""
        if n["hub"] or rng.random() < 0.5:
            pulse = (f'<animate attributeName="r" values="{fx(g)};{fx(g * 1.3)};{fx(g)}" '
                     f'dur="{fx(rng.uniform(2.6, 5))}s" begin="{fx(rng.uniform(0, 4))}s" '
                     f'repeatCount="indefinite"/>')
        p.append(f'<circle cx="{fx(n["x"])}" cy="{fx(n["y"])}" r="{fx(g)}" '
                 f'fill="url(#glow-{n["cluster"]})">{pulse}</circle>')
    for n in nodes.values():
        ring = ' stroke="#ffffff" stroke-opacity=".7" stroke-width=".8"' if n["hub"] else ""
        p.append(f'<circle cx="{fx(n["x"])}" cy="{fx(n["y"])}" r="{fx(n["r"])}" '
                 f'fill="{color(n["id"])}"{ring}/>')
    p.append(f'<g font-family="{FONT}" font-size="11" font-weight="500" fill="#e8ecff" '
             f'stroke="{BG}" stroke-width="3" stroke-linejoin="round" paint-order="stroke">')
    for n in nodes.values():
        if not n["label"]:
            continue
        x, y, r, lp = n["x"], n["y"], n["r"], n["lp"]
        tx, ty, anchor = {"t": (x, y - r - 6, "middle"), "b": (x, y + r + 15, "middle"),
                          "l": (x - r - 7, y + 4, "end"), "r": (x + r + 7, y + 4, "start")}[lp]
        p.append(f'<text x="{fx(tx)}" y="{fx(ty)}" text-anchor="{anchor}">{escape(n["label"])}</text>')
    p.append('</g>')

    # legend
    widths = [14 + len(name) * 6.3 for name, _ in CLUSTERS.values()]
    x = (W - (sum(widths) + 26 * (len(widths) - 1))) / 2
    p.append(f'<g font-family="{FONT}" font-size="12" fill="#aab4d4">')
    for (name, col), w in zip(CLUSTERS.values(), widths):
        p.append(f'<circle cx="{fx(x + 5)}" cy="528" r="5" fill="{col}"/>'
                 f'<text x="{fx(x + 16)}" y="532">{escape(name)}</text>')
        x += w + 26
    p.append('</g>')
    p.append('</svg>')
    return "\n".join(p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--out", default="docs/jrs-knowledge-graph.svg")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(args.seed), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()

<div align="center">

# JRS — Job Recommendation System

**BM25 Retrieval · FAISS Vector Search · Sentence Transformers · 
Knowledge Graph · NetworkX · SQLite FTS5 · RRF Fusion · 
Skill Ontology · Explainable Reranking · Local AI · Zero Cloud APIs**

<!-- Frontend -->
[![Next.js](https://img.shields.io/badge/Next.js-15-black?logo=nextdotjs)](https://nextjs.org)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev)

<!-- Backend -->
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python)](https://python.org)

<!-- Databases & Search -->
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite)](https://sqlite.org)
[![FTS5](https://img.shields.io/badge/SQLite-FTS5-003B57)](https://sqlite.org/fts5.html)
[![FAISS](https://img.shields.io/badge/FAISS-Vector_Search-5C2D91)](https://github.com/facebookresearch/faiss)
[![BM25](https://img.shields.io/badge/BM25-Lexical_Retrieval-orange)](https://en.wikipedia.org/wiki/Okapi_BM25)

<!-- AI & Knowledge Graph -->
[![Sentence Transformers](https://img.shields.io/badge/Sentence--Transformers-Embeddings-00A67E)](https://sbert.net)
[![Hugging Face](https://img.shields.io/badge/Hugging_Face-Models-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co)
[![NetworkX](https://img.shields.io/badge/NetworkX-Knowledge_Graph-3776AB)](https://networkx.org)

<!-- Processing & Data -->
[![PyPDF](https://img.shields.io/badge/PyPDF-PDF_Processing-red)](https://pypdf.readthedocs.io)
[![python-docx](https://img.shields.io/badge/python--docx-DOCX_Processing-185ABD)](https://python-docx.readthedocs.io)
[![Kaggle](https://img.shields.io/badge/Kaggle-Dataset_Integration-20BEFF?logo=kaggle)](https://www.kaggle.com)

</div>
**BM25 Retrieval · FAISS Embeddings · Knowledge Graph · 3-DB Storage · Zero Cloud APIs**

</div>

> Everything runs locally using **FastAPI** + **Next.js (React)**. JRS matches fresh resumes against
> 1.3M+ Kaggle LinkedIn job descriptions without sending candidate data to a cloud service.


<div align="center">

 
  <br />

  <img src="./Screenshot%202026-11-29%20214324.png" alt="JRS Hero Preview 1" width="85%" />

  <br /><br />

  <img src="./Screenshot%202026-11-29%20214346.png" alt="JRS Hero Preview 2" width="85%" />

</div>


## Architecture

| Layer | Local Component | Scale & Role |
| :--- | :--- | :--- |
| **Frontend UI (Local)** | `Next.js 15` + `React 19` (`frontend/`) | Runs on `http://127.0.0.1:3000`; PDF/DOCX/TXT upload, editable parsed-profile confirmation, 3-DB storage receipt, per-channel latency telemetry, explainable match cards, and JSON export |
| **Backend API (Local)** | `FastAPI` (`api/main.py`) | Runs on `http://127.0.0.1:8000`; multipart resume upload, inline profile edits, 3-channel recall, deterministic rules gate, and 6-score cold-start reranker |
| **Manual Parser (Zero LLM)** | `src/manual_parser.py` (`pypdf`, `python-docx`, regex + taxonomy) | Extracts roles, experience years, work auth, certifications, canonical skills, and evidence spans locally |
| **DB 1 — Structured JSON + Graph Index** | `SQLite` WAL mode (`jobs`, `job_skills`, `resumes`, `resume_skills`) | Typed JSON + indexed `job_skills` inverted table for fast 1M+ graph lookups without Python loops |
| **DB 2 — Token / BM25 DB** | `SQLite FTS5` (`porter unicode61`, native `bm25()`) + open-source tokenizer (`src/tokenizer.py`) | Disk-backed BM25 over 1.3M+ jobs without `rank-bm25` RAM blowup |
| **DB 3 — Context Embeddings DB** | `sentence-transformers/all-MiniLM-L6-v2` (384-dim) + `FAISS` (`IndexFlatIP` <50k, `IndexIVFPQ` >=50k) | Semantic context retrieval saved to `artifacts/faiss_store/` |
| **Skill Knowledge Graph** | `NetworkX` (`src/taxonomy_graph.py`, `data/skill_ontology.json` + optional ESCO CSV) | Synonym normalization + 1–2 hop weighted transferability expansion |

### Retrieval & eligibility contract

1. **BM25 (FTS5)** — token DB recall over `jobs_fts`.
2. **FAISS context search** — dense `all-MiniLM-L6-v2` recall over the job embedding index.
3. **NetworkX → SQLite** — candidate skills are expanded through transferable edges, then looked up
   in the indexed `job_skills` table.
4. **RRF fusion** — the three ranked lists are fused; only the top ~100 jobs are hydrated from SQLite.
5. **Hard eligibility gate** — `Eligibility (E = 0) → MatchScore = 0.0` (`Ineligible`). Ineligible jobs
   are always sorted below eligible jobs and can never outrank them.

## Quick Start (100% Local)

### 1. Install Python & Node dependencies

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

cd frontend
npm install
cd ..
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cd frontend
npm install
cd ..
```

> The first run of `sentence-transformers` downloads the open-source
> `all-MiniLM-L6-v2` weights into the local Hugging Face cache. After that, the whole stack runs
> offline. No resume or job data ever leaves the machine.

### 2. Ingest the Kaggle 1.3M LinkedIn Jobs & Skills (2024) Dataset

Out of the box the platform auto-seeds with 150 sample jobs so you can test immediately. To ingest
the real Kaggle dataset (`asaniczka/1-3m-linkedin-jobs-and-skills-2024`) via `kagglehub`:

```bash
# Fast first local test (5,000 real LinkedIn jobs)
python scripts/ingest_kaggle_linkedin.py --limit 5000

# Medium scale test (100,000 jobs — triggers compressed FAISS IndexIVFPQ)
python scripts/ingest_kaggle_linkedin.py --limit 100000

# Full 1.3M dataset (streaming low-RAM join across all 3 CSVs)
python scripts/ingest_kaggle_linkedin.py --limit 0
```

If the three CSVs are already on disk, pass `--data-dir /path/to/kaggle/folder` to skip the download.
The importer streams `linkedin_job_postings.csv`, `job_skills.csv`, and `job_summary.csv` through a
disk-backed SQLite staging table, then batch-writes all 3 job DBs. The FAISS index is checkpointed
periodically and migrated from `IndexFlatIP` to `IndexIVFPQ` automatically when it crosses 50,000 jobs.

### 3. Launch Backend + Local Next.js UI

- **Windows:** `run_local.bat`
- **macOS / Linux:** `chmod +x run_local.sh && ./run_local.sh`
- **Manual (two terminals):**

  ```bash
  # Terminal 1 — backend
  .\.venv\Scripts\Activate.ps1        # Windows

  uvicorn api.main:app --host 127.0.0.1 --port 8000

  # Terminal 2 — frontend
  cd frontend
  npm run dev
  ```

Open **http://127.0.0.1:3000** in your browser. FastAPI docs are at
**http://127.0.0.1:8000/docs**, and live 3-DB counts/backends are at
**http://127.0.0.1:8000/stats**.

### 4. Run Automated End-to-End Tests

```bash
python tests/test_end_to_end.py
```

The suite is hermetic (temporary SQLite + FAISS store), so it passes even after you have ingested the
real Kaggle dataset. It verifies:

- symmetric 3-DB job/resume counts,
- real `faiss`, `sentence-transformers`, and `networkx` backends (no fallback),
- DOCX and real PDF upload → parse → persist → 3-channel match,
- strict `E = 0` gating and eligible-first ordering,
- inline profile edits (skills / experience / work authorization) re-persisted to all 3 DBs,
- the streaming Kaggle 3-CSV importer.

## Using the UI

1. Upload a **PDF**, **DOCX**, or **TXT** resume (or paste text).
2. Review the parsed profile and the 3-DB storage receipt.
3. In **Confirm Parsed Profile (editable)**:
   - add/remove canonical skills,
   - fix total experience years,
   - correct work authorization, location, title, or education,
   - click **Confirm edits & re-run matching**. The corrected profile is upserted into
     `resumes`, `resumes_fts`, and `resumes.faiss`, then all three retrieval channels run again.
4. Inspect per-channel latency (`BM25`, `FAISS`, `Graph SQL`, `Rerank`), synonym/transferable matches,
   evidence spans, and `INELIGIBLE (E=0)` cards with a forced `0%` score.
5. Click **Export JSON** to download the complete candidate + matches payload.

## Useful API Endpoints

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Liveness + counts |
| `GET` | `/stats` | Counts for all 3 DBs + active backends |
| `POST` | `/recommend/upload` | Upload PDF/DOCX/TXT → parse → persist → match |
| `POST` | `/recommend/text` | Paste resume text → parse → persist → match |
| `GET` | `/recommend/profile` | Apply editable-profile corrections → re-persist → re-match |
| `GET` | `/recommend/candidate/{id}` | Re-match an already stored candidate |
| `GET` | `/resumes` | List stored resumes |
| `GET` | `/resume/{id}` | Full stored resume JSON |
| `GET` | `/graph/skills` | Canonical taxonomy nodes |
| `GET` | `/graph/skill/{id}` | Synonym + transferable-edge neighborhood |

## Local Data Layout

```text
artifacts/
  recruitment_3db.sqlite     # structured JSON + job_skills/resume_skills + FTS5 virtual tables
  faiss_store/
    jobs.faiss               # job vectors (FlatIP <50k, IVFPQ >=50k)
    job_id_map.json          # FAISS int id -> job_id
    resumes.faiss            # resume vectors
    resume_id_map.json       # FAISS int id -> candidate_id
```

Delete `artifacts/` to start from the 150-job seed again.

## Troubleshooting

- **`Cannot connect to local FastAPI backend`** — start `uvicorn api.main:app --host 127.0.0.1 --port 8000`.
- **Port already in use** — stop the old process or change the port in `run_local.bat` / `package.json`.
- **Slow first embedding call** — the model is loading/downloading once; subsequent calls are local.
- **Kaggle download issues** — download the dataset manually and use `--data-dir`.
- **FAISS index mode** — check `/stats` → `backends.vector_db`; it should show
  `faiss:IndexFlatIP` for small stores and `faiss:IndexIVFPQ` at 50k+ jobs.
