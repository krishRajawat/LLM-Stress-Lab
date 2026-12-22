# LLM Stress Lab

Automated evaluation harness that stress-tests an LLM with adversarial prompts
(hallucination traps, prompt injection, reasoning traps, sycophancy, ambiguity)
and scores responses using an LLM-as-judge pipeline. Uses the free Groq API.

## Setup (Windows, VS Code terminal)
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Create a file named `.env` containing:
```
GROQ_API_KEY=your-key-here
MODELS=
```
Then run:
```
python check_models.py
python main.py
```

## How it works
1. `prompts.json` holds test cases (prompt + expected behavior)
2. `main.py` sends each to a Groq-hosted model
3. A judge model scores each answer 1-5 as structured JSON
4. Progress is cached in `results/cache.json` (safe to re-run)
5. Output: `results/results.csv` and `results/report.md`
