# REQ-SCRABBLE-AI-CHALLENGE-001: AI Challenge Decision Engine

## CCABDD Governance

Human owns: intent (front) + reality judgment (back).
AI owns: enforcement (middle).
Neither crosses the boundary.

Human MUST confirm real-world effect matches intent.
AI MAY NOT infer success from metrics.

Full Actor Responsibility Model: →serena:ccabdd-manifesto

---

## 1. Intent Traceability
- **Source Prose**:
  > "we need to give the ai the ability to challenge. without it i am able to simply play all my tiles"
  >
  > "part of what makes scrabble fun is bluffing and getting away with words that sound and look correct but aren't. the ai needs to simulate this. design a formula by which the ai has to 'think' about whether challenging is WORTH it. If it is 'obvious' the word is nonsense, challenge immediately. If the word 'sounds' right or is phonetically correct evaluate the potential score impact. If the ai is winning it may not care to challenge. if it is behind it will be more likely to."
- **Our Understanding**: Close the game balance loophole where humans can play gibberish with impunity. The AI evaluates each human-played word using a multi-factor decision engine (dictionary membership, phonetic plausibility, score impact, game pressure) and decides whether to challenge — with enough randomness to make bluffing a viable and fun strategy.
- **Ambiguity Score**: 1 (algorithm approved, integration points clear from codebase)

## 2. The Actor Matrix
| Actor | Permission Level | Prohibited Actions |
|:------|:-----------------|:-------------------|
| AI (ChallengeDecisionEngine) | Evaluate human words, decide to challenge, trigger API call | Must NOT pre-check API during evaluation; must NOT challenge when game_over; must NOT challenge AI's own words |
| Human Player | Play words (including bluffs), observe AI challenge results | Cannot prevent AI from challenging |
| Free Dictionary API | Validate word existence (200=valid, 404=bogus) | External service — no control over availability |
| Frontend (index.html) | Display AI challenge animation, results, score changes | Must NOT allow human interaction during AI challenge evaluation |

## 3. The State Transition

### 3A: AI Does NOT Challenge (normal flow)
- **Initial State ($S_0$)**: Human word scored and added to history; `execute_ai_turn` not yet called
- **Transformation**: AI evaluates `should_challenge()` → returns False → `execute_ai_turn()` proceeds normally
- **Terminal State ($S_1$)**: Both human and AI words in history; scores updated; next human turn

### 3B: AI Challenges Successfully (word is bogus)
- **Initial State ($S_0$)**: Human word scored (tentatively); tiles consumed from rack; new tiles drawn
- **Transformation**: AI evaluates → challenge_score >= 0.6 → API returns 404 → reverse human play → AI plays normally
- **Terminal State ($S_1$)**: Human word removed from score, marked strikethrough in history; tiles returned to bag (NOT rack); human rack restored to pre-play state minus drawn tiles plus returned tiles; AI word in history; next human turn

### 3C: AI Challenge Fails (word is valid)
- **Initial State ($S_0$)**: Human word scored; `execute_ai_turn` not yet called
- **Transformation**: AI evaluates → challenge_score >= 0.6 → API returns 200 → AI loses turn
- **Terminal State ($S_1$)**: Human word stands with "Valid" badge + definition; AI turn skipped; next human turn

### 3D: AI Challenge Inconclusive (API error/timeout)
- **Initial State ($S_0$)**: Human word scored; `execute_ai_turn` not yet called
- **Transformation**: AI evaluates → challenge_score >= 0.6 → API error/timeout → no change
- **Terminal State ($S_1$)**: Human word stands (no badge); AI plays normally; game continues

## 3.5 Integration Specification

### Dependency Graph
```
ChallengeDecisionEngine DEPENDS ON dictionary (set) for bigram table + membership check
ChallengeDecisionEngine DEPENDS ON game_state for scores (ai_score, human_score)
/api/play-word DEPENDS ON ChallengeDecisionEngine for challenge decision
/api/play-word DEPENDS ON check_dictionary_api() for API validation (existing)
/api/play-word DEPENDS ON execute_ai_turn() for AI play (existing)
Frontend (playWord) DEPENDS ON response.ai_challenge field for animation
```

