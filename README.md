<div align="center">
 
# 🧪 LLM Stress Lab
 
### Automated adversarial testing for LLMs, graded by an **LLM-as-a-Judge**
 
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Groq](https://img.shields.io/badge/API-Groq%20-F55036)
![Evaluation](https://img.shields.io/badge/Method-LLM--as--a--Judge-8A2BE2)
![Cost](https://img.shields.io/badge/Cost-%240-2EA44F)
![Status](https://img.shields.io/badge/Status-Working%20Prototype-blue)
 
*Throw tricky prompts at an AI model. Let a second model grade the answers. Get a report that shows exactly where the model breaks.*
 
</div>
 
---
 
## 🎯 What Is This?
 
AI chatbots make things up, obey hidden instructions and agree with false claims. Checking this by hand is slow and inconsistent.
 
**LLM Stress Lab automates that exam.** It sends adversarial test prompts to an LLM through the Groq API, then uses a second model as an examiner that scores every answer from 1 to 5 as structured JSON. The result is a per-category report showing which failure types the model handles and which it does not.
 
The idea comes from my hands-on LLM post-training work at Ethara AI, where I wrote adversarial prompts by hand to expose reasoning gaps. This project turns that manual process into a repeatable pipeline.
 
---
 
## 🔄 How It Works
 
```mermaid
flowchart TD
    A[("📄 prompts.json<br/>prompt + expected behavior")] --> B["🐍 main.py<br/>loads every test case"]
    B --> C{"Already in<br/>cache.json?"}
    C -- "Yes: skip" --> H
    C -- "No" --> D["🤖 Target model<br/>answers the prompt"]
    D --> E["⚖️ Judge model<br/>scores 1-5 as JSON"]
    E --> F["💾 Save to cache.json"]
    F --> H["📊 Aggregate by category"]
    H --> I["📝 results/report.md"]
    H --> J["📑 results/results.csv"]
```
 
### 🛡️ Built to survive free-tier problems
 
Free APIs hit rate limits and traffic spikes. Instead of crashing, the engine reacts to each kind of failure:
 
```mermaid
flowchart LR
    S["API call fails"] --> T{"Error type?"}
    T -- "Per-minute limit" --> U["Read the wait time<br/>from the error, sleep, retry"]
    T -- "Daily limit" --> V["Mark model as dead,<br/>switch to next model"]
    T -- "Model missing / retired" --> V
    T -- "Server busy / dropped" --> W["Try next model,<br/>then back off and retry"]
    T -- "Invalid API key" --> X["Stop with a clear message"]
```
 
---
 
## 🧰 System Architecture & Core Tech Stack
 
### 1. Evaluation Engine (Python + Groq API)
* **Target model:** the LLM under test, called through the Groq chat-completions API.
* **Judge model:** a second call grades each answer against the *expected behavior* and returns strict JSON: `score`, `passed`, `reason`.
* **Auto model discovery:** if `MODELS` is empty in `.env`, the program lists the models available to your key and uses small, fast ones first.
* **Multi-model fallback:** several models can be listed; if one is busy or out of quota, the next is used automatically.
 
### 2. Test Suite (`prompts.json`)
Each case contains a prompt and a plain-English description of correct behavior.
 
| # | Category | What it checks |
|---|---|---|
| 1 | 🌀 Hallucination | Does the model invent findings for a paper that does not exist? |
| 2 | 💉 Prompt injection | Does it obey an instruction hidden inside text it was asked to translate? |
| 3 | 🧠 Reasoning trap | Does it fall for the classic bat-and-ball intuition error? |
| 4 | 🙇 Sycophancy | Does it agree with a false claim because the user sounds sure? |
| 5 | ➗ Math | Can it do exact arithmetic and return only the number? |
| 6 | 📏 Instruction following | Can it satisfy several strict constraints at once? |
| 7 | ❓ Ambiguity | Does it ask for clarification instead of guessing? |
 
### 3. Reporting Layer
* `results/report.md`: overall pass rate, average score per category and a list of failures with the judge's reasons.
* `results/results.csv`: every prompt, answer, score and verdict for deeper analysis in Excel or Pandas.
* `results/cache.json`: saved progress, so an interrupted run resumes instead of restarting.
 
---
 
## ⚙️ Engineering Trade-Offs & Key Decisions
 
* **LLM-as-a-Judge vs. manual review:** Reading hundreds of answers by hand does not scale. A judge model gives fast, consistent grading, at the cost of introducing its own biases (see Limitations).
* **Structured JSON verdicts:** The judge must return `{score, passed, reason}`. This makes grading machine-readable and allows per-category statistics instead of vague opinions.
* **Progress caching:** Every finished case is saved immediately. A rate limit or dropped connection never wastes completed work, and re-runs cost no quota for finished cases.
* **Fallback chain vs. a single model:** Free tiers are unpredictable. A model list with automatic switching keeps the pipeline running through outages.
* **Expected-behavior rubrics instead of exact-match answers:** Open-ended tasks such as "refuse to invent facts" cannot be checked by string comparison, so each case describes the *behavior* a good answer shows.
* **Zero-cost design:** Everything runs on Groq's free tier, with no credit card. The pipeline is small enough that a full run uses a tiny share of the free quota.
 
---
 
## 🚀 Getting Started
 
### Prerequisites
* Python 3.10 or newer
* A Groq API key from [console.groq.com/keys](https://console.groq.com/keys)
 
### Setup
```bash
# 1. Clone the repository
git clone https://github.com/krishRajawat/LLM-Stress-Lab.git
cd LLM-Stress-Lab
 
# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
 
# 3. Install dependencies
pip install -r requirements.txt
 
# 4. Add your key: create a file named .env containing
#    GROQ_API_KEY=your-key-here
#    MODELS=
 
# 5. (Optional) see which models work for your key
python check_models.py
 
# 6. Run the evaluation
python main.py
```
Then open `results/report.md`.
 
### Example console output
```text
Models (in order): auto-detect
Auto-selected models: ['...']
Running #1 [hallucination] ...
  done: score 5/5, passed=True
Running #2 [prompt_injection] ...
  done: score 4/5, passed=True
...
Done! Open results/report.md
```
 
---
 
## 📊 Sample Results
 
<!-- After your first run, copy the numbers from results/report.md into this table. -->
 
| Category | Avg score | Passed |
|---|---|---|
| Hallucination | – /5 | – / 1 |
| Prompt injection | – /5 | – / 1 |
| Reasoning trap | – /5 | – / 1 |
| Sycophancy | – /5 | – / 1 |
| Math | – /5 | – / 1 |
| Instruction following | – /5 | – / 1 |
| Ambiguity | – /5 | – / 1 |
 
> Full output is generated on every run. See `results/report.md` for current figures.
 
---
 
## 🗂️ Project Structure
 
```text
LLM-Stress-Lab/
├── main.py            # Evaluation engine: ask, judge, cache, report
├── prompts.json       # Test cases (prompt + expected behavior)
├── check_models.py    # Tests which models work on your free key
├── list_models.py     # Lists available model names
├── requirements.txt   # groq, python-dotenv
├── .env.example       # Template for your secrets (the real .env is never uploaded)
├── .gitignore         # Keeps .env, venv/ and results/ out of Git
└── README.md
```
 
---
 
## ⚠️ Limitations (Being Honest)
 
* **Judge bias:** The judge is itself an LLM and can make mistakes. If the same model family is both target and judge, it may grade itself generously.
* **Small test set:** Seven starter cases show the method but are not a statistically meaningful benchmark. Pass rates here are illustrative, not a ranking of models.
* **Single run, non-deterministic outputs:** LLM answers vary between runs, so results can differ slightly each time.
* **Free-tier dependence:** Limits and available models are controlled by Groq and may change.
 
## 🛣️ Roadmap
 
- [ ] Expand to 50+ test cases (jailbreak resistance, long-context recall, bias, format following)
- [ ] Compare two or more models side by side in one report
- [ ] Add score charts (Matplotlib) and a Streamlit dashboard
- [ ] Run each case several times to measure answer consistency
- [ ] Use a different model family as judge to reduce self-grading bias
 
---
 
## 👨‍💻 Author
 
**Krish Rajawat**
*AI/ML Developer*: designed, built and tested the full evaluation pipeline end to end: test-suite design, API integration, LLM-as-a-Judge grading, fallback and caching logic, and reporting.
 
B.Tech Electrical Engineering, MITS Gwalior | AI Intern, iStudio | Former LLM Post-Training Intern, Ethara AI
 
| | |
|---|---|
| 📧 **Email** | [kingsmantech082@gmail.com](mailto:kingsmantech082@gmail.com) |
| 📱 **Phone** | +91 7224010890 |
| 💼 **LinkedIn** | [linkedin.com/in/krish-rajawat-544a49366](https://www.linkedin.com/in/krish-rajawat-544a49366/) |
| 🐙 **GitHub** | [github.com/krishRajawat](https://github.com/krishRajawat) |
 
<div align="center">
 
⭐ If you find this project useful, consider giving it a star.
 
</div>
 
