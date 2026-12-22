from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from src.config import settings  # noqa: E402
from src.manual_parser import ManualRecruitmentParser  # noqa: E402
from src.storage_3db import SymmetricThreeDBStore  # noqa: E402
from src.taxonomy_graph import SkillKnowledgeGraph  # noqa: E402
from src.tokenizer import tokenize  # noqa: E402

ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
RAW_CACHE = ROOT / "data" / "adzuna_raw"


def _strip_html(raw: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw or ""))
    return re.sub(r"\s+", " ", text).strip()


def _job_id(adzuna_id: Any) -> str:
    return "ADZ_" + hashlib.md5(str(adzuna_id).encode("utf-8")).hexdigest()[:12].upper()


def _map_seniority(title: str, contract: str) -> tuple[int, str]:
    text = f"{title} {contract}".lower()
    if any(k in text for k in ["director", "executive", "vp", "principal"]):
        return 5, "Principal / Director"
    if any(k in text for k in ["staff", "lead", "manager", "architect"]):
        return 4, "Staff / Lead"
    if any(k in text for k in ["senior", "sr.", "mid-senior"]):
        return 3, "Senior / Mid-Senior"
    if any(k in text for k in ["associate", "mid"]):
        return 2, "Mid / Associate"
    return 1, "Entry / Junior"


def _map_remote(description: str) -> str:
    t = description.lower()
    if "remote" in t or "work from home" in t:
        return "Remote"
    if "hybrid" in t:
        return "Hybrid"
    return "Onsite"


def _fetch_page(app_id: str, app_key: str, country: str, page: int, params: Dict[str, Any]) -> Dict[str, Any]:
    RAW_CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.md5(json.dumps([country, page, params], sort_keys=True).encode()).hexdigest()[:16]
    cache = RAW_CACHE / f"{key}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    resp = requests.get(
        ADZUNA_URL.format(country=country, page=page),
        params={
            **params,
            "app_id": app_id,
            "app_key": app_key,
            "content-type": "application/json",
        },
        timeout=30,
    )
    if resp.status_code in (401, 403):
        raise SystemExit("Adzuna rejected the keys (401/403): check ADZUNA_APP_ID / ADZUNA_APP_KEY in .env")
    if resp.status_code == 429:
        raise SystemExit("Adzuna quota exceeded (429): free tier allows 250 calls/day")
    resp.raise_for_status()
    data = resp.json()
    cache.write_text(json.dumps(data), encoding="utf-8")
    return data


def ingest(country: str, what: str, where: str, pages: int, max_calls: int) -> None:
    app_id = os.getenv("ADZUNA_APP_ID", "")
    app_key = os.getenv("ADZUNA_APP_KEY", "")
    if not app_id or not app_key:
        raise SystemExit("Set ADZUNA_APP_ID and ADZUNA_APP_KEY in .env (see .env.example)")

    store = SymmetricThreeDBStore(settings)
    if store.get_counts()["ontology_skills"] == 0:
        store.ingest_ontology(settings.data_dir / "skill_ontology.json")
    skill_graph = SkillKnowledgeGraph(store.get_skill_ontology())
    parser = ManualRecruitmentParser(skill_graph)

    params: Dict[str, Any] = {"results_per_page": 50, "what": what}
    if where:
        params["where"] = where

    calls = 0
    total = 0
    for page in range(1, pages + 1):
        if calls >= max_calls:
            print(f"Stopped at {max_calls} API calls to protect the daily quota")
            break
        data = _fetch_page(app_id, app_key, country, page, params)
        calls += 1
        results = data.get("results", [])
        if not results:
            break
        page_batch: List[Dict[str, Any]] = []
        for r in results:
            title = (r.get("title") or "Untitled Role").strip()
            company = (r.get("company") or {}).get("display_name") or "Unknown Company"
            location = (r.get("location") or {}).get("display_name") or country.upper()
            desc = _strip_html(r.get("description") or "")[:4000]
            contract = " ".join(x for x in [r.get("contract_time"), r.get("contract_type")] if x)
            combined = f"{title} — {company}\nLocation: {location}\n{contract}\n{desc}"
            if r.get("salary_min") and r.get("salary_max"):
                combined += f"\nSalary: {r['salary_min']} - {r['salary_max']}"
            canon_ids, _ = skill_graph.extract_canonical_skills_with_surface(desc[:2000])
            core_ids = sorted(canon_ids)
            parsed_hc = parser.parse_job(combined).hard_constraints
            sen_lvl, sen_lbl = _map_seniority(title, contract)
            page_batch.append(
                {
                    "job_id": _job_id(r.get("id")),
                    "domain": parser._infer_domain(core_ids),
                    "sub_track": f"adzuna_{country}",
                    "company": company,
                    "title": title,
                    "seniority_level": sen_lvl,
                    "seniority_label": sen_lbl,
                    "location": location,
                    "remote_policy": _map_remote(desc),
                    "hard_constraints": {
                        "min_years_experience": parsed_hc.min_years_experience,
                        "required_work_auth": parsed_hc.required_work_auth,
                        "required_certification": parsed_hc.required_certification,
                        "required_phd": parsed_hc.required_phd,
                    },
                    "core_skill_ids": core_ids,
                    "preferred_skill_ids": [],
                    "surface_core_skills": [skill_graph.ontology[i]["canonical_name"] for i in core_ids][:20],
                    "surface_preferred_skills": [],
                    "tokens": tokenize(combined, max_tokens=256),
                    "jd_text": combined[:4500],
                }
            )
        store.bulk_ingest_jobs(page_batch, rebuild_vectors=True, persist_vectors=False)
        total += len(page_batch)
        print(f"page {page}: ingested {len(page_batch)} jobs (total {total}, Adzuna count {data.get('count')})")
        time.sleep(1.0)

    if total == 0:
        print("No jobs to ingest")
        return
    store.save_vector_indexes()
    print(f"Ingested {total} Adzuna jobs; 3-DB counts: {store.get_counts()}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Ingest live Adzuna jobs into the local 3-DB store")
    ap.add_argument("--country", default="in")
    ap.add_argument("--what", required=True)
    ap.add_argument("--where", default="")
    ap.add_argument("--pages", type=int, default=1)
    ap.add_argument("--max-calls", type=int, default=200)
    args = ap.parse_args()
    ingest(args.country, args.what, args.where, args.pages, args.max_calls)