### Control Flow Requirements (Sequencing Specs)
| ID | Caller | Must Invoke | Temporal Constraint | Breaks If Missing |
|----|--------|-------------|---------------------|-------------------|
| SEQ-AIC-1 | app.py module init | ChallengeDecisionEngine(DICTIONARY) | DURING module load, AFTER load_dictionary() | Engine not available for challenge decisions |
| SEQ-AIC-2 | play_word() | engine.should_challenge(word, score, ai_score, human_score) | AFTER human word scored (line 436), BEFORE execute_ai_turn() (line 440) | AI never evaluates challenges |
| SEQ-AIC-3 | play_word() | check_dictionary_api(word) | ONLY IF should_challenge returns True | Challenge decision made but never verified |
| SEQ-AIC-4 | play_word() | reverse_human_play(game_state, word, word_score) | ONLY IF API returns 404 (bogus) | Bogus word stands, score not reversed |
| SEQ-AIC-5 | play_word() | execute_ai_turn(game_state) | AFTER challenge resolution, ONLY IF AI did not lose turn | AI plays after losing challenge = broken turn mechanics |
| SEQ-AIC-6 | play_word() | skip execute_ai_turn | ONLY IF AI challenge fails (API 200) | AI gets turn despite losing challenge |
| SEQ-AIC-7 | Frontend playWord() | showAiChallenge(data) | AFTER receiving response with ai_challenge field, BEFORE showing AI word | User doesn't see AI challenge happening |

### Integration Points Checklist
| ID | Source | Target | Handoff Data | Contract Clause |
|----|--------|--------|-------------|-----------------|
| IP-AIC-1 | Module init | ChallengeDecisionEngine.__init__ | DICTIONARY set (190,305 words) | SEQ-AIC-1 |
| IP-AIC-2 | play_word() | engine.should_challenge() | (word, word_score, ai_score, human_score) | SEQ-AIC-2 |
| IP-AIC-3 | should_challenge() → True | check_dictionary_api() | word string | SEQ-AIC-3 |
| IP-AIC-4 | API 404 result | reverse_human_play() | game_state, word, word_score | SEQ-AIC-4 |
| IP-AIC-5 | play_word() response | Frontend playWord() | ai_challenge object in JSON | SEQ-AIC-7 |

### Lifecycle Paths
| Component | INIT (created/started by) | CLEANUP (stopped/released by) |
|-----------|--------------------------|-------------------------------|
| ChallengeDecisionEngine | app.py module load, after DICTIONARY loaded | None needed (stateless after init, bigram table is read-only) |
| Bigram frequency table | ChallengeDecisionEngine.__init__._build_bigram_table() | Immutable dict, GC'd with engine |

## 4. Hard Invariants (The "Never" List)
| ID | Category | Invariant |
|----|----------|-----------|
| INV-AIC-1 | Fairness | AI MUST NOT pre-check Free Dictionary API before deciding to challenge (the decision is separate from the verification) |
| INV-AIC-2 | Game Balance | AI challenge uses ONLY information available to a human player: dictionary knowledge + phonetic intuition + game state |
| INV-AIC-3 | Atomicity | If AI challenge succeeds (bogus): score reversal + tile return + word history update + AI normal turn ALL happen or NONE happen |
| INV-AIC-4 | Turn Mechanics | Failed AI challenge (word valid) = AI loses its turn (no execute_ai_turn) |
| INV-AIC-5 | Turn Mechanics | Successful AI challenge (word bogus) = AI plays normally after reversal |
| INV-AIC-6 | Turn Mechanics | Inconclusive AI challenge (API error) = AI plays normally, no state change |
| INV-AIC-7 | Scope | AI ONLY challenges human-played words (never its own, never pass actions) |
| INV-AIC-8 | Algorithm | Phonetic plausibility computed from bigram frequency (60%) + vowel ratio (20%) + consonant clusters (20%) |
| INV-AIC-9 | Algorithm | Challenge threshold = 0.6 |
| INV-AIC-10 | Algorithm | Random noise bounded to ±0.08 (uniform) |
| INV-AIC-11 | Algorithm | "Not paying attention" skip = 3% probability |
| INV-AIC-12 | Algorithm | "Second-guessing" known word = 2% probability |
| INV-AIC-13 | Tile Management | On successful AI challenge: played tiles go to BAG as penalty. Human does NOT get tiles back on rack. Human keeps any drawn tiles. Tile loss IS the penalty. |
| INV-AIC-14 | Score Safety | Score reversal = exact word_score subtracted from human_score; human_score MAY go negative |
| INV-AIC-15 | UX | Frontend shows AI challenge animation BEFORE showing AI's word play |
| INV-AIC-16 | Contract Amendment | INV-CH-6 in challenge_contract.py ("Human-only") MUST be updated to "Both players can challenge" |

