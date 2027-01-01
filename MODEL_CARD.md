# Model Card — Resume Matcher AI

## 1. Model Information

| Field | Details |
|---|---|
| Model name | Resume Matcher AI |
| Model version | `hybrid-v1.0` |
| Architecture | Hybrid rule-based and TF-IDF ranking |
| Task | Resume-to-job matching |
| Status | Internship / experimental project |

## 2. Model Architecture

The hybrid matcher calculates candidate-job compatibility using four weighted components:

| Component | Weight |
|---|---:|
| Mandatory skill coverage | 55% |
| Preferred skill coverage | 20% |
| TF-IDF text similarity | 15% |
| Experience alignment | 10% |

A safety guardrail applies when mandatory skill coverage is below 50%. In that case, the final score is capped at 55.

The system also provides a deterministic skill-overlap fallback that does not depend on TF-IDF.

## 3. Training and Evaluation Data

This project uses synthetic data only.

- Synthetic data generator uses a seeded `random.Random(42)`.
- Generated dataset: 300 candidates.
- Generated jobs: 60.
- Generated outcomes: 1,200.
- Golden evaluation dataset: 10 synthetic resume examples.
- No real candidate personal information or production hiring records are used.

The evaluation dataset is small and does not represent the real-world hiring population.

## 4. Intended Use

This model is intended for:

- Human-in-the-loop candidate-job matching.
- Resume ranking assistance.
- Identifying missing mandatory skills.
- Providing skill-gap guidance.
- Supporting recruiter review and decision-making.

**This is a decision-support tool, not an autonomous hiring system.**

## 5. Out-of-Scope Uses

The model must NOT be used for:

- Automatically rejecting candidates without human recruiter review.
- Making final hiring decisions without human oversight.
- Inferring protected personal characteristics.
- Treating model scores as proof of candidate ability.
- Making production hiring decisions based only on synthetic evaluation results.

Every candidate decision must receive human recruiter review.

## 6. Offline Evaluation Results

| Metric | Result | Evaluation context |
|---|---:|---|
| NDCG@10 | 1.0000 | 10 synthetic golden examples |
| Precision@5 | 1.0000 | 10 synthetic golden examples |
| Four-Fifths impact ratio | 0.875 | Synthetic fairness unit-test fixture |

The NDCG and Precision results are from the current local golden-set evaluation.

The impact ratio of 0.875 is a unit-test fixture, not a measured demographic fairness result. The project does not currently have real demographic evaluation data.

A passing fairness unit test does not establish real-world fairness.

## 7. Known Limitations and Failure Slices

Potential weaknesses include:

- Very short or incomplete resumes.
- Fresh graduates with limited experience.
- Niche skills missing from the taxonomy.
- Skills expressed using unsupported aliases.
- Non-English resumes, which have not been comprehensively evaluated.
- Exaggerated or unverified resume claims.
- Fairness across real demographic groups has not been established.

Keyword stuffing and prompt-injection behavior have dedicated tests, but these tests do not guarantee protection against every possible attack.

## 8. Safety and Human Oversight

The project includes:

- PII redaction for supported CNIC, phone, and email patterns.
- Prompt-injection detection and stripping.
- Strict feedback schema validation.
- Grounding feedback in missing required skills.
- Resume payload size validation.
- Deterministic fallback ranking.

The feedback generation currently uses an offline deterministic implementation. No external LLM integration is currently implemented.

**Human recruiter review is mandatory before any hiring or rejection decision.**

## 9. Versioning

Current model version: `hybrid-v1.0`

Changes to weights, ranking logic, taxonomy, or safety behavior should be documented and evaluated before a new version is released.

## 10. References

- Hugging Face Model Cards: https://huggingface.co/docs/hub/model-cards
- NIST AI Risk Management Framework: https://www.nist.gov/itl/ai-risk-management-framework
- Pytest Documentation: https://docs.pytest.org/en/stable/