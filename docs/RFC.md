# RFC: Smart Resume-to-Job Matching Assistant

Scale target: 50,000 candidates, 5,000 active jobs.
Latency target: p95 < 150 ms end to end.

## 1. Two-Stage Architecture Flow

The system separates fast candidate-to-job recall from slower, explainable ranking.

**Stage 1: Fast Recall (budget < 25 ms)**
- Input: a candidate's normalized skill list (see Section 2).
- A skill inverted index maps each canonical skill to the jobs that list it.
  With 5,000 jobs the whole index fits in memory.
- Jobs are scored by a cheap overlap count, weighted so mandatory skills count more.
- Output: the top-100 candidate jobs. Vector search over skill embeddings is an
  optional second retriever whose results are merged in.

**Stage 2: Explainable Re-Ranker (budget < 125 ms)**
- Input: the 100 jobs from Stage 1.
- Computes a 0-100 score per job from interpretable features: mandatory skill
  coverage, nice-to-have coverage, experience fit, and optional embedding similarity.
- Also computes the list of missing skills, so every score comes with a reason.
- Output: jobs sorted by score, each with an explanation payload (Section 3).

**Why two stages:** scoring all 5,000 jobs with the full model on every request is
too slow. Stage 1 cuts 5,000 jobs to 100 cheaply; Stage 2 spends its time only on
those 100.

## 2. Canonical Skill Taxonomy Design

Resumes and job posts spell skills in many ways. Before any matching, every skill
string is normalized to one canonical name using an alias table.

**Normalization steps**
1. Lowercase and trim the string.
2. Remove punctuation and extra spaces (for example "Machine-Learning" becomes "machine learning").
3. Look the result up in the alias table. If found, replace it with the canonical name.
4. If not found, keep it as an "unknown skill" and log it for review.

**Alias mappings (alias -> canonical)**

| Alias | Canonical skill |
|---|---|
| py, Python3, PYTHON | python |
| Vue3, Vue.js | vue |
| scikit-learn, sklearn, Scikit Learn | scikit-learn |
| Postgres, PostgreSQL, postgres sql | postgresql |
| ML, ml basics, Machine-Learning | machine learning |
| NLP, natural language processing | nlp |
| pd, Pandas | pandas |
| fast api, FastAPI | fastapi |
| github, Git | git |
| dockerized apps, Docker | docker |
| MS Excel, Excel | excel |
| MySQL, T-SQL, SQL | sql |

**Mandatory vs nice-to-have**
- Each job lists `required_skills` (mandatory) and `preferred_skills` (nice-to-have).
- Mandatory skills carry weight 0.7 of the skill score; nice-to-have skills carry 0.3.
- Skill score = 0.7 x (mandatory matched / mandatory total)
  + 0.3 x (nice-to-have matched / nice-to-have total).
- A job missing most mandatory skills is capped at a low score, even if every
  nice-to-have skill matches, so a candidate is never told they are a strong fit
  without the core skills.
- Missing mandatory skills are returned in `missing_required` and drive the upskilling tip.

## 3. Explainable API JSON Contract

The Week 3 FastAPI endpoint `POST /match` takes a candidate's raw skills and years
of experience and returns ranked jobs with a full explanation for each score.

**Request**

```json
{
  "candidate_id": "C0002",
  "raw_skills": "SQL, dockerized apps, PYTHON, git",
  "years_exp": 1,
  "top_k": 5
}
```

**Response (one job shown)**

```json
{
  "candidate_id": "C0002",
  "model_version": "hybrid-rules-v0.1",
  "fallback_used": false,
  "latency_ms": 118,
  "results": [
    {
      "job_id": "J001",
      "title": "Python Developer",
      "score": 73.2,
      "matched_required": ["sql", "docker"],
      "missing_required": ["pandas"],
      "matched_preferred": ["python"],
      "score_breakdown": {
        "mandatory_skills": 32.7,
        "nice_to_have_skills": 10.5,
        "experience_fit": 30.0
      },
      "model_version": "hybrid-rules-v0.1",
      "upskilling_tip": "Learn pandas to cover the one missing required skill for this role."
    }
  ]
}
```

