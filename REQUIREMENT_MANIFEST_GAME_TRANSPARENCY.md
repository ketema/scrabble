# REQ-SCRABBLE-TRANSPARENCY-001: Game Transparency & Fairness

## CCABDD Governance

Human owns: intent (front) + reality judgment (back).
AI owns: enforcement (middle).
Neither crosses the boundary.

Human MUST confirm real-world effect matches intent.
AI MAY NOT infer success from metrics.

**Meta-observation (User, 2026-02-16)**: "Ambiguity score of zero does not prevent
bugs or inconsistencies as we have just shown. This highlights the need for human
involvement in verifying the real world end state matches original intent."

Full Actor Responsibility Model: →serena:ccabdd-manifesto

---

## 1. Intent Traceability
- **Source Prose**:
  > Finding 4 (Scoring): "Some high-value words like QUERNS (+35), JETE (+27).
  > That's plausible depending on bonuses. But we have no board multipliers.
  > Since this is rack-only play (no board rendering shown) so if board
  > multipliers are not visualized, that's a transparency issue. From a CCABDD
  > standpoint: Scoring must be explainable. Right now it isn't."
  >
  > Finding 5 (Endgame): "At the end of the game it says 'Both players passed.
  > Game over!' But Tiles Remaining: 0. Were final rack penalties applied? If
  > not, that's a rules deviation. We do have a simplified game, but we need to
  > review our rules."
  >
  > Finding 6 (AI Rack): "AI rack not visible → unverifiable legality. AI Could
  > Potentially: Play words not from rack (not visible to user), Reuse tiles
  > (no visible enforcement), Ignore rack size limit. Because there's no visible
  > trace of: AI rack, Tile consumption, Letter accounting."
  >
  > Finding 7 (Game State): "No indication of consecutive pass counter, deadlock
  > detection."
  >
  > On scoring: "Any bonuses should be equally available to ALL players. The
  > difficulty is determined by the algorithm by which the AI chooses its words.
  > This is already correct."
  >
  > On triple bonus: "Actually let's remove this random bonus. When/if we
  > implement a board, then bonuses will be applied."
  >
  > On difficulty: Merge Expert into Hard. "Easy/Medium/Hard is sufficient."
  >
  > On AI rack: "The player SHOULD NOT see the tiles of the AI player. In real
  > scrabble players do not see each others tiles. However player CAN see the
  > BACK of each other's tiles and can count the NUMBER of tiles that each
  > player has. This provides transparency into the bag count and the number
  > of letters that the AI has and can play. So the UI must show a rack with
  > blank tile backs and the animation should change to the tiles flipping and
  > revealing themselves when the AI plays and the tiles should have their point
  > values displayed."
  >
  > On rack penalty: "Yes, implement penalties. Deduct only."
  >
  > On challenge transparency (Finding 3): POSTPONED — "the UI does attempt to
  > do this currently. I believe the issue is in the error state. I think a real
  > world error occurred that we did not account for. This issue needs more
  > testing before we change anything. Postpone it for now."

- **Our Understanding**: Make the game transparent and fair. Remove hidden scoring
  advantages (triple bonus). Show score breakdowns. Show the AI's rack as face-down
  tiles that flip to reveal on play. Implement standard endgame rack penalties. Show
  game state (pass count). Merge Expert difficulty into Hard since triple removal
  makes them identical.
- **Ambiguity Score**: 0 (all zones adjudicated by user with verbatim decisions)

## 2. The Actor Matrix
| Actor | Permission Level | Prohibited Actions |
|:------|:-----------------|:-------------------|
| Human Player | Play words, see own rack, see AI tile count (face-down), see score breakdowns, see endgame penalties | Cannot see AI tile letters (only backs) |
| AI Player | Play words from rack, display face-down tiles, flip-reveal on play | Must NOT use scoring formula different from human |
| Backend (app.py) | Score words, calculate penalties, track game state | Must NOT apply hidden bonuses; Must NOT omit ai_rack count from response |
| Frontend (index.html) | Display racks, animations, score breakdowns, game state | Must NOT show AI tile faces before play; Must NOT hide penalty calculation |

## 3. The State Transitions

### 3A: Score Breakdown Display (every word play)
- **Initial State ($S_0$)**: Word played, score calculated as sum of letter values
- **Transformation**: Response includes letter-by-letter breakdown; frontend displays breakdown
- **Terminal State ($S_1$)**: User sees "Q(10) U(1) E(1) R(1) N(1) S(1) = 15" for both human and AI words

