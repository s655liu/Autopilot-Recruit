# Autopilot Agent — Resume Screener & Interview Scheduler

**Track:** Track 4 — Autopilot Agent
**Model:** Qwen (via Qwen Cloud API)

## 1. Scope

**Scenario:** Resume Screener & Interview Scheduler

**Pipeline:**
Inbound resume → structured extraction → scoring against job requirement → decision routing (auto-approve / auto-reject / human review) → for approved candidates, draft scheduling email with proposed slots → human confirms → (mock) calendar event created.

Lock the job requirement to **one role** (e.g., "Backend Engineer, 3+ yrs, Python, distributed systems") so scoring logic doesn't need to generalize across roles.

## 2. Architecture

```
[Resume Input] → [Extractor Agent] → [Scorer Agent] → [Router]
                                                         ├─ auto-reject (low score, clear miss)
                                                         ├─ auto-advance (high score, clear fit)
                                                         └─ human review queue (ambiguous / low confidence)
                                                                 ↓ (human clicks approve/reject in UI)
[Approved Candidate] → [Scheduler Agent] → drafts email + proposes slots → [Human confirms] → calendar entry created
```

### Components
- **Extractor Agent** (Qwen call #1): resume text/PDF → structured JSON (name, years exp, skills, education, red flags)
- **Scorer Agent** (Qwen call #2): structured JSON + job req → score (0–100) + reasoning + confidence
- **Router** (plain code, not LLM): score/confidence thresholds decide auto-reject / auto-advance / human review — this is where "ambiguous input handling" is demonstrated
- **Scheduler Agent** (Qwen call #3): generates candidate-facing email + proposes time slots from a mock calendar
- **Human-in-the-loop UI**: queue view where a person sees flagged candidates + agent's reasoning, and approves/rejects
- **State store**: JSON file or SQLite table tracking each candidate's pipeline status and full decision log

## 3. Build Phases (~24hr hackathon)

### Phase 1 (hrs 0–4): Core pipeline, no UI
- Set up Qwen API calls for Extractor and Scorer
- Test on 5–10 sample resumes (mix of strong/weak/ambiguous fits)
- Get JSON output reliably structured (strict prompt + schema validation, retry on malformed output)

### Phase 2 (hrs 4–9): Routing logic + human-in-loop queue
- Build score-threshold router (e.g., <40 auto-reject, >80 auto-advance, 40–80 → human review)
- Build minimal UI (Streamlit fastest) showing:
  - Candidate list with status
  - For "needs review" candidates: resume summary + agent's score + reasoning + Approve/Reject buttons

### Phase 3 (hrs 9–14): Scheduler Agent + tool calls
- Scheduler Agent drafts email with proposed slots pulled from a mock calendar (list of open slots in code; real Calendar API is a stretch goal)
- On human approval, trigger email draft generation ("send" can just render text in UI unless real Gmail API integration is added)

### Phase 4 (hrs 14–18): Ambiguous input handling (key differentiator)
- Test with messy/adversarial resumes: contradictory dates, missing sections, non-standard formats, wrong-role resumes
- Ensure these are flagged to human review rather than silently mis-scored
- Add a confidence score from the Scorer Agent; route to human review whenever confidence is low, even if the score looks decisive

### Phase 5 (hrs 18–22): Polish + production-readiness signals
- Logging: every agent decision + reasoning stored, viewable in UI
- Error handling: malformed upload, LLM timeout/retry, duplicate candidate detection
- Metrics view: resumes processed, % auto-handled, % sent to human review, avg time saved vs. fully manual

### Phase 6 (hrs 22–24): Demo prep
- Prepare 3 canned resumes: obvious accept, obvious reject, ambiguous — walk through all three live
- Rehearse story: "here's where the agent acts alone, here's where it knows to stop and ask a human"

## 4. Judging Criteria Mapping

| Criterion | How it's demonstrated |
|---|---|
| Handle ambiguous inputs | Messy/contradictory resume routed to human review, not misclassified |
| Invoke external tools | Calendar lookup + email draft generation as real tool calls |
| Human-in-the-loop at critical points | Live approve/reject UI action during demo |
| Production-readiness over toy demo | Logging, error handling, metrics dashboard, structured state |

## 5. Tech Stack

- **Backend:** Python + FastAPI, or Streamlit for an all-in-one fast build
- **LLM:** Qwen via Qwen Cloud API for Extractor, Scorer, Scheduler agents
- **Storage:** SQLite or JSON file
- **UI:** Streamlit (fastest path to a working demo with tables/buttons)
- **Calendar/email:** mocked in code unless real API integration is added as stretch

## 6. Stretch Goals

- Real Google Calendar API integration for actual slot-checking
- Real email sending via SMTP/Gmail API
- Second workflow variant (e.g., customer inquiry → quote) to show the framework generalizes
- Bias/fairness check: log correlation between scores and protected attributes (name, school) as a responsible-AI note in the pitch

## 7. Demo Script

1. Show pipeline dashboard with candidates in various states
2. Walk through obvious-accept resume → auto-advanced, scheduling email drafted
3. Walk through obvious-reject resume → auto-rejected with reasoning shown
4. Walk through ambiguous resume → correctly routed to human review queue, show reasoning, click Approve, show scheduler kick in
5. Show metrics dashboard: throughput, % auto-handled, time saved