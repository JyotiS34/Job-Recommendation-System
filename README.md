<div align="center">

# Job Recommendation System

Find jobs from a resume and see why each one ranks where it does.

**BM25 retrieval · FAISS vector search · Skill knowledge graph · Explainable reranking**

[![Next.js 15](https://img.shields.io/badge/Next.js-15-black?logo=nextdotjs)](https://nextjs.org)
[![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![Python 3.11 tested](https://img.shields.io/badge/Python-3.11_tested-3776AB?logo=python)](https://python.org)
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite)](https://sqlite.org)
[![SQLite FTS5](https://img.shields.io/badge/SQLite-FTS5-003B57)](https://sqlite.org/fts5.html)<br>
[![BM25](https://img.shields.io/badge/BM25-Lexical_Retrieval-orange)](https://en.wikipedia.org/wiki/Okapi_BM25)
[![FAISS](https://img.shields.io/badge/FAISS-Vector_Search-5C2D91)](https://github.com/facebookresearch/faiss)
[![Sentence Transformers](https://img.shields.io/badge/Sentence--Transformers-Embeddings-00A67E)](https://sbert.net)
[![NetworkX](https://img.shields.io/badge/NetworkX-Knowledge_Graph-3776AB)](https://networkx.org)<br>
[![PyPDF](https://img.shields.io/badge/PyPDF-PDF_Processing-red)](https://pypdf.readthedocs.io)
[![python-docx](https://img.shields.io/badge/python--docx-DOCX_Processing-185ABD)](https://python-docx.readthedocs.io)
[![Hugging Face](https://img.shields.io/badge/Hugging_Face-Models-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co)
[![Kaggle](https://img.shields.io/badge/Kaggle-Dataset_Integration-20BEFF?logo=kaggle)](https://www.kaggle.com)

</div>

<p align="center">
  <img src="./jrs_obsidian_graph_view.png" alt="Obsidian graph connecting resume parsing, job ingestion, storage, retrieval, ranking and the web app" width="800">
  <br>
  <em>The Obsidian graph maps the project's main modules, the technologies they use and how they connect.</em>
</p>

## Overview

The app searches local job descriptions using keywords, meaning and relationships between skills. It supports **cold-start recommendations** from a single resume, without prior clicks, applications or ratings.

For example, the parser recognizes **K8s** as **Kubernetes**. The scorer can give a Go developer partial credit for a Rust requirement while still showing Rust as a gap. A missing mandatory credential can rule out a job even when the skills match.

Start with **150 bundled jobs** across five domains. The [LinkedIn dataset](#optional-linkedin-import) is a separate, optional import. Parsing, embedding inference, and ranking run locally with the default setup. No hosted LLM or API key is required for the demo.

## Application preview

<p align="center">
  <img src="./Screenshot%202026-11-29%20214324.png" alt="Resume upload and pasted text input alongside domain, result count and scoring controls" width="100%">
  <br>
  <em>Upload a resume or paste text, then choose a domain, set the number of results and adjust the scoring weights.</em>
</p>

<p align="center">
  <img src="./Screenshot%202026-11-29%20214346.png" alt="Editable candidate profile and a recommended job with eligibility, score breakdown and missing core skills" width="100%">
  <br>
  <em>Correct the parsed profile and rerun matching. Each job card explains eligibility, the score breakdown and skill gaps.</em>
</p>

## Contents

- **Getting started** · [Quick start](#quick-start) · [Try a match](#try-a-match)
- **How it works** · [System architecture](#system-architecture) · [Technology stack](#technology-stack) · [Ranking](#how-jobs-are-ranked) · [Scoring](#eligibility-and-final-score)
- **Reference** · [Storage](#storage-and-configuration) · [Environment variables](#environment-variables) · [Datasets](#datasets) · [API](#api-reference)
- **Development** · [Testing](#testing) · [Limitations](#limitations) · [Troubleshooting](#troubleshooting) · [Repository structure](#repository-structure) · [Contributing](#contributing) · [License and attribution](#license-and-attribution)

## Quick start

Install Git and the following tools.

- **Python** with `venv` and SQLite FTS5. Python 3.11 is recommended. The original setup targets 3.10+, with minimum package versions in [requirements.txt](requirements.txt).
- **Node.js** with npm. Use Node.js 20 or later. The [locked Next.js version](frontend/package-lock.json) declares `^18.18.0 || ^19.8.0 || >= 20.0.0`.

```sh
git clone https://github.com/manireddy11/Job-Recommendation-System.git
cd Job-Recommendation-System
```

Run the commands for your platform from the repository root. Both launchers use the project virtual environment when present and run `npm install` if `frontend/node_modules` is missing.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
.\run_local.bat
```

### Linux or macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
bash run_local.sh
```

### Check the first run

1. Open [backend statistics](http://127.0.0.1:8000/stats). The first request that needs the pipeline loads the embedding model, creates local storage, and seeds empty tables. Allow time for the initial indexing.
2. On a fresh setup, check for 150 jobs in each of the three representations and 114 ontology skills. The expected backends include `sentence_transformers:sentence-transformers/all-MiniLM-L6-v2`, `faiss:IndexFlatIP` and `networkx`.
3. Open the [web app](http://127.0.0.1:3000) or explore the [interactive API docs](http://127.0.0.1:8000/docs).

The model loader checks the local cache first, then attempts to download [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) from Hugging Face. With dependencies and weights cached, matching can run offline. Check [fallback behavior](#troubleshooting) if the model cannot load.

<details>
<summary>Start the services separately or install frontend dependencies explicitly</summary>

In terminal 1, activate the virtual environment as above and start FastAPI from the repository root.

```sh
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

In terminal 2, start from the same root. Run `npm install` on first setup or after dependency changes.

```sh
cd frontend
npm install
npm run dev
```

On Unix systems, `chmod +x run_local.sh && ./run_local.sh` also runs the combined launcher.

</details>

## Try a match

1. **Choose an input.** Click **Test: Synonym Backend Engineer** to submit a built-in example. You can also upload a PDF, DOCX or TXT file, try a [sample document](data/samples/), or paste text and select **Match Pasted Resume**.
2. **Check what was saved.** The first submission already stores the profile and returns matches. Review the extracted skills, storage receipt and timings for parsing, storage, BM25, FAISS, graph lookup and reranking.
3. **Correct the profile.** In **Confirm Parsed Profile (editable)**, adjust the name, title, experience, work authorization, location, education or canonical skills. **Confirm edits & re-run matching** updates the same candidate in all three representations and refreshes the results.
4. **Compare jobs.** Inspect matched skills, gaps, transfer paths, evidence quotes and eligibility checks. To see the effect of a hard rule, select **Healthcare**, keep ineligible jobs visible and run **Test: Hard-Rule Ineligible Candidate**.
5. **Explore or export.** Change the job count, domain, eligibility filter or score weights and submit again. **Stored Resumes** lets you rerun a saved profile. **Skill Knowledge Graph** shows synonyms and incoming and outgoing links. **Export JSON** downloads the full response, including resume text.

> **Local data and privacy**
>
> Use sample data for demonstrations. The API stores extracted text and profile fields before confirmation, allows broad cross-origin access and has no sign-in step. Keep the services on loopback and treat the storage directory and exported JSON as private. The browser sends submissions to the configured API URL.

## System architecture

The browser calls FastAPI directly. The API creates one matching pipeline on demand per process. The importer runs separately and writes to the same storage layout.

```mermaid
flowchart TD
    UI["Next.js and React"] <-->|HTTP| API["FastAPI"]
    API <--> P["Matching pipeline"]
    P <--> R["Resume parser and skill graph"]
    P <--> SQL["SQLite records, skill indexes and FTS5"]
    P <--> V["Local embeddings and FAISS indexes"]
    I["Optional LinkedIn importer"] --> SQL
    I --> V
```

### Technology stack

| Responsibility | Implementation |
| --- | --- |
| Interface | [Next.js 15](https://nextjs.org) and [React 19](https://react.dev) in [page.js](frontend/app/page.js) |
| API and validation | [Python](https://python.org), [FastAPI](https://fastapi.tiangolo.com), Uvicorn and [Pydantic schemas](src/schemas.py) |
| Text extraction | [pypdf](https://pypdf.readthedocs.io), [python-docx](https://python-docx.readthedocs.io), regular expressions and a skill dictionary |
| Records and keyword search | [SQLite](https://sqlite.org) with write-ahead logging, indexed skill tables and [FTS5](https://sqlite.org/fts5.html) |
| Semantic search | [Sentence Transformers](https://sbert.net), NumPy and [FAISS](https://github.com/facebookresearch/faiss) |
| Skill relationships | [NetworkX](https://networkx.org) directed graph and weighted adjacency maps built from the [ontology](data/skill_ontology.json) |
| Verification | FastAPI `TestClient`, temporary stores and generated document and CSV fixtures |

See the [original Obsidian project map](jrs_obsidian_graph_view.png) for a larger overview and the [skill graph diagrams](knowledge-graph.md) for individual transfer links.

## How jobs are ranked

The pipeline first finds a shortlist, then checks each job's requirements and scores the fit. A high search rank alone cannot override a failed requirement.

```mermaid
flowchart TD
    A["File or pasted text"] --> B["Parse resume"]
    B --> S["Save profile"]
    E["Confirmed edits"] --> S
    S --> K["Keywords in FTS5"]
    S --> D["Vector similarity"]
    S --> G["Related skills in SQL"]
    K --> F["Reciprocal rank fusion"]
    D --> F
    G --> F
    F --> H["Load up to 100 jobs and apply domain filter"]
    H --> Q{"All hard rules pass?"}
    Q -->|Yes| W["Combine fit and similarity"]
    Q -->|No| Z["Set scores to zero and optionally hide"]
    W --> O["Eligible first, with explanations"]
    Z --> O
```

### Resume parsing

[The parser](src/manual_parser.py) reads text from PDF pages, DOCX paragraphs or UTF-8 input. It uses line structure, dates and regular expressions to infer roles, experience, seniority, location, education, authorization and certifications. Explicit experience takes precedence over the span of dated roles. If neither is available, it looks for a year count, then defaults to two years.

[Skill normalization](src/taxonomy_graph.py) maps known names and synonyms to canonical IDs. The most frequent skill domain becomes the candidate's domain, or `general` when no skills match. The parser looks for evidence in role highlights first, then other lines. It keeps up to 15 spans. A match returns up to eight and the UI displays up to three.

Edits recompute domain, seniority, evidence and tokens while keeping the original resume text. Unknown skills that cannot be resolved generate warnings. A stored-profile rerun re-embeds the saved fields. Evidence spans are not persisted as a separate field, so that rerun can lack quotes.

### Three ways to find jobs

[The pipeline](src/pipeline.py) requests up to `max(150, 5 × top_k)` results per channel by default. The channels run in sequence and report separate timings.

1. **Keywords ([BM25](https://en.wikipedia.org/wiki/Okapi_BM25)).** The [tokenizer](src/tokenizer.py) lowercases text and removes stop words and numeric tokens. It takes up to 512 tokens from a fresh resume and builds a quoted OR query from up to 40 frequent distinct terms. FTS5 uses `porter unicode61` and weights title, skills and body by 1, 2.5 and 1.
2. **Semantic similarity (FAISS).** The pretrained encoder combines titles, skill terms, domain, seniority and document text into normalized 384-dimensional vectors by default. FAISS searches job vectors by inner product. Negative scores become zero.
3. **Transferable skills (graph and SQL).** Each candidate skill starts at 1. The graph lookup follows one or two directed edges and retains the strongest weight of at least 0.40 per skill. Two edges contribute their product times 0.85. SQL sums those weights over `job_skills`, multiplying core hits by 1 and preferred hits by 0.35.

BM25 magnitudes and graph scores are each divided by their channel maximum. **Reciprocal Rank Fusion (RRF)** uses the position of a job in each list. For every positive hit it adds `1 / (60 + rank)`, where `rank` starts at 1 within that channel. The 60 is fixed in `_rrf_fuse`.

Only the top 100 fused IDs are loaded from SQLite by default. BM25 and graph search can filter by domain before fusion. Dense search runs across domains, so the pipeline checks the domain again after loading. Filtering can leave fewer than `top_k` jobs.

### Eligibility and final score

[Hard rules](src/rules_engine.py) check the job's minimum experience with a 0.5-year tolerance, required work authorization, mandatory certification or license, and any PhD requirement. Authorization and certification labels must match after trimming and ignoring case. A different known location for an onsite job raises a warning.

**Any failed hard rule sets eligibility, weighted match and final score to zero.** Ineligible jobs appear last unless hidden. For eligible jobs, [the scorer](src/scoring.py) uses these defaults from [Settings](src/config.py).

| Component | Weight | Interpretation |
| --- | ---: | --- |
| Eligibility (E) | `w_e = 0.10` | 1 if all mandatory checks pass, 0 otherwise |
| Core skill fit (S) | `w_s = 0.35` | Direct coverage of core and preferred skills |
| Experience fit (X) | `w_x = 0.25` | Seniority, years of experience, domain and career progression |
| Transferable fit (T) | `w_t = 0.20` | Core coverage including partial credit through the skill graph |
| Preference fit (P) | `w_p = 0.10` | Location, remote policy and eligibility |

For an eligible job, the scorer multiplies each component by its weight and divides by the sum of all five weights. This normalization applies even when using the defaults. Overrides replace individual weights.

```text
weighted_match_score = (w_e × E + w_s × S + w_x × X + w_t × T + w_p × P) / W
```

Here `W = w_e + w_s + w_x + w_t + w_p`. If the sum is zero, the scorer uses 1 as the divisor.

The final blend is fixed. `final_rank_score = min(1, 0.80 × weighted_match_score + 0.20 × dense_score)`, where `dense_score` is the semantic channel score or zero for a missing hit. Both scores are rounded to four decimal places in sequence. Results sort by eligibility, final score and then transferable fit, all descending.

The sixth bar, **Risk / Gap**, is a separate diagnostic. Neither risk nor the API's confidence estimate enters the ranking. These values are heuristics and do not predict the probability of a job offer.

<details>
<summary>Exact component calculations, confidence and explanations</summary>

- **Skills.** Let `C` and `F` be the fractions of unique core and preferred skills matched directly. Use `C = 0` for no core skills and `F = 0.5` for no preferred skills. `S = min(1, 0.85C + 0.15F)`.
- **Transfer.** Each directly matched core skill earns 1. Each missing core skill earns its best one- or two-hop weight if at least 0.35, a lower threshold than retrieval uses. Divide the credit by the unique core skill count (at least 1 as divisor) and cap at 1 to get `T`. For example, the ontology gives Go → Rust 0.72 and Rust → Go 0.70.
- **Experience.** `X = min(1, 0.35L + 0.30Y + 0.20D + 0.15V)`. Let `d` be candidate minus job seniority level and `y` be experience years minus the job minimum. Level fit `L = max(0, 1 − 0.30 × abs(d))`. Years fit `Y` is `0.80 + 0.05 × min(y, 4)` for nonnegative `y` and `max(0, 0.80 + 0.25y)` otherwise. Domain fit `D` is 1 for a match and 0.35 otherwise. The parser sets trajectory `V` to 0.80 for progression keywords such as “promoted”, 0.70 for multiple roles without those keywords, or 0.60 otherwise.
- **Preference.** `P = 0.75A + 0.25E`. Location fit `A` is 1 for remote work or equal location strings after trimming and lowercasing, including two empty strings. Otherwise it is 0.65 for hybrid and 0.35 for other policies.
- **Risk.** Start with `0.25 × (1 − T)`. Add 0.55 for ineligibility, 0.12 if `d < −1` or `d > 2`, and 0.10 for different domains. Cap at 1.
- **Confidence.** Start at 0.65, add 0.05 per distinct matched evidence skill before display limits and 0.10 for a domain match. Cap at 0.97 and round to two decimals.
- **Explanations.** The app builds text from rule results, skill matches and transfer paths. The gap list includes all core skills without direct matches. The unresolved-gap explanation excludes those with transfer credit. Canonical coverage is `0.75C + 0.25F` when preferred skills exist and `C` otherwise. The keyword comparison uses the fraction of job skill phrases found verbatim after case and whitespace normalization, falling back to half the word coverage when no phrases match. A difference above 0.15 in favor of canonical coverage triggers an explanation.

</details>

## Storage and configuration

The UI's **3-DB** receipt refers to three representations of each job and resume. [The storage engine](src/storage_3db.py) keeps structured records and full-text indexes in **one SQLite file**. Vector indexes and ID maps live beside it.

```mermaid
flowchart LR
    subgraph DB["SQLite in WAL mode"]
        J["jobs"] --- JS["job_skills"]
        J --- JT["jobs_fts"]
        R["resumes"] --- RS["resume_skills"]
        R --- RT["resumes_fts"]
        O["skill_ontology"] --- JS
        O --- RS
    end
    J --- JM["job_id_map.json"] --- JV["jobs.faiss"]
    R --- RM["resume_id_map.json"] --- RV["resumes.faiss"]
```

The lines show logical relationships. The skill tables connect `skill_id` to `job_id` or `candidate_id`. The indexed `job_skills` table supports lookups by skill without scanning job descriptions in Python. FTS5 row IDs equal `faiss_int_id + 1`. JSON maps translate vector IDs back to application IDs.

| Default location | Contents |
| --- | --- |
| `artifacts/recruitment_3db.sqlite` | Typed columns, JSON fields, original text, skill associations, ontology and FTS5 tables |
| `artifacts/faiss_store/jobs.faiss` and `job_id_map.json` | Job vectors and ID mapping |
| `artifacts/faiss_store/resumes.faiss` and `resume_id_map.json` | Resume vectors and ID mapping, created as profiles are stored |

FAISS wraps each index in `IndexIDMap2`. Resumes stay on `IndexFlatIP`. Jobs start with exact inner-product search below 50,000 vectors and switch to approximate `IndexIVFPQ` at or above that threshold, including during incremental imports. Migration reconstructs the existing flat vectors and merges the new batch.

<details>
<summary>Index and retrieval settings</summary>

| Python setting | Default and effect |
| --- | --- |
| `embedding_dim` | 384 for the default model and hash fallback. The loader reads the dimension of a loaded model. |
| `faiss_ivfpq_threshold` | 50,000 job vectors |
| `faiss_ivf_nlist` | 1,024 maximum lists. For `N` input vectors the builder uses `min(1024, max(64, floor(N / 50)))`. |
| `faiss_ivf_nprobe` | 32 lists searched per query |
| `faiss_pq_m` | 48 subquantizers with 8 bits each. The default vector splits into groups of eight dimensions. |
| `channel_top_k` and `stage1_fused_top_k` | Base channel depth 150 and fused shortlist cap 100 |
| `experience_tolerance_years` and `score_weights` | 0.5 years and the five [scoring weights](#eligibility-and-final-score) |

FAISS trains its compression index on up to the first 100,000 input vectors. The sentence encoder runs pretrained inference throughout. Changing the embedding model calls for a fresh index, even if the dimension stays the same.

</details>

### Environment variables

All overrides are optional. Set them before starting the relevant process. Use the same storage and model settings for the importer and API.

| Variable | Default | Purpose |
| --- | --- | --- |
| `RECRUITMENT_ARTIFACTS_DIR` | `artifacts/` | Base for database, vector directory and import staging |
| `RECRUITMENT_DB_PATH` | `recruitment_3db.sqlite` under the base | Override the SQLite path independently |
| `RECRUITMENT_FAISS_DIR` | `faiss_store/` under the base | Override the vector directory independently |
| `RECRUITMENT_DATA_DIR` | `data/` | Source for seeds, ontology and optional ESCO overlay |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Encoder name or local model directory |
| `NEXT_PUBLIC_API_URL` | `http://127.0.0.1:8000` | Browser's FastAPI base URL |
| `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` | unset | Adzuna credentials for the live importer and `/jobs/live` |

To return to the sample data, stop the services and use a fresh artifacts directory with no separate database or FAISS overrides. You can also move the entire default `artifacts/` folder aside before restarting. Deleting it removes imported jobs and saved profiles together.

## Datasets

### Bundled data

| Source | Role |
| --- | --- |
| [jobs.jsonl](data/jobs.jsonl) | 150 jobs, 30 each in software engineering, healthcare, finance, AI/ML and sales. Loaded when the jobs table is empty. |
| [skill_ontology.json](data/skill_ontology.json) | 114 canonical skills and 228 directed transfer links. Loaded when the ontology table is empty. |
| [resumes.jsonl](data/resumes.jsonl) | 500 example records. The API starts with no stored resumes on a fresh setup. |
| [samples](data/samples/) | PDF and DOCX examples produced by the [sample generator](scripts/make_sample_resumes.py) |

Optionally place an ESCO `skills_en.csv` in `data/esco/` before starting the API. The pipeline matches `preferredLabel` to known skills and adds `conceptUri` and new `altLabels` in memory. The importer uses the stored ontology without this overlay.

### Optional LinkedIn import

The [importer](scripts/ingest_kaggle_linkedin.py) targets [asaniczka's 1.3M LinkedIn Jobs & Skills (2024)](https://www.kaggle.com/datasets/asaniczka/1-3m-linkedin-jobs-and-skills-2024) on Kaggle. The 1.3 million figure describes the historical dataset. The repository provides no full-scale performance benchmark.

Stop the backend first so it reloads the updated indexes on restart. Use a separate artifacts directory if you want to keep sample and imported records apart. Importing into a seeded store retains the sample jobs.

With the virtual environment active, choose **one** command. Without `--data-dir`, KaggleHub requests the dataset before applying the row limit. Even a small import can require the full download.

```bash
# Default limit and batch size
python scripts/ingest_kaggle_linkedin.py --limit 5000 --batch-size 2000

# Larger import (compression starts at 50,000 unique jobs)
python scripts/ingest_kaggle_linkedin.py --limit 100000

# All available postings
python scripts/ingest_kaggle_linkedin.py --limit 0

# Use files already downloaded and extracted into ./linkedin-data
python scripts/ingest_kaggle_linkedin.py --data-dir ./linkedin-data --limit 5000
```

The importer requires `linkedin_job_postings.csv`. It stages rows with a `job_link` in `_kaggle_staging.sqlite`, deduplicates by link and joins `job_skills.csv` and `job_summary.csv` when present. Supply all three for richer results. The limit counts linked rows before deduplication.

It extracts constraints from the combined text, treats recognized skills as core and writes jobs in batches. It checkpoints vectors every 25 batches and at completion. Allow disk space for staging and indexes, and memory for link sets, encoding and index migration. An interruption can leave SQLite ahead of the last vector checkpoint. Restart after a completed import and compare counts at `/stats`.

### Optional live Adzuna import

The [Adzuna importer](scripts/ingest_adzuna.py) pulls live postings from the [Adzuna Jobs API](https://developer.adzuna.com) into the same three representations. The free tier allows 250 calls per day, 2,500 per month and up to 50 results per call, and requires attribution and non-commercial use.

Register at [developer.adzuna.com/signup](https://developer.adzuna.com/signup), copy the `app_id` and `app_key`, copy [.env.example](.env.example) to `.env` and fill both values. Then run, for example:

```bash
python scripts/ingest_adzuna.py --country in --what "software engineer" --pages 3
python scripts/ingest_adzuna.py --country in --what "data scientist" --where bengaluru
```

Adzuna jobs use the `ADZ_` ID prefix and `sub_track` `adzuna_<country>`, and pass through the same matching pipeline as the bundled jobs. Responses are cached under `data/adzuna_raw/`, so identical re-runs make no API calls, and `--max-calls` keeps a run below the daily quota. The API also exposes a live search proxy at [`/jobs/live`](#api-reference) that queries Adzuna server-side without storing results.

## API reference

The [route definitions](api/main.py) use the base URL `http://127.0.0.1:8000`. See [Swagger UI](http://127.0.0.1:8000/docs) for interactive requests and [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) for request schemas.

| Method | Path | Input and result |
| --- | --- | --- |
| GET | `/health` | Status and counts. Can initialize the pipeline on first call. |
| GET | `/stats` | Record counts, ID map sizes and active backends |
| POST | `/recommend/upload` | Multipart `file` and optional form controls. Parses, stores and matches a resume. |
| POST | `/recommend/text` | JSON `raw_text` and optional `candidate_id`. Stores and matches the profile. |
| POST | `/recommend/profile` | JSON `candidate_id` and edited fields such as `canonical_skill_ids`, `certifications` or `total_experience_years`. Updates and reruns the profile. |
| GET | `/recommend/candidate/{candidate_id}` | Rerun a stored profile with query controls and default weights |
| GET | `/resumes` | Recent profile summaries. `limit` defaults to 100 and accepts 1–500. |
| GET | `/resume/{candidate_id}` | Stored profile including original resume text |
| GET | `/graph/skills` | Canonical skills with optional `domain` filter |
| GET | `/graph/skill/{skill_id}` | Synonyms and weighted links in both directions, for example `SWE_GO` |
| GET | `/jobs/live` | Live Adzuna search proxy. Takes `what`, `where`, `country` (default `in`) and `results_per_page` up to 50; requires the Adzuna keys in `.env`. |

Recommendation controls include `top_k` (API default 15, UI default 12), `include_ineligible` (default `true`) and `domain_filter` (omit or use `all` for every domain). POST routes clamp `top_k` to 1–100 and accept `w_e`, `w_s`, `w_x`, `w_t` and `w_p`. The stored-candidate GET validates the same range and ignores slider weights.

Try this JSON body in `POST /recommend/text`. Each submission without a candidate ID creates a new profile.

```json
{
  "raw_text": "Example Candidate\nBackend Engineer\n5 years of experience with Golang, Kafka and K8s",
  "top_k": 3,
  "include_ineligible": false
}
```

The response contains `candidate`, `stored_in_dbs`, `latency_ms`, `matches` and `profile_warnings`. `total_jobs_searched` reports the structured job count. `recalled_pool_size` counts loaded jobs after domain filtering, before eligibility filtering and final truncation.

Empty uploads and blank pasted text return HTTP 400. Unknown candidate or skill IDs on lookup return 404. Missing required fields or invalid query bounds can return 422.

## Testing

Run from the repository root with the virtual environment active and any `RECRUITMENT_*` overrides unset. Settings read those overrides even when the tests request temporary paths.

```sh
python tests/test_end_to_end.py
```

[The end-to-end suite](tests/test_end_to_end.py) uses FastAPI's in-process client, temporary SQLite and FAISS stores, and a two-job CSV fixture. It checks seed and resume counts, the real embedding, vector and graph backends, DOCX and PDF uploads, text input, eligibility ordering, profile updates and the three-file importer. It needs the pretrained model cached or accessible. No running server or Kaggle download is needed.

## Limitations

- **Parsing and eligibility.** Scanned PDFs need text extraction elsewhere. Date gaps can inflate estimated experience, and the fixed patterns can miss credentials. Check the parsed profile and the employer's requirements before relying on an eligibility label.
- **Skill coverage.** The graph only awards transfer credit along known paths. A skill outside the ontology can still contribute to keyword and semantic search.
- **Data and evaluation.** Results reflect the local snapshot. The test fixtures check behavior on small inputs, leaving ranking quality, browser interaction and full-dataset throughput unmeasured.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Cannot connect to FastAPI | Start the backend with the [manual commands](#check-the-first-run), wait for `/stats`, then select **Refresh 3-DB Stats**. Verify `NEXT_PUBLIC_API_URL`. |
| Port in use | Stop the conflicting service. For a different API port, change Uvicorn's `--port` and set the frontend URL accordingly. The UI port is set in [package.json](frontend/package.json). |
| Slow first request or unexpected matches | Check `/stats` → `backends`. A failed model load can select signed feature hashing. Missing FAISS or NetworkX imports can select NumPy vectors or adjacency dictionaries. After restoring the intended encoder, rebuild in a fresh store. |
| Unexpected FAISS mode | Inspect `backends.vector_db`. Expect `faiss:IndexFlatIP` below 50,000 jobs and `faiss:IndexIVFPQ` for a fresh build at or above that count. Restart the API after importing. |
| Missing resume details | The parser has no OCR and reads DOCX paragraphs. Use selectable text, paste the content or correct the profile. The sample PDF can produce a recoverable `startxref` warning. The DOCX provides the same example. |
| Kaggle download fails | Extract the CSVs manually and point `--data-dir` to their containing folder. |
| TestClient import fails | The test client needs an HTTP client compatible with the installed Starlette release. Follow its import error for the required package. This dependency is not pinned separately in `requirements.txt`. |

## Repository structure

```text
api/main.py                  FastAPI routes and pipeline initialization
frontend/app/                Next.js page, layout and styles
data/                        Seed jobs, ontology, resume examples and samples
scripts/
  ingest_kaggle_linkedin.py  CSV staging and batch indexing
  ingest_adzuna.py           Live Adzuna API import into the same store
  make_sample_resumes.py     Generates the bundled PDF and DOCX
src/
  config.py                  Paths, model, retrieval and scoring defaults
  manual_parser.py           Document parsing and explanation text
  pipeline.py                Profile updates, retrieval, fusion and ordering
  rules_engine.py            Eligibility checks and location warnings
  schemas.py                 Candidate, job, request and result models
  scoring.py                 Compatibility, risk and confidence
  storage_3db.py             SQLite schema, embeddings and index persistence
  taxonomy_graph.py           Synonyms and transfer paths
  tokenizer.py               Token normalization and FTS5 query construction
tests/test_end_to_end.py     Integration checks
knowledge-graph.md           Domain diagrams for the skill ontology
run_local.bat                Windows launcher
run_local.sh                 Bash launcher
```

## Contributing

Discuss substantial changes with the maintainers before starting. For a focused change, create a branch on your fork, run the relevant checks and open a pull request explaining the behavior and how you verified it. For ranking changes, include a reproducible example with synthetic data. Keep local stores, personal resumes, exports and credentials out of commits.

## License and attribution

The [original repository](https://github.com/manireddy11/Job-Recommendation-System) has no project license file in this checkout. No separate license is specified here for the bundled examples.

[Kaggle's dataset metadata](https://www.kaggle.com/api/v1/datasets/view/asaniczka/1-3m-linkedin-jobs-and-skills-2024) lists the optional LinkedIn collection under the [ODC Attribution License](https://opendatacommons.org/licenses/by/1-0/). Credit asaniczka and the dataset source when using that collection and consult its terms before redistribution. The [model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) describes the pretrained encoder.

Job postings fetched through the Adzuna API are provided by [Adzuna](https://www.adzuna.com). The free tier requires attribution and permits non-commercial use only.
