# REQ-SCRABBLE-001: Scrabble Word Game Engine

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
  > "orient yourself. feel the readme into /req-elicit and begin CCABDD for this problem"
  >
  > README.md: "This is a game where players attempt to create words from a set of letter tiles.
  > Different letters have different points allocated to them."
  > Tasks 1-7: score word, random rack, bag-based rack, find valid word, longest word,
  > highest scoring word, triple letter scoring.
  > Task 8: multiplayer discussion (not implementation).
  >
  > UI reference image: Scrabble tiles (beige squares, letter centered, point value bottom-right)
  > on dark background showing words CODING, THE, EXERCISE, GUARDIAN.
  > "I want a simple UI that shows tiles that form a word and the score underneath.
  > does not have to be the whole scrabble board, just tiles that can be randomly shuffled
  > to make a word and show the score"

- **Our Understanding**: Build a Scrabble word game engine in Python with 7 incremental tasks.
  Pure function library (TDD-tested), Flask REST API, and interactive HTML/CSS/JS frontend
  rendering tiles visually as shown in reference image. Each task gets its own
  contract → test → implement cycle.

- **Ambiguity Score**: 2 (Ready for contracts)

## 2. The Actor Matrix

| Actor | Permission Level | Prohibited Actions |
|:------|:-----------------|:-------------------|
| Player (via UI) | Draw tiles, shuffle rack, request word finding, view scores | Modify dictionary, change point values, manipulate bag directly |
| Game Engine (Python) | Score words, draw tiles, search dictionary, optimize | Mutate constants (LETTER_POINTS, TILE_DISTRIBUTION), produce non-deterministic scores |
| Flask API | Expose engine functions as REST endpoints, manage session state (bag) | Bypass engine functions, serve stale data, modify dictionary |
| Frontend (JS) | Render tiles, call API, display results | Compute scores locally (server is source of truth), modify game state directly |

## 3. The State Transition

### Task 1: Word Scoring
- **$S_0$**: A string representing a word (e.g., "GUARDIAN")
- **Transformation**: Sum point values of each letter
- **$S_1$**: Integer score (e.g., 10)

### Task 2: Random Rack (Uniform)
- **$S_0$**: No tiles assigned
- **Transformation**: Select 7 letters uniformly at random from A-Z
- **$S_1$**: Rack of 7 letter tiles

### Task 3: Bag-Based Rack (Weighted)
- **$S_0$**: Full bag of 98 tiles per distribution
- **Transformation**: Draw 7 tiles at random from bag (without replacement)
- **$S_1$**: Rack of 7 tiles; bag reduced to 91 tiles

### Task 4: Find Valid Word
- **$S_0$**: Rack of 7 tiles + dictionary of 178,691 words
- **Transformation**: Find all valid words formable from rack letters, return one at random
- **$S_1$**: A valid word (or None if no valid words exist)

### Task 5: Find Longest Word
- **$S_0$**: Rack of 7 tiles + dictionary
- **Transformation**: Find all valid words, return longest (ties broken arbitrarily)
- **$S_1$**: Longest valid word (or None)

### Task 6: Find Highest Scoring Word
- **$S_0$**: Rack of 7 tiles + dictionary
- **Transformation**: Find all valid words, return highest-scoring (ties broken arbitrarily)
- **$S_1$**: Highest-scoring valid word + score (or None)

### Task 7: Highest with Triple Letter
- **$S_0$**: Rack of 7 tiles + dictionary
- **Transformation**: For each valid word, for each letter position, compute score with that letter tripled. Return the combination yielding maximum score.
- **$S_1$**: Word + tripled letter position + score (or None)

## 3.5 Integration Specification

### Dependency Graph

```
[Frontend (JS)] DEPENDS ON [Flask API] for all game data (JSON)
[Flask API] DEPENDS ON [scrabble module] for all game logic
[scrabble module] DEPENDS ON [dictionary.txt] for valid word lookup
[scrabble module] DEPENDS ON [LETTER_POINTS constant] for scoring
[scrabble module] DEPENDS ON [TILE_DISTRIBUTION constant] for bag creation
```

### Control Flow Requirements (Sequencing Specs)

| ID | Caller | Must Invoke | Temporal Constraint | Breaks If Missing |
|----|--------|-------------|---------------------|-------------------|
| SEQ-1 | Flask app startup | scrabble.load_dictionary("dictionary.txt") | BEFORE any /api/find* endpoint responds | Word finding returns empty results |
| SEQ-2 | /api/draw-from-bag | scrabble.draw_from_bag(session_bag, 7) | AFTER bag existence verified | KeyError or drawing from nonexistent bag |
| SEQ-3 | /api/find-word | scrabble.find_valid_word(rack, dictionary) | AFTER dictionary loaded (SEQ-1) | Empty results despite valid words existing |
| SEQ-4 | Frontend draw button | fetch("/api/draw-from-bag") | AFTER page loaded and JS initialized | Undefined behavior, no tiles displayed |
| SEQ-5 | Frontend find-word button | fetch("/api/find-word", {rack}) | AFTER rack populated (SEQ-4) | Request with empty rack |