**Field rules**
- `score`: number from 0 to 100. It always equals the sum of `score_breakdown` values.
- `matched_required` / `missing_required`: canonical skill names (Section 2) from the
  job's mandatory list. Together they cover every mandatory skill exactly once.
- `matched_preferred`: canonical nice-to-have skills the candidate has.
- `score_breakdown`: maximum 49 points for mandatory skills, 21 for nice-to-have skills
  and 30 for experience fit (skills are worth 70 in total, matching the 0.7 / 0.3
  weights from Section 2).
- `model_version`: identifies the scoring logic or weights used, so any score can be
  reproduced and audited later.
- `upskilling_tip`: a short, plain-language sentence built from `missing_required`.
  If nothing is missing, it suggests the most valuable nice-to-have skill.
- `fallback_used`: true when the rule-based fallback answered (see Section 4).

**Why this shape:** a bare "73% match" cannot be questioned. With the matched and
missing skills and the breakdown, a candidate or employer can see exactly why the
score is what it is.

## 4. Anti-Leakage Split, Fairness and Fallback Policy

### 4.1 Chronological split (no random shuffling)

Historical applications are split by time, not randomly:

| Split | Period | Use |
|---|---|---|
| Train | Jan - Apr | Fit weights and tune the ranker |
| Validation | May | Choose thresholds and compare versions |
| Test | Jun | Final report, used once |

**Why not random:** a random split lets the model see future applications while
training and then be tested on the past. This is data leakage: scores look better
than they will be in production. A chronological split matches real use, where the
model only ever predicts new applications from past data.

Further leakage rules:
- Outcome fields (`result`: hired / interview / rejected) are labels only. They are
  never used as input features.
- Skill taxonomy and alias tables are built from train-period data only.
- No candidate-level statistics (for example a candidate's hire rate) are computed
  over validation or test rows.
- The test period is touched once, at the end of each release.

### 4.2 Fairness: features excluded from scoring

These attributes and their proxies are not used to compute any score:

| Excluded feature | Reason |
|---|---|
| Gender (and gendered names or pronouns) | Protected attribute |
| Age (and graduation year used as an age proxy) | Protected attribute |
| University name | Proxy for socio-economic background |
| City or area stereotypes | Proxy for background; city is used only as a filter the candidate chooses (for example "remote only"), never as a score input |

Checks before release:
- Compare score distributions and top-k selection rates across groups on the
  synthetic data (Week 4 fairness audit).
- Run a flip test: change only a protected attribute or proxy and confirm the score
  does not change.
- Log which features were used for every score (`score_breakdown`), so a score can
  always be audited.

### 4.3 Operational SLO and failure modes

**Latency target:** p95 end-to-end latency below 150 ms
(Stage 1 recall under 25 ms, Stage 2 re-ranking under 125 ms).

| Failure | Detection | Behaviour |
|---|---|---|
| Embedding model fails to load or times out | Load error or Stage 2 exceeds its budget | Switch to deterministic rule-based scoring (skill overlap + experience); set `fallback_used: true` |
| Unknown skill string | Not in alias table | Keep as unknown, do not crash; log for taxonomy review |
| Empty or very short resume skills | Fewer than 1 canonical skill | Return a clear message asking for more skills, not a score |
| Stage 1 returns fewer than 100 jobs | Result count check | Re-rank what exists; never pad with unrelated jobs |
| Latency over budget | p95 monitor | Reduce candidate count from 100 to 50, then alert |

**Deterministic fallback:** the rule-based scorer uses only the canonical skill
overlap and experience fit from Sections 2 and 3. It needs no model files, gives the
same output for the same input every time, and returns the same JSON shape, so
clients never break.