# AI QA Test Case Planner (`ai-qa-planner`)

An AI-powered QA test planning framework modeled after how a **Senior QA Engineer** works across the SDLC.  
Instead of generating noisy test cases from a single prompt, it enforces **zero-assumption human-in-the-loop gates**, owns its own **product memory**, and uses **editable QA skill checklists**.

## Core Architecture

```text
ai-qa-planner/
├── app.py                        # Streamlit browser UI (all 4 steps + memory/spec viewer)
├── pipeline/
│   ├── llm_cache.py              # Deterministic LLM client (temperature=0, retry, SHA-256 cache)
│   ├── step1_questions.py        # Gate 1: Zero-assumption parser + memory check
│   ├── step2_scenarios.py        # Gate 2: Strategy & high-level scenario matrix
│   ├── step3_test_cases.py       # Step 3: Expand approved scenarios → JSON & CSV
│   └── step4_eval.py             # Step 4: Automated 100-point QA evaluation scorecard
├── memory/
│   └── product_knowledge.json    # Shared product rules confirmed across features
├── skills/
│   ├── boundary_and_input.md     # Min/max, paste, trim, invalid inputs
│   ├── integration_api.md        # Timeouts, 5xx, retries, idempotency
│   ├── regression.md             # Blast-radius checks on existing flows
│   └── security.md               # Injection, rate limits, auth/IDOR, masking
├── features/
│   └── <feature_name>/           # Isolated spec, questions, scenarios, CSV & eval per feature
├── .env                          # Local API key & model config (ignored by Git)
└── requirements.txt              # Python dependencies