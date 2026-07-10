# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

**Autopilot Agent — Resume Screener & Interview Scheduler**, built for the Qwen hackathon, Track 4 (Autopilot Agent). Full design in `OUTLINE.md` — read it before making architectural changes.

The agent automates: resume intake → structured extraction → scoring against a fixed job requirement → routing (auto-reject / auto-advance / human review) → for approved candidates, drafting a scheduling email against a mock calendar → human confirmation → mock calendar entry.

## Locked Scope

- One job requirement only (Backend Engineer, 3+ yrs, Python, distributed systems). Do not generalize to multi-role support unless explicitly asked.
- Calendar and email are mocked (in-code data structures), not real API integrations, unless a stretch goal is explicitly requested.
- LLM provider is Qwen via Qwen Cloud API for every agent call — do not swap in another model provider.

## Architecture (do not restructure without asking)

```
Resume → Extractor Agent → Scorer Agent → Router (plain code, not LLM)
                                              ├─ auto-reject
                                              ├─ auto-advance → Scheduler Agent → human confirm → mock calendar entry
                                              └─ human review queue → human approve/reject → (approve → Scheduler Agent path)
```

- **Extractor Agent**: LLM call. Resume text → structured JSON (name, years experience, skills, education, red flags). Must validate output against a schema and retry on malformed JSON.
- **Scorer Agent**: LLM call. Structured JSON + job requirement → `{score: 0-100, confidence: 0-100, reasoning: string}`.
- **Router**: plain Python, no LLM call. Threshold logic (e.g. score <40 → reject, >80 → advance, else → human review). Low confidence always forces human review regardless of score.
- **Scheduler Agent**: LLM call. Drafts candidate email + proposes slots from the mock calendar data.
- **State store**: SQLite or JSON file tracking candidate status and the full decision log (every agent's reasoning, not just final outcome).

## Non-negotiable behaviors

- **Every LLM decision must be logged with its reasoning**, not just the final score/status. This is core to the "production-readiness" story for judging — don't strip logging out to simplify code.
- **Router logic stays in plain code**, not inside an LLM prompt. Keep routing thresholds easy to find and tune (constants at the top of the router module).
- **Ambiguous or malformed resumes must route to human review, not be silently guessed at.** If the Extractor Agent can't confidently parse a resume, that's a signal to route to review, not to force a best-effort score.
- **Human-in-the-loop steps require actual UI interaction** (approve/reject buttons), not just a print statement or auto-continue. This is the demoable proof point for the track.

## Build order (follow OUTLINE.md phases)

1. Extractor + Scorer agents working standalone against sample resumes (no UI yet)
2. Router + human review queue UI (Streamlit)
3. Scheduler agent + mock calendar/email tool calls
4. Stress-test with messy/adversarial resumes — confirm correct routing to human review
5. Logging, error handling, metrics dashboard
6. Demo prep with 3 canned resumes (obvious accept / obvious reject / ambiguous)

## Tech stack

- Python, Streamlit for UI (fastest path to a working demo)
- SQLite or JSON for state
- Qwen Cloud API for all agent calls
- No real Calendar/Gmail integration unless explicitly requested as a stretch goal

## When making changes

- Check `OUTLINE.md` before changing agent responsibilities, routing thresholds, or the overall pipeline shape.
- Prefer adding to the metrics/logging surface over removing it — judging criteria explicitly reward visible production-readiness signals (error handling, logs, metrics), not just a working happy path.
- If asked to add a new workflow (e.g. customer inquiry → quote), treat it as a stretch goal and keep it isolated from the core resume pipeline rather than merging logic.