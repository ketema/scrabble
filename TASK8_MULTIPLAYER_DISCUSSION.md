# Task 8: Multiplayer Environment Discussion

> "For discussion: how would we adapt our solution for a multiplayer environment?"

## Current Architecture (Tasks 1-7)

All 9 functions are **pure/stateless** with explicit inputs — no shared state, no side effects (except `draw_from_bag` which mutates its bag argument by design).

| Function | Signature | Stateless? |
|----------|-----------|------------|
| `score_word` | `(word: str) -> int` | Yes |
| `draw_random_tiles` | `(n: int) -> list[str]` | Yes |
| `create_bag` | `() -> dict[str, int]` | Yes |
| `draw_from_bag` | `(bag, n) -> list[str]` | Mutates bag |
| `load_dictionary` | `(path: str) -> set[str]` | Yes |
| `find_valid_word` | `(rack, dictionary) -> str \| None` | Yes |
| `find_longest_word` | `(rack, dictionary) -> str \| None` | Yes |
| `find_highest_scoring_word` | `(rack, dictionary) -> tuple[str, int] \| None` | Yes |
| `find_highest_scoring_word_with_triple` | `(rack, dictionary) -> tuple[str, int] \| None` | Yes |

**149 tests** across 7 tasks, all passing.

---

## 1. State Management

Currently all functions receive state as arguments. For multiplayer, we need **shared mutable state**:

```python
@dataclass
class Player:
    name: str
    rack: list[str]
    score: int = 0

@dataclass
class GameState:
    bag: dict[str, int]
    players: list[Player]
    dictionary: set[str]
    current_turn: int = 0
    is_over: bool = False
```

- The **tile bag** is a shared depleting resource
- Each player has their own **rack** and **score**
- `draw_from_bag()` already handles bag mutation — fits naturally

---

## 2. Turn-Based Game Flow

```
1. Initialize
   - bag = create_bag()
   - dictionary = load_dictionary("dictionary.txt")
   - For each player: rack = draw_from_bag(bag, 7)

2. Game Loop (per turn)
   a. Current player sees their rack
   b. Player forms a word (human input or AI strategy)
   c. Validate: word in dictionary AND formable from rack
   d. Score: score_word(word) or with triple bonus
   e. Update rack: remove used tiles, replenish from bag
   f. Advance to next player

3. End Conditions
   - Bag empty AND a player can't form a word
   - All players pass consecutively
   - Player uses all tiles (bonus in real Scrabble)
```

---

## 3. Key Design Decisions

### Architecture
| Option | Pros | Cons |
|--------|------|------|
| **Monolithic Game class** | Simple, all state co-located | Hard to test, God Object risk |
| **Service Layer** | Testable, separation of concerns | More files, indirection |

**Recommendation**: Service Layer — keep existing pure functions as the **domain layer**, add a thin Game orchestrator on top.

### Concurrency Model
| Option | When to use |
|--------|------------|
| **Sequential turns** | Local multiplayer, simple server |
| **WebSocket real-time** | Online multiplayer, spectators |
| **Async with locks** | High-concurrency server |

For a coding dojo, sequential turns are sufficient. `draw_from_bag()` mutation needs no locking if turns are sequential.

### AI Opponents
Existing functions directly serve as AI strategies:
- **Easy**: `find_valid_word()` — picks any valid word randomly
- **Medium**: `find_longest_word()` — maximizes word length
- **Hard**: `find_highest_scoring_word()` — maximizes base score
- **Expert**: `find_highest_scoring_word_with_triple()` — maximizes with bonus

---

## 4. What Existing Code Handles Well

| Concern | Existing Function | Reusable? |
|---------|------------------|-----------|
| Word scoring | `score_word()` | Yes, as-is |
| Tile bag lifecycle | `create_bag()` + `draw_from_bag()` | Yes, as-is |
| Dictionary loading | `load_dictionary()` | Yes, shared resource |
| Word validation | `find_valid_word()` logic | Yes, Counter subset check |
| AI strategy | `find_highest_scoring_word()` | Yes, as opponent |

The pure-function architecture is **ideal as a domain layer** beneath multiplayer orchestration.

---

## 5. What Would Need to Be Added

| Feature | Description | Complexity |
|---------|-------------|------------|
| **Game class** | Holds state (bag, players, racks, scores, turn) | Medium |
| **Player abstraction** | Human vs. AI, input handling | Low |
| **Rack management** | Remove used tiles, replenish from bag | Low |
| **Pass/exchange** | Player can't or won't form a word | Low |
| **End-game detection** | Bag empty + no valid plays | Medium |
| **Network layer** | REST API or WebSocket | High |
| **Session management** | Game rooms, authentication | High |
| **Board integration** | Positional scoring multipliers | High (optional) |

---

## 6. Multiplayer-Specific Concerns

### Race Conditions
- Two players drawing from bag simultaneously → need locking or sequential access
- With sequential turns: not an issue
- With real-time play: mutex on bag operations

### Network Architecture
```
Client A  ──┐
Client B  ──┤──→  Game Server  ──→  Domain Layer (existing functions)
Client C  ──┘        │
                  Game State
```

### Disconnection Handling
- Timeout → auto-pass or forfeit
- Reconnection → restore game state from server
- Spectator mode → read-only view of game state

---

## 7. Minimal Viable Multiplayer (Recommended Path)

For a coding dojo extension, the simplest path:

1. **Game class** wrapping existing functions
2. **2-player local** (no network needed)
3. **Human vs. AI** using `find_highest_scoring_word()` as opponent
4. **CLI interface** (print rack, input word, show scores)
5. **Sequential turns** (no concurrency)

This reuses 100% of existing code with ~100 lines of orchestration.
