# resume-matcher-ai

Seeded synthetic data generator for a Smart Resume-to-Job Matching Assistant.
Runs on a normal laptop CPU with zero paid API keys.

## Quick Start

1. **Install**
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Generate data**
   ```
   python src/matcher/data_gen.py
   ```
3. Run tests
   ```
   python -m pytest -v
   ```

## Sample Output

- 300 candidates, 60 jobs, 1,200 outcomes
- Outcomes: hired 215, interview 446, rejected 539
- Files written to `data/synthetic/` as JSONL

## Design Notes

- Fixed seed (`random.Random(42)`) so two runs are byte-identical.
- Messy skill strings (`py`, `Python3`, `sklearn`) to mimic real resumes.
- Outcomes depend on skill overlap and experience, plus noise.
- Only synthetic data. No real personal data or API keys.