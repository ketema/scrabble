# REQ-SCRABBLE-WEB-001: Scrabble Web UI for Real-World Testing

## CCABDD Governance

Human owns: intent (front) + reality judgment (back).
AI owns: enforcement (middle).
Neither crosses the boundary.

Human MUST confirm real-world effect matches intent.
AI MAY NOT infer success from metrics.

**INV-3**: No discretion. No judgment. Only state.
CONTRACT SHALL NOT execute unless ALL predicates evaluate to TRUE.

---

## 1. Intent Traceability
- **Source Prose**:
  > "serve up the app ui for real world testing"
  > "you may not build without requirements and contracts."
- **Our Understanding**: Build an interactive web application that exposes the Scrabble game engine (Tasks 1-7: 9 pure functions, 149 tests) for browser-based real-world testing. Human vs AI gameplay with selectable AI difficulty levels, using all existing functions without modification.
- **Ambiguity Score**: 0 (All zones resolved — ready for contracts)

## 2. The Actor Matrix
| Actor | Permission Level | Prohibited Actions |
|:------|:-----------------|:-------------------|
| Human Player | View own rack, play words, pass turn, start new game, select AI difficulty | View AI rack, modify bag directly, skip AI turn |
| AI Opponent | Play words from own rack using strategy function | Play invalid words, view human rack, refuse to play when valid word exists |
| Game Server (Flask) | Manage state, validate words, invoke scrabble.py functions | Expose AI rack to human, allow invalid words, modify scrabble.py |
| Browser (Frontend) | Display state, send actions via API | Compute scores locally, validate words locally, hold authoritative state |

## 3. The State Transition
- **Initial State ($S_0$)**: No game running. Flask server started, dictionary loaded.
- **Transformation**: Human starts new game -> Game loop (human turn, AI turn) until end condition
- **Terminal State ($S_1$)**: Game over screen showing final scores for both players, winner declared.

### Detailed State Machine
```
IDLE -> GAME_ACTIVE (on: new_game)
GAME_ACTIVE.HUMAN_TURN -> GAME_ACTIVE.AI_TURN (on: human plays word or passes)
GAME_ACTIVE.AI_TURN -> GAME_ACTIVE.HUMAN_TURN (on: AI plays word or passes)
GAME_ACTIVE -> GAME_OVER (on: both pass consecutively OR bag empty + no valid plays)
GAME_OVER -> IDLE (on: new_game)
```

## 3.5 Integration Specification

### Dependency Graph
- Flask App DEPENDS ON scrabble.py for ALL game logic (scoring, validation, drawing, strategy)
- Frontend JS DEPENDS ON Flask JSON API for ALL game state and actions
- GameState (server-side) DEPENDS ON create_bag(), draw_from_bag(), load_dictionary()
- Turn Execution DEPENDS ON score_word() for scoring, Counter for validation
- AI Turn DEPENDS ON find_highest_scoring_word() / find_valid_word() / find_longest_word() / find_highest_scoring_word_with_triple()

### Control Flow Requirements (Sequencing Specs)
| ID | Caller | Must Invoke | Temporal Constraint | Breaks If Missing |
|----|--------|-------------|---------------------|-------------------|
| SEQ-W1 | Flask /api/new-game | create_bag() + load_dictionary() + draw_from_bag(bag, 7) x2 | BEFORE returning game state to frontend | No tiles dealt, game cannot start |
| SEQ-W2 | Flask /api/play-word | Counter(word) <= Counter(rack) check | BEFORE scoring or updating state | Invalid words accepted |
| SEQ-W3 | Flask /api/play-word | word.lower() in dictionary check | BEFORE scoring or updating state | Non-dictionary words accepted |
| SEQ-W4 | Flask /api/play-word | score_word(word) | AFTER validation passes, BEFORE updating score | Score not calculated |
| SEQ-W5 | Flask /api/play-word | Remove used tiles from human rack | AFTER scoring | Tiles reused infinitely |
| SEQ-W6 | Flask /api/play-word | draw_from_bag(bag, len(word)) for refill | AFTER removing used tiles | Rack not replenished |
| SEQ-W7 | Flask /api/play-word | AI strategy function(ai_rack, dictionary) | AFTER human turn completes | AI never plays |
| SEQ-W8 | Flask /api/play-word | score_word(ai_word) + remove tiles + draw_from_bag | AFTER AI selects word | AI score not tracked |
| SEQ-W9 | Flask /api/pass | AI strategy function(ai_rack, dictionary) | AFTER recording human pass | AI turn skipped |