### 3B: AI Rack Display (persistent)
- **Initial State ($S_0$)**: Game starts; AI draws 7 tiles; human sees nothing about AI rack
- **Transformation**: Response includes ai_rack_count; frontend renders face-down tiles
- **Terminal State ($S_1$)**: AI player area shows N face-down tiles matching actual ai_rack length

### 3C: AI Play Animation (on AI turn)
- **Initial State ($S_0$)**: AI rack shows N face-down tiles; AI has chosen a word
- **Transformation**: Face-down tiles flip one-by-one revealing letters + point values; consumed tiles removed from face-down display; new tiles drawn appear face-down
- **Terminal State ($S_1$)**: AI rack shows updated count of face-down tiles; played word visible with score breakdown in history

### 3D: Endgame Rack Penalty
- **Initial State ($S_0$)**: Game over triggered (consecutive passes); both players have remaining tiles
- **Transformation**: Calculate penalty per player = sum(LETTER_POINTS[tile] for tile in remaining_rack); subtract from each player's score
- **Terminal State ($S_1$)**: Final scores = raw_scores - rack_penalties; game over screen shows penalty breakdown; both racks revealed face-up

### 3E: Difficulty Level Simplification
- **Initial State ($S_0$)**: 4 difficulty levels (Easy/Medium/Hard/Expert); Expert uses tripled_score
- **Transformation**: Remove Expert; Hard becomes highest difficulty; all difficulties use score_word() only
- **Terminal State ($S_1$)**: 3 difficulty levels (Easy/Medium/Hard); no hidden scoring mechanics

## 3.5 Integration Specification

### Dependency Graph
```
Frontend score display DEPENDS ON backend score_breakdown field in responses
Frontend AI rack DEPENDS ON backend ai_rack_count field in responses
Frontend flip animation DEPENDS ON backend ai_word field + ai_rack_count update
Endgame penalty DEPENDS ON game_state["human_rack"] + game_state["ai_rack"] + LETTER_POINTS
Game over screen DEPENDS ON penalty calculation fields in response
Difficulty selector DEPENDS ON backend DIFFICULTY_STRATEGIES mapping (remove "expert")
```

### Control Flow Requirements (Sequencing Specs)
| ID | Caller | Must Invoke | Temporal Constraint | Breaks If Missing |
|----|--------|-------------|---------------------|-------------------|
| SEQ-GT-1 | play_word() | score_word(word) | For human word scoring (NOT tripled_score) | Hidden bonus applied |
| SEQ-GT-2 | play_word() response | include score_breakdown | WITH every word play response | Score unexplainable |
| SEQ-GT-3 | play_word() response | include ai_rack_count | WITH every response | AI rack not updatable |
| SEQ-GT-4 | pass_turn() response | include ai_rack_count | WITH every response | AI rack not updatable after pass |
| SEQ-GT-5 | game_over handler | calculate_rack_penalty(game_state) | BEFORE building final response | Penalties not applied |
| SEQ-GT-6 | game_over handler | include penalty_breakdown | WITH game over response | Penalties not transparent |
| SEQ-GT-7 | Frontend playWord() | renderScoreBreakdown(data) | AFTER receiving response, BEFORE updating history | Score not explained |
| SEQ-GT-8 | Frontend showAiTurn() | flipRevealAnimation(word) | DURING AI word display, REPLACING current tile-append animation | AI tiles not flipped |
| SEQ-GT-9 | Frontend showGameOver() | renderRackPenalty(data) | DURING game over display | Penalties not shown |
| SEQ-GT-10 | app.py module init | Remove "expert" from DIFFICULTY_STRATEGIES | DURING module load | Expert still available |

### Integration Points Checklist
| ID | Source | Target | Handoff Data | Contract Clause |
|----|--------|--------|-------------|-----------------|
| IP-GT-1 | play_word() | Frontend playWord() | score_breakdown: [{letter, points}...] | SEQ-GT-2 |
| IP-GT-2 | play_word() / pass_turn() / start_game() | Frontend | ai_rack_count: int | SEQ-GT-3/4 |
| IP-GT-3 | execute_ai_turn() | Frontend showAiTurn() | ai_word + updated ai_rack_count | SEQ-GT-8 |
| IP-GT-4 | game_over handler | Frontend showGameOver() | human_penalty, ai_penalty, human_remaining_tiles, ai_remaining_tiles | SEQ-GT-5/6 |
| IP-GT-5 | DIFFICULTY_STRATEGIES | start_game() UI | ["easy", "medium", "hard"] (no "expert") | SEQ-GT-10 |