## 5. High-Entropy Zones (Adjudicated)
| Zone | Question | Resolution | Decided By |
|------|----------|------------|------------|
| Tile Restoration | On successful AI challenge, does human get tiles back on rack? | NO. Losing tiles is part of the penalty. Played tiles go to bag. Human keeps any newly-drawn tiles. Net effect: human rack = original minus played tiles plus drawn tiles; played tiles in bag. This is an intentional penalty — playing bogus words costs you tiles. AMENDED 2026-02-15 per user directive. | User Decision |
| API Timeout | Same 3-second timeout as human challenge? | Yes, same check_dictionary_api() function with same timeout | Design Decision |
| Animation Timing | How long does AI "think" before challenging? | 1-2 second delay in frontend (simulates thinking). Instant if AI doesn't challenge. | Design Decision |
| First-Word Edge | Can AI challenge the very first word of the game? | Yes — there's no reason to exclude it. The algorithm handles it naturally. | Design Decision |
| Dictionary-in-word false negative | What if a real word isn't in dictionary.txt? | The AI challenges (Path B), API returns 200, AI loses turn. This is fair — the AI was wrong. Mirrors real Scrabble where a player might challenge a word they don't know. | Design Decision |

## 5.5 Rejected Alternatives
| Decision | Alternative Considered | Why Rejected |
|----------|----------------------|--------------|
| Multi-factor algorithm with randomness | Always challenge non-dictionary words | No fun — eliminates bluffing entirely |
| Multi-factor algorithm with randomness | Never challenge (status quo) | Broken — humans play gibberish freely |
| Bigram-based phonetic analysis | ML-based word embedding similarity | Requires ML libraries, over-engineered for a game |
| ±0.08 noise range | No randomness (deterministic) | Same bluff always succeeds or fails — predictable, unfun |
| 3% inattention rate | 0% inattention | AI never makes mistakes — feels robotic |
| Separate /api/ai-challenge endpoint | Integrate into /api/play-word response | Extra round-trip adds latency; challenge is part of the play flow |

## 6. Tool/API Interface Summary
| Interface | Purpose | Mutates State? | Called By | Triggered When |
|-----------|---------|----------------|----------|---------------|
| ChallengeDecisionEngine.__init__(dictionary) | Build bigram table, store dictionary ref | NO (read-only after init) | app.py module load | ONCE at startup |
| engine.should_challenge(word, score, ai_score, human_score) | Decide whether to challenge | NO (pure function + random) | play_word() | Every human word play |
| engine.compute_phonetic_plausibility(word) | Score how "English" a word sounds | NO (pure function) | should_challenge() | When word not in dictionary |
| check_dictionary_api(word) | Verify word via Free Dictionary API | NO (external read) | play_word() | When should_challenge returns True |
| reverse_human_play(game_state, word, word_score) | Undo human word: subtract score, return tiles to bag | YES | play_word() | When API returns 404 |

## 6.5 Blocking Dependencies
| Unresolved Zone | Blocks |
|-----------------|--------|
| None | — |

## 7. Completion Promise (Ralph Loop Exit)
> "AI Challenge Decision Engine is complete when:
> 1. AI evaluates every human-played word and sometimes challenges non-dictionary words
> 2. Obvious nonsense (e.g., 'PGMUHSM') is ALWAYS challenged (challenge_score > 0.68 even with worst noise)
> 3. Plausible bluffs (e.g., 'GOTIAIR') are challenged ~40-60% of the time (borderline scores)
> 4. Dictionary words (e.g., 'QUIZ') are almost never challenged (<3% from second-guess mechanic)
> 5. AI challenges more aggressively when losing, less when winning
> 6. Successful AI challenge reverses human score and returns tiles to bag
> 7. Failed AI challenge causes AI to lose its turn
> 8. Frontend shows AI challenge animation with result before proceeding
> 9. Existing human challenge mechanic continues to work unchanged
> 10. INV-CH-6 updated from 'Human-only' to 'Both players can challenge'"
>
> A theater test would be: AI always challenges OR never challenges (ignoring the multi-factor algorithm). Or: asserting challenge_score > 0 instead of verifying factor contributions.

## 8. Contract Authority
**Authoritative Source**: `contracts/ai_challenge_contract.py` (NEW) + amendments to `contracts/challenge_contract.py`

```
REQUIREMENT_MANIFEST_AI_CHALLENGE.md (this file)
        ↓
contracts/ai_challenge_contract.py (NEW — engine contracts)
contracts/challenge_contract.py (AMENDED — INV-CH-6 update)
        ↓
tests/test_ai_challenge.py (NEW)
        ↓
challenge_engine.py (NEW — ChallengeDecisionEngine)
app.py (MODIFIED — integration into play_word)
templates/index.html (MODIFIED — AI challenge animation)
```

## 9. Revision History
| Date | Author | Change |
|------|--------|--------|
| 2026-02-15 | Human + AI | Initial manifest from req-elicit. Algorithm approved from /think deep-thinker session. |