### Integration Points Checklist
| ID | Source (class.method) | Target (class.method) | Handoff Data | Contract Clause |
|----|----------------------|----------------------|-------------|-----------------|
| IP-W1 | Frontend fetch() | Flask /api/new-game | POST {} -> JSON {human_rack, ai_score, human_score, bag_remaining, game_over, ai_difficulty} | POST-WEB-1 |
| IP-W2 | Frontend fetch() | Flask /api/play-word | POST {word} -> JSON {valid, message, human_rack, human_score, ai_word, ai_score, bag_remaining, game_over} | POST-WEB-2 |
| IP-W3 | Frontend fetch() | Flask /api/pass | POST {} -> JSON {ai_word, ai_score, human_rack, bag_remaining, game_over, both_passed} | POST-WEB-3 |
| IP-W4 | Frontend fetch() | Flask /api/game-state | GET -> JSON {human_rack, human_score, ai_score, bag_remaining, game_over, current_turn, ai_difficulty} | POST-WEB-4 |
| IP-W5 | Frontend fetch() | Flask /api/set-difficulty | POST {difficulty} -> JSON {ai_difficulty} | POST-WEB-5 |
| IP-W6 | Flask route handler | scrabble.score_word() | word:str -> int | (existing contracts) |
| IP-W7 | Flask route handler | scrabble.create_bag() | () -> dict | (existing contracts) |
| IP-W8 | Flask route handler | scrabble.draw_from_bag() | (bag, n) -> list | (existing contracts) |
| IP-W9 | Flask route handler | scrabble.load_dictionary() | (path) -> set | (existing contracts) |
| IP-W10 | Flask route handler | scrabble.find_*() strategies | (rack, dict) -> tuple/None | (existing contracts) |

### Lifecycle Paths
| Component | INIT (created/started by) | CLEANUP (stopped/released by) |
|-----------|--------------------------|-------------------------------|
| Flask App | User runs `python app.py`, dictionary loaded at import time | Process termination (Ctrl+C) |
| GameState | Created on POST /api/new-game, stored as module-level dict | Overwritten on next new-game call |
| Tile Bag | create_bag() called in /api/new-game | Depleted during play; replaced on new game |
| AI Strategy | Selected at game start or via /api/set-difficulty | Persists for game duration |

## 4. Hard Invariants (The "Never" List)
| ID | Category | Invariant |
|----|----------|-----------|
| INV-W1 | Scoring | ALL scoring MUST use score_word() from scrabble.py — zero duplicate scoring logic in web layer |
| INV-W2 | Validation | ALL word validation MUST use Counter subset check + dictionary membership — no separate validation |
| INV-W3 | Dictionary | Dictionary MUST be loaded via load_dictionary() — same set used by find_* functions |
| INV-W4 | State Authority | Game state is server-authoritative — frontend displays only, NEVER computes game logic |
| INV-W5 | Tile Conservation | Total tiles (bag + human_rack + ai_rack + played) = 98 at all times |
| INV-W6 | AI Strategy | AI opponent MUST use existing find_* strategy functions — no new strategy logic |
| INV-W7 | Code Purity | Existing 9 scrabble.py functions MUST NOT be modified for the web UI |
| INV-W8 | Turn Order | Turns MUST alternate: human -> AI -> human -> AI (no skipping, no double turns) |
| INV-W9 | Information Hiding | AI rack MUST NOT be visible to human player via API or UI |