### Lifecycle Paths
| Component | INIT (created/started by) | CLEANUP (stopped/released by) |
|-----------|--------------------------|-------------------------------|
| Score breakdown | Computed per word in play_word() | Displayed then stored in word_history |
| AI rack display | Created on game start with ai_rack_count tiles | Cleared on new game |
| Rack penalty | Computed once at game_over | Displayed in game over screen |
| Difficulty options | Rendered from backend difficulty list on page load | N/A (static) |

## 4. Hard Invariants (The "Never" List)
| ID | Category | Invariant |
|----|----------|-----------|
| INV-GT-1 | Scoring Fairness | ALL players use identical scoring formula: score_word() = sum of letter values. No hidden bonuses. |
| INV-GT-2 | Scoring Transparency | Every word score MUST be decomposable into visible letter-by-letter values that sum to the displayed total |
| INV-GT-3 | AI Rack Privacy | AI tile LETTERS must NOT be visible to human before AI plays them |
| INV-GT-4 | AI Rack Countability | AI tile COUNT must ALWAYS be visible to human (face-down tile display) |
| INV-GT-5 | AI Rack Accuracy | Face-down tile count MUST equal actual len(game_state["ai_rack"]) at all times |
| INV-GT-6 | Endgame Penalty | Final score = raw_score - sum(LETTER_POINTS[tile] for tile in remaining_rack) |
| INV-GT-7 | Penalty Transparency | Rack penalty calculation MUST be visible in game over screen |
| INV-GT-8 | Difficulty Honesty | No difficulty level may use a scoring formula different from score_word() |
| INV-GT-9 | State Visibility | Consecutive pass count MUST be inferable from game UI (either explicit counter or pass indicators in word history) |
| INV-GT-10 | Animation Integrity | AI tile flip animation MUST reveal the ACTUAL letters from the AI's rack, not arbitrary letters |

## 5. High-Entropy Zones (Adjudicated)
| Zone | Question | Resolution | Decided By |
|------|----------|------------|------------|
| Triple Bonus | Remove, keep for all, or keep for AI? | REMOVE entirely. Board bonuses will come with board implementation. | User Decision |
| Expert Difficulty | What differentiates Expert from Hard without triple? | MERGE — remove Expert level entirely. Easy/Medium/Hard sufficient. | User Decision |
| AI Rack Visibility | Full rack, count only, or revealed after play? | Face-down tile backs. Count visible. Tiles flip to reveal on AI play. Point values shown. | User Decision |
| Endgame Penalty | Deduct only, deduct+transfer, or no penalty? | Deduct only. Each player loses sum of remaining tile values. | User Decision |
| Endgame Rack Reveal | Show final racks? | Yes — both racks revealed face-up at game end to verify penalty. | Design Decision |
| Score Breakdown Format | How to show breakdown? | Letter-by-letter: "Q(10) U(1) E(1) R(1) N(1) S(1) = 15" | Design Decision |
| Pass Counter Display | Explicit counter or implicit? | Show pass indicators in word history ("Human passed", "AI passed") + pass count in game state area | Design Decision |
| Challenge Transparency | Fix ACUTT error display? | POSTPONED — needs more testing to understand root cause before changing code | User Decision |

## 5.5 Rejected Alternatives
| Decision | Alternative Considered | Why Rejected |
|----------|----------------------|--------------|
| Remove triple bonus | Apply triple to both players | User: "remove this random bonus. When/if we implement a board, then bonuses will be applied" |
| Remove triple bonus | Keep for AI only as difficulty lever | User: "bonuses should be equally available to ALL players" |
| Deduct-only penalty | Deduct + transfer to opponent | Simpler rule, sufficient for our game |
| Face-down AI rack | Full rack visibility | User: "In real scrabble players do not see each others tiles" |
| Face-down AI rack | Count badge only | User explicitly described face-down tile visual with flip animation |
| Merge Expert | Keep 4 levels, redesign Expert later | User: "Merge into one. Easy/Medium/Hard is sufficient" |