### Integration Points Checklist

| ID | Source | Target | Handoff Data | Contract Clause |
|----|--------|--------|-------------|-----------------|
| IP-1 | Flask /api/score | scrabble.score_word(word) | word: str → int | POST-SCORE-1 |
| IP-2 | Flask /api/draw-random | scrabble.draw_random_tiles(7) | n: int → list[str] | POST-DRAW-1 |
| IP-3 | Flask /api/draw-from-bag | scrabble.draw_from_bag(bag, 7) | bag: TileBag, n: int → list[str] | POST-BAG-1 |
| IP-4 | Flask /api/find-word | scrabble.find_valid_word(rack, dict) | rack: list[str], dict: set[str] → str\|None | POST-FIND-1 |
| IP-5 | Flask /api/find-longest | scrabble.find_longest_word(rack, dict) | rack: list[str], dict: set[str] → str\|None | POST-LONGEST-1 |
| IP-6 | Flask /api/find-highest | scrabble.find_highest_scoring_word(rack, dict) | rack: list[str], dict: set[str] → str\|None | POST-HIGHEST-1 |
| IP-7 | Flask /api/find-triple | scrabble.find_highest_with_triple(rack, dict) | rack: list[str], dict: set[str] → tuple\|None | POST-TRIPLE-1 |
| IP-8 | JS fetch() | Flask /api/* | HTTP JSON request → JSON response | (API contract) |

### Lifecycle Paths

| Component | INIT (created/started by) | CLEANUP (stopped/released by) |
|-----------|--------------------------|-------------------------------|
| Dictionary | Loaded by scrabble.load_dictionary() at app startup | Immutable, no cleanup needed |
| TileBag | Created per session/game by scrabble.create_bag() | Garbage collected when session ends |
| Rack | Created per draw action | Replaced by next draw |
| Flask App | Started by `flask run` or `python app.py` | Stopped by SIGINT/SIGTERM |
| Frontend | Loaded by browser navigating to / | Closed by user |

## 4. Hard Invariants (The "Never" List)

| ID | Category | Invariant |
|----|----------|-----------|
| INV-01 | Scoring | LETTER_POINTS mapping MUST NOT change at runtime. Hardcoded constant. |
| INV-02 | Scoring | score_word MUST be deterministic: same word → same score, always. |
| INV-03 | Distribution | TILE_DISTRIBUTION MUST NOT change at runtime. Total = 98 tiles. |
| INV-04 | Bag | Drawing from bag MUST reduce bag contents. No tile duplication. |
| INV-05 | Bag | Bag MUST NOT contain tiles not in TILE_DISTRIBUTION. |
| INV-06 | Rack | Rack size MUST be ≤ 7. |
| INV-07 | Dictionary | Dictionary MUST NOT be modified after loading. |
| INV-08 | Word Finding | A returned "valid word" MUST be in dictionary AND formable from rack letters only. |
| INV-09 | Scoring | Score MUST be ≥ 0 for any word. |
| INV-10 | Case | All letter comparisons MUST be case-insensitive. Internal normalization to lowercase. |
| INV-11 | Triple | Triple bonus applies to exactly ONE letter position per word. |
| INV-12 | Optimality | find_longest MUST return a word such that no longer valid word exists from same rack. |
| INV-13 | Optimality | find_highest MUST return a word such that no higher-scoring valid word exists from same rack. |

## 5. High-Entropy Zones (Adjudicated)

| Zone | Question | Resolution | Decided By |
|------|----------|------------|------------|
| Language | Which programming language? | Python | User |
| UI Technology | How to render tiles? | HTML/CSS/JS with Flask REST API | User |
| Interactivity | Static or interactive? | Interactive (draw, shuffle, find buttons) | User |
| Task 4 Selection | Which valid word to return? | Random among all valid words | User |
| Task 7 Triple | User chooses or engine optimizes? | Engine finds optimal letter to triple | User |
| Development Pace | All at once or incremental? | Incremental per task (separate CCABDD cycles) | User |
| Blank Tiles | Standard Scrabble has 2 blanks | Excluded. Distribution sums to 98, no blanks mentioned. | Default (README) |
| Tie Breaking | Tasks 5-7: ties among equal words? | Arbitrary (any valid word at that optimum) | Default |
| Case Handling | README uppercase, dictionary lowercase | Case-insensitive. Normalize to lowercase internally. | Default (analysis) |
| Task 8 Multiplayer | Implement or discussion only? | Discussion only. Not in implementation scope. | README |

## 5.5 Rejected Alternatives

| Decision | Alternative Considered | Why Rejected |
|----------|----------------------|--------------|
| Python | TypeScript, Rust | Coding dojo: Python is fastest to iterate, cleanest for TDD |
| Flask REST API | FastAPI, static generation | Flask is simpler, sufficient for this scope. FastAPI async is unnecessary. |
| HTML/CSS/JS frontend | Tkinter, Rich terminal | User wants visual tiles matching reference image. HTML/CSS achieves this. |
| Random valid word (Task 4) | First found, alphabetical | User preference for variety in outputs |
| No blank tiles | Include 2 blanks | README distribution doesn't mention them. Simplifies scope. |

## 6. Tool/API Interface Summary

| Interface | Purpose | Mutates State? | Called By | Triggered When |
|-----------|---------|----------------|----------|---------------|
| score_word(word: str) → int | Calculate Scrabble score for a word | NO | Flask API, tests | User enters word or word found |
| draw_random_tiles(n: int) → list[str] | Draw n letters uniformly from A-Z | NO (stateless) | Flask API | Task 2: user clicks "draw" |
| create_bag() → dict[str, int] | Create fresh bag per distribution | NO (creates new) | Flask API | New game/session |
| draw_from_bag(bag, n) → list[str] | Draw n tiles from bag (weighted, no replacement) | YES (modifies bag) | Flask API | Task 3+: user clicks "draw" |
| load_dictionary(path: str) → set[str] | Load dictionary.txt into memory | NO (returns new set) | App startup | Once, on startup |
| find_valid_word(rack, dict) → str\|None | Random valid word from rack | NO | Flask API | Task 4: user clicks "find word" |
| find_longest_word(rack, dict) → str\|None | Longest valid word from rack | NO | Flask API | Task 5: user clicks "find longest" |
| find_highest_scoring_word(rack, dict) → tuple[str,int]\|None | Highest scoring word + score | NO | Flask API | Task 6: user clicks "find highest" |
| find_highest_with_triple(rack, dict) → tuple[str,int,int]\|None | Best word + tripled position + score | NO | Flask API | Task 7: user clicks "find triple" |

## 6.5 Blocking Dependencies

| Unresolved Zone | Blocks |
|-----------------|--------|
| None | — |

## 7. Completion Promise (Ralph Loop Exit)

> **Task 1**: score_word("GUARDIAN") returns exactly 10. score_word("") returns 0. score_word("QUIZ") returns exactly 22.
>
> **Task 2**: draw_random_tiles(7) returns exactly 7 items, each a single uppercase letter A-Z.
>
> **Task 3**: draw_from_bag on a fresh bag returns 7 tiles and bag total decreases by 7. After 14 draws (98 tiles), bag is empty. Tile frequencies across many draws approximate TILE_DISTRIBUTION.
>
> **Task 4**: find_valid_word returns a word that IS in dictionary AND uses ONLY letters available on rack (respecting quantity). Returns None when no valid word exists.
>
> **Task 5**: find_longest_word returns a word where len(word) ≥ len(any_other_valid_word) from same rack. Verified by exhaustive check against all valid words.
>
> **Task 6**: find_highest_scoring_word returns a word where score ≥ score(any_other_valid_word) from same rack. Verified by exhaustive check.
>
> **Task 7**: find_highest_with_triple returns (word, position, score) where score ≥ score of any other (word, position) combination. The triple bonus adds 2× the letter's base value to one position.
>
> **UI**: Interactive HTML page displays tiles visually matching reference image (beige squares, letter centered, point subscript bottom-right, dark background). Buttons for draw/shuffle/find. Score displayed beneath word.
>
> A theater test would be: asserting score > 0 instead of score == exact_value. Or asserting find_longest returns "a word" without proving no longer word exists.

## 8. Contract Authority

**Authoritative Source**: `contracts/scrabble_contract.py` (to be generated by /design-by-contract)

```
REQUIREMENT_MANIFEST.md (this file)
        ↓
contracts/scrabble_contract.py
        ↓
tests/test_scrabble.py
        ↓
scrabble.py + app.py + static/
```

## 9. Revision History

| Date | Author | Change |
|------|--------|--------|
| 2026-02-13 | Human + AI (req-elicit) | Initial manifest from collaborative elicitation |

## Appendix A: Reference Data

### Letter Points
```
A=1, B=3, C=3, D=2, E=1, F=4, G=2, H=4, I=1, J=8, K=5, L=1, M=3,
N=1, O=1, P=3, Q=10, R=1, S=1, T=1, U=1, V=4, W=4, X=8, Y=4, Z=10
```

### Tile Distribution (98 total)
```
E×12, A×9, I×9, O×8, N×6, R×6, T×6, L×4, S×4, U×4, D×4, G×3,
B×2, C×2, M×2, P×2, F×2, H×2, V×2, W×2, Y×2, K×1, J×1, X×1, Q×1, Z×1
```

### Verification Examples
```
GUARDIAN = G(2) + U(1) + A(1) + R(1) + D(2) + I(1) + A(1) + N(1) = 10
QUIZ     = Q(10) + U(1) + I(1) + Z(10) = 22
THE      = T(1) + H(4) + E(1) = 6
EXERCISE = E(1) + X(8) + E(1) + R(1) + C(3) + I(1) + S(1) + E(1) = 17
CODING   = C(3) + O(1) + D(2) + I(1) + N(1) + G(2) = 10
```