## 5. High-Entropy Zones (Adjudicated)
| Zone | Question | Resolution | Decided By |
|------|----------|------------|------------|
| AI Difficulty | Which strategy function for AI? | Selectable: Easy/Medium/Hard/Expert mapping to find_valid_word/find_longest_word/find_highest_scoring_word/find_highest_scoring_word_with_triple | Task 8 Discussion |
| Framework | Flask vs FastAPI vs other? | Flask (Python already in use, simplest for dojo) | Context (coding dojo simplicity) |
| Frontend | React/Vue vs vanilla? | Vanilla HTML/JS (no build step, dojo simplicity) | Context (coding dojo simplicity) |
| Persistence | Database vs in-memory? | Module-level variable (no DB, single game) | Context (coding dojo simplicity) |
| Triple Bonus | Show triple scoring in UI? | Yes, Expert mode uses find_highest_scoring_word_with_triple | Task 8 Discussion |
| End Game | When does game end? | Both pass consecutively OR bag empty and either player has no valid plays | Standard Scrabble rules |
| Pass Mechanic | What happens on pass? | AI still plays its turn; if both pass consecutively, game ends | Standard Scrabble rules |
| Rack Display | Show tile point values? | Yes, display letter + point value for each tile | UX clarity |
| Play Interaction | What does "play a word" mean in the UI? | Option D: Hybrid free-text with rack awareness. Human types words freely (preserving word-finding challenge). UI highlights consumed rack tiles in real-time as user types, with visual feedback for missing tiles (e.g., tile grays out when "used", red indicator if letter not available). Server remains authoritative validator on submit. | User (explicit choice over Options A/B/C) |
| 1a. Invalid letter feedback | What happens when user types a letter not in rack? | Red text on the typed character + shake animation on the input field | User |
| 1b. Duplicate letter highlighting | Which rack tile highlights when user has duplicates? | Left-most tile first. If user types same letter again, both highlight. | User |
| 1c. Highlight timing | When does rack highlighting trigger? | Full keystroke, onKeyUp event. No debounce. | User |
| 2a. AI turn timing | Does AI move appear instantly? | No — simulated thinking delay before AI move appears | User |
| 2b. AI move display | How is AI's word shown? | Animated tile placement (tiles appear one by one) | User |
| 3a. Game over announcement | Winner announcement format? | "You win!" / "AI wins!" / "It's a tie!" | User |
| 3b. Final score display | Score breakdown or just totals? | Full per-word breakdown AND final totals | User |
| 3c. Play again button | When does play again appear? | After 4-second delay (to allow scores to display), fade-in animation | User |
| 4a. Tile styling | How do rack tiles look? | Styled boxes (reference: image provided in earlier session as sample) | User |
| 4b. Score position | Where is score displayed? | Left sidebar | User |
| 4c. Responsiveness | Mobile support? | Desktop only | User |
| 5a. Turn indicator | How does user know whose turn it is? | Flip-flopping marker/tile: Human on bottom, AI on top. Visual flip on turn exchange. 2-player game layout. | User |
| 6. Flask port | What port? | Auto-detect: start at 5000, increment by 1 until available port found | User |

## 5.5 Rejected Alternatives
| Decision | Alternative Considered | Why Rejected |
|----------|----------------------|--------------|
| Flask | FastAPI | FastAPI adds async complexity unnecessary for synchronous game loop |
| Vanilla JS | React/Vue | Build step adds complexity, not needed for single-page dojo app |
| Module-level state | SQLite/Redis | Persistence unnecessary for testing; adds dependencies |
| Human vs AI | Human vs Human | AI opponent exercises more existing functions; HvH can be added later |
| Server-side state | Client-side state | Client-side violates INV-W4 (server authority); enables cheating |
| Option D (hybrid free-text) | Option A (plain text input) | No rack awareness — user submits blind, worse UX |
| Option D (hybrid free-text) | Option B (tile selection) | Removes typing freedom; more complex frontend for same game logic |
| Option D (hybrid free-text) | Option C (guided suggestions) | Removes word-finding challenge — "take the challenge" (user) |

## 6. Tool/API Interface Summary
| Interface | Purpose | Mutates State? | Called By | Triggered When |
|-----------|---------|----------------|----------|---------------|
| GET / | Serve HTML page | NO | Browser | Page load |
| POST /api/new-game | Initialize new game | YES (creates GameState) | Frontend JS | User clicks "New Game" |
| POST /api/play-word | Human plays a word | YES (racks, scores, bag) | Frontend JS | User submits word |
| POST /api/pass | Human passes turn | YES (AI plays, pass counter) | Frontend JS | User clicks "Pass" |
| GET /api/game-state | Get current state | NO | Frontend JS | After any action |
| POST /api/set-difficulty | Set AI difficulty | YES (strategy selection) | Frontend JS | User selects difficulty |

## 6.5 Blocking Dependencies
| Unresolved Zone | Blocks |
|-----------------|--------|
| None | All zones resolved |

## 7. Completion Promise (Ralph Loop Exit)
> "A human can open a browser at localhost, click 'New Game', see 7 tiles in their rack with point values, type a word and submit it, see the score update correctly (matching score_word output), watch the AI opponent respond with its own word and score, continue playing turns until the game ends (bag empty + no valid plays or both pass), and see a final score summary — all through the web interface, with ALL scoring and validation performed by the existing tested Scrabble engine functions (zero duplicate logic in web layer)."

## 8. Contract Authority
**Authoritative Source**: `contracts/web_ui_contract.py`

REQUIREMENT_MANIFEST_WEB_UI.md (this file)
        |
contracts/web_ui_contract.py
        |
tests/test_web_ui.py
        |
app.py + templates/index.html

## 9. Revision History
| Date | Author | Change |
|------|--------|--------|
| 2026-02-13 | Human + AI | Initial manifest from req-elicit |