## 6. Tool/API Interface Summary
| Interface | Purpose | Mutates State? | Called By | Triggered When |
|-----------|---------|----------------|----------|---------------|
| score_word(word) | Calculate word score (letter values only) | NO | play_word(), execute_ai_turn() | Every word play |
| calculate_rack_penalty(rack) | Sum LETTER_POINTS for remaining tiles | NO | game_over handler | Game ends |
| play_word() response | Include score_breakdown + ai_rack_count | NO (response field) | Frontend | Every human word play |
| pass_turn() response | Include ai_rack_count | NO (response field) | Frontend | Every pass |
| start_game() response | Include ai_rack_count + difficulty options | NO (response field) | Frontend | Game start |
| showAiTurn(word) | Flip-reveal animation + score breakdown | NO (display only) | Frontend playWord() | AI plays word |
| showGameOver(data) | Display penalties + final racks | NO (display only) | Frontend | Game ends |

## 6.5 Blocking Dependencies
| Unresolved Zone | Blocks |
|-----------------|--------|
| None | — |

## 6.6 Disconnect Matrix (Constitutional Refactor)

This matrix records the delta between **current behavior** (what the system does now)
and **desired behavior** (what the system should do per adjudicated requirements).
Each row is a refactoring obligation. The disconnect column names the specific gap
that contracts must close and tests must verify.

| ID | Domain | Current Behavior (Actual) | Desired Behavior (Target) | Disconnect | Affected Files | Invariant |
|----|--------|--------------------------|--------------------------|------------|---------------|-----------|
| DM-1 | Scoring Formula | AI Expert uses `tripled_score()` = base + 2×max_letter (app.py:231, :37). Human uses `score_word()` = sum of letter values. **Asymmetric scoring.** | ALL players use `score_word()` only. No tripled_score in any scoring path. | AI has hidden scoring advantage via `find_highest_scoring_word_with_triple()`. Human cannot access same formula. Scores are unexplainable to user. | app.py:37 (DIFFICULTY_STRATEGIES), app.py:231 (hard/expert branch), scrabble.py (tripled_score fn) | INV-GT-1, INV-GT-8 |
| DM-2 | Difficulty Levels | 4 levels: Easy/Medium/Hard/Expert. Expert mapped to `find_highest_scoring_word_with_triple`. (app.py:37, index.html:667) | 3 levels: Easy/Medium/Hard. Expert removed entirely. | Expert is functionally identical to Hard after triple removal. Dead option pollutes UI and backend. | app.py:37 (remove "expert" key), index.html:667 (remove `<option value="expert">`), app.py:231 (remove expert branch) | INV-GT-8 |
| DM-3 | Score Visibility | Word history shows "+15" total only. No letter-by-letter decomposition in response or UI. `score_breakdown` field does not exist. | Every word in history shows breakdown: "Q(10) U(1) E(1) R(1) N(1) S(1) = 15". Response includes `score_breakdown` array. | Score is opaque. User cannot verify total matches letter values. No way to detect if hidden bonus was applied. | app.py (play_word response, execute_ai_turn), index.html (word history rendering, AI word display) | INV-GT-2 |
| DM-4 | AI Rack Privacy | AI rack completely invisible. `POST-NEW-9: ai_rack not in response` enforced in ALL endpoints: start_game (app.py:362), play_word (app.py:549), pass_turn (app.py:643), game_state (app.py:686). | AI rack COUNT visible via `ai_rack_count` field. AI tile LETTERS remain hidden. Frontend renders face-down tiles. | Human cannot verify AI has tiles, cannot count them, cannot verify word was formable. No transparency into tile economy. | app.py (all response builders — add ai_rack_count), index.html (AI player area — add face-down rack) | INV-GT-3, INV-GT-4, INV-GT-5 |
| DM-5 | AI Play Animation | `showAiTurn()` (index.html:1119-1141): Shows "AI is thinking..." 1500ms, then appends letter tiles one-by-one via `createTile()`. Tiles appear from nothing. | AI play animates as tile FLIP: face-down tiles rotate to reveal letters with point values. Consumed tiles removed from face-down rack. New draws appear face-down. | Animation doesn't connect to AI rack visual. Tiles materialize rather than flipping from rack. No visual proof that played tiles came from AI's rack. | index.html (showAiTurn function — replace append with flip-reveal) | INV-GT-10 |
| DM-6 | Endgame Penalty | Game ends via consecutive passes only (app.py:610-613, :638-641). Final scores = raw accumulated scores. NO rack penalty deduction. `calculate_rack_penalty()` does not exist. | Final score = raw_score - sum(LETTER_POINTS[tile] for tile in remaining_rack). Both racks revealed face-up at game end. Penalty breakdown shown. | Final scores may not reflect true winner. Player with many tiles remaining is not penalized. Endgame is strategically incomplete. | app.py (game_over handlers in play_word, pass_turn), scrabble.py or app.py (new calculate_rack_penalty fn), index.html (showGameOver — add penalty display + rack reveal) | INV-GT-6, INV-GT-7 |
| DM-7 | Pass Visibility | `consecutive_passes` tracked in backend (app.py:348, :607, :637) but NOT in any response. Frontend shows "AI passed" in message but no history entry. No pass counter visible. | Pass actions visible in word history ("Human passed", "AI passed"). Consecutive pass count inferable from UI. | User cannot see pass pattern that leads to game end. "Both players passed. Game over!" appears with no buildup or explanation. | app.py (pass_turn response — include consecutive_passes or pass entry in word_history), index.html (word history rendering for pass entries) | INV-GT-9 |
| DM-8 | AI Score Path | `execute_ai_turn()` at app.py:231-237: Expert uses `(word, score) = result` from `find_highest_scoring_word_with_triple()`. Hard uses same. Easy/Medium use `score_word(result)`. Two code paths for scoring. | Single code path: ALL difficulties return word string, score computed via `score_word()`. No tuple-returning strategy. | Two scoring paths create maintenance burden and divergence risk. Expert path bypasses `score_word()` entirely, using pre-computed tripled score. | app.py:208-237 (execute_ai_turn scoring branch), scrabble.py (strategy function return types) | INV-GT-1 |

### Disconnect Summary
- **Scoring disconnects** (DM-1, DM-3, DM-8): 3 related gaps — hidden formula, invisible breakdown, divergent code paths
- **Visibility disconnects** (DM-4, DM-5, DM-7): 3 related gaps — AI rack invisible, animation disconnected from rack, passes invisible
- **Rules disconnects** (DM-6): 1 gap — missing endgame penalty
- **Configuration disconnect** (DM-2): 1 gap — dead difficulty level

### Contract Obligations (from Disconnect Matrix)
Each DM-N maps to contract clauses that MUST exist before tests are written:
- DM-1 → PRE/POST for score_word usage in ALL scoring paths
- DM-2 → POST for difficulty options returned by start_game
- DM-3 → POST for score_breakdown field in play_word/AI responses
- DM-4 → POST for ai_rack_count in ALL endpoint responses
- DM-5 → UX contract for flip-reveal animation behavior
- DM-6 → PRE/POST/INV for calculate_rack_penalty + game_over amendment
- DM-7 → POST for pass entries in word_history + consecutive_passes visibility
- DM-8 → INV for single scoring code path (no tuple branch)

## 7. Completion Promise (Ralph Loop Exit)
> "Game Transparency is complete when:
> 1. ALL word scores use score_word() only — no tripled_score anywhere in scoring path
> 2. Every word in history shows letter-by-letter score breakdown that sums to displayed total
> 3. AI player area shows face-down tiles matching actual ai_rack length
> 4. When AI plays, tiles flip one-by-one revealing letters with point values
> 5. After AI turn, consumed tiles removed from face-down display, new draws appear face-down
> 6. Game over deducts remaining rack values from each player's final score
> 7. Game over screen shows penalty breakdown (tiles remaining + value deducted per player)
> 8. Both racks revealed face-up at game end
> 9. Expert difficulty level removed — only Easy/Medium/Hard available
> 10. Pass actions visible in game UI (word history or state indicator)
> 11. Human scores and AI scores computed by identical formula
>
> A theater test would be: AI rack shows 7 face-down tiles but AI actually has 5
> (count mismatch). Or: score breakdown shows correct letters but total includes
> hidden bonus. Or: penalty shown as 0 but AI had tiles remaining."

## 8. Contract Authority
**Authoritative Source**: `contracts/game_transparency_contract.py` (NEW)

```
REQUIREMENT_MANIFEST_GAME_TRANSPARENCY.md (this file)
        ↓
contracts/game_transparency_contract.py (NEW)
        ↓
tests/test_game_transparency.py (NEW)
        ↓
scrabble.py (MODIFIED — remove tripled_score from scoring path)
app.py (MODIFIED — add score_breakdown, ai_rack_count, rack_penalty, remove expert)
templates/index.html (MODIFIED — AI rack visual, flip animation, score breakdown, penalty display)
```

## 9. Revision History
| Date | Author | Change |
|------|--------|--------|
| 2026-02-16 | Human + AI | Initial manifest from req-elicit. All zones adjudicated by user. |
