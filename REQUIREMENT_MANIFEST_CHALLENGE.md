# REQ-SCRABBLE-CHALLENGE-001: Word Challenge Mechanic

## CCABDD Governance

Human owns: intent (front) + reality judgment (back).
AI owns: enforcement (middle).
Neither crosses the boundary.

Human MUST confirm real-world effect matches intent.
AI MAY NOT infer success from metrics.

---

## 1. Intent Traceability

- **Source Prose**:
  > "stick with the file as layer 1. During normal play only validate against it. We must now add a 'challenge' function. during a player's turn if they feel the last word played is invalid they can press challenge. when this button is pressed the last word played will be checked against the API. if it returns 200 then the last word played is validated and the word's definition will be shown in an appropriate location in the UI. If the api returns not found (a negative result, not an error or time out) then the challenge is successful and the disputed word is edited and shown with strikethrough (a line through the letters) and the words score is subtracted from the player who played it (the previous turn's player). If the API errors or times out (a genuine failure) then the word is escalated to the LLM. Save this second escalation as a future enhancement (do not implement save to an enhancements file)."

  Additional zone resolutions:
  > Zone 1: "Before you play your own word. So before a keypress is made. Once a key press is made (i.e. laying tiles) the challenge is no longer available"
  > Zone 2: "once per turn, no past turns."
  > Zone 3: "this is a human only capability. we are preparing for multi player. the ai is never wrong. this zone also means we must allow ANY word to be submitted. There is no validity check other than that the word submitted MUST be composable from the letters the player has available on their current turn."
  > Zone 3 (seeding): "in order for the AI to be 'wrong' we must trick it. Seed the dictionary file with high point value bogus words. make them homonyms of actual words in the file so they sound and look possibly correct, but are not."
  > Zone 4: "tiles go back into the BAG not the offending player's rack"
  > Zone 5: "use the existing UI button area. place it slightly offset to the right of the Pass Turn Button. if a challenge is unsuccessful the challenging player loses their turn."
  > Bogus count: "use math. there are a lot of words. seed 5-8% of the entire file. spread the words out along the scoring spectrum."
  > Definition display: "place it in the existing status area under the current buttons"
  > Tile recovery: "No replacement. They still draw again on their next turn."
  > Turn after successful challenge: "Challenger plays"

- **Our Understanding**: Add a Challenge button that invokes the Free Dictionary API to verify the last word played. Valid words show their definition; bogus words get struck through with score reversal. Normal play validation changes to rack-formability only (no dictionary check). Dictionary.txt is seeded with 5-8% bogus words to trick the AI into playing challengeable words.
- **Ambiguity Score**: 0

## 2. The Actor Matrix

| Actor | Permission Level | Prohibited Actions |
|:------|:-----------------|:-------------------|
| Human Player | Play words (rack-formable only), Pass, Challenge, New Game, Set Difficulty | Challenge after keypress, Challenge past turns, Challenge own word |
| AI Player | Play words (from dictionary.txt), Pass | Challenge, Play outside dictionary.txt |
| Free Dictionary API | Validate challenged words, provide definitions | Modify game state directly |
| Flask Server | Manage game state, proxy API calls, enforce rules | Expose AI rack, skip validation |

## 3. The State Transition

- **Initial State ($S_0$)**:
  - Normal play: dictionary.txt validates words via Counter subset + dictionary membership
  - No challenge mechanic exists
  - No API integration
  - No bogus words in dictionary

- **Transformation**:
  1. Remove dictionary membership check from human word validation (rack formability only)
  2. Add Challenge button and /api/challenge endpoint
  3. Integrate Free Dictionary API for challenge resolution
  4. Seed dictionary.txt with 5-8% bogus words
  5. Add challenge outcome UI (definition display, strikethrough, score reversal)

- **Terminal State ($S_1$)**:
  - Human words validated by rack formability ONLY during play
  - AI words validated by dictionary.txt (which includes bogus words)
  - Challenge button available before first keypress of each human turn
  - Challenge invokes Free Dictionary API on last word played
  - API 200 → definition shown, challenger loses turn
  - API 404 → word struck through, score reversed, tiles to bag, challenger plays
  - API error/timeout → no effect (future: LLM escalation, documented not implemented)

## 3.5 Integration Specification

### Dependency Graph

- `Flask /api/challenge` DEPENDS ON `Free Dictionary API` for word validation
- `Flask /api/challenge` DEPENDS ON `game_state` for last word played, scores, bag
- `Frontend Challenge button` DEPENDS ON `game_state.current_turn` and `input state` for enable/disable
- `Frontend word history` DEPENDS ON `challenge result` for strikethrough rendering
- `AI word selection` DEPENDS ON `dictionary.txt` (including seeded bogus words)

### Control Flow Requirements (Sequencing Specs)

| ID | Caller | Must Invoke | Temporal Constraint | Breaks If Missing |
|----|--------|-------------|---------------------|-------------------|
| SEQ-CH-1 | Frontend (Challenge btn click) | Flask /api/challenge | BEFORE any keypress in word input | Challenge on stale word |
| SEQ-CH-2 | Flask /api/challenge | Free Dictionary API GET | AFTER extracting last_word from game_state | Wrong word challenged |
| SEQ-CH-3 | Flask /api/challenge | game_state score reversal | AFTER API returns 404 (not found) | Score reversed on valid word |
| SEQ-CH-4 | Flask /api/challenge | game_state bag tile return | AFTER API returns 404 AND AFTER score reversal | Tiles lost permanently |
| SEQ-CH-5 | Flask /api/challenge | set current_turn appropriately | AFTER challenge resolution | Wrong player's turn |
| SEQ-CH-6 | Frontend | disable Challenge button | AFTER first keypress in word input | Challenge available mid-typing |
| SEQ-CH-7 | Frontend | re-enable Challenge button | AFTER AI completes turn AND new human turn starts | Challenge never available |

### Integration Points Checklist

| ID | Source | Target | Handoff Data | Contract Clause |
|----|--------|--------|-------------|-----------------|
| IP-CH-1 | Frontend fetch() | Flask /api/challenge | POST {} | PRE-CH-* |
| IP-CH-2 | Flask /api/challenge | Free Dictionary API | GET /api/v2/entries/en/{word} | SEQ-CH-2 |
| IP-CH-3 | Free Dictionary API response | Flask challenge logic | HTTP status + JSON body | POST-CH-* |
| IP-CH-4 | Flask /api/challenge response | Frontend | JSON {success, word, definition, score_change, ...} | POST-CH-* |
| IP-CH-5 | Bogus word generator | dictionary.txt | Seeded words (5-8% of file) | INV-CH-3 |

### Lifecycle Paths

| Component | INIT | CLEANUP |
|-----------|------|---------|
| Challenge button | Created in HTML, enabled at start of human turn (if last_word exists) | Disabled on keypress, re-enabled on next human turn |
| /api/challenge endpoint | Registered at Flask app startup | N/A (stateless) |
| Free Dictionary API | External service, no init needed | Timeout after 3 seconds |
| Bogus words in dictionary.txt | Seeded once via generator script | N/A (persistent in file) |

## 4. Hard Invariants (The "Never" List)

| ID | Category | Invariant |
|----|----------|-----------|
| INV-CH-1 | Validation | During normal play, human words MUST be validated by rack formability ONLY — NO dictionary membership check |
| INV-CH-2 | Validation | AI words MUST still be selected from dictionary.txt via existing find_* functions |
| INV-CH-3 | Dictionary | dictionary.txt MUST contain 5-8% bogus words spread across scoring spectrum |
| INV-CH-4 | Challenge | Challenge MUST only be available before first keypress of human turn |
| INV-CH-5 | Challenge | Challenge MUST target only the most recent word played (not past turns) |
| INV-CH-6 | Challenge | Challenge is human-only — AI MUST NEVER challenge |
| INV-CH-7 | Tiles | On successful challenge, tiles from bogus word go to BAG, NOT offending player's rack |
| INV-CH-8 | Tiles | Offending player does NOT draw replacement tiles until their next turn |
| INV-CH-9 | Turn | Failed challenge (word was valid) = challenger LOSES their turn |
| INV-CH-10 | Turn | Successful challenge (word was bogus) = challenger plays normally |
| INV-CH-11 | API | API error/timeout = NO game state change (future LLM escalation) |
| INV-CH-12 | Scope | LLM escalation is documented as FUTURE ENHANCEMENT only — NOT implemented |
| INV-CH-13 | UI | Challenge button placed right of Pass Turn button |

## 5. High-Entropy Zones (Adjudicated)

| Zone | Question | Resolution | Decided By |
|------|----------|------------|------------|
| Challenge timing | When is challenge available? | Before first keypress only; disabled once typing starts | User |
| Challenge limit | How many challenges per turn? | Once per turn, most recent word only | User |
| AI challenging | Can AI challenge human? | No — human only, preparing for multiplayer | User |
| AI trickery | How does AI play invalid words? | Seed dictionary.txt with 5-8% bogus homonyms | User |
| Tile recovery | Where do reversed tiles go? | To BAG, not offending player's rack | User |
| Button placement | Where is Challenge button? | Right of Pass Turn in existing button area | User |
| Failed challenge penalty | What happens on wrong challenge? | Challenger loses their turn | User |
| Bogus word count | How many bogus words? | 5-8% of 178,691 = ~8,935-14,295 words, spread across scoring spectrum | User |
| Definition display | Where to show definition? | Existing status/message area under buttons | User |
| Tile replacement | Does offending player draw new tiles? | No replacement; draw again on next turn | User |
| Turn after success | Whose turn after successful challenge? | Challenger plays normally | User |

## 5.5 Rejected Alternatives

| Decision | Alternative Considered | Why Rejected |
|----------|----------------------|--------------|
| Rack-only validation on play | Dictionary + rack validation (current) | User wants real Scrabble rules — play anything, challenge to verify |
| Human-only challenge | AI also challenges | "AI is never wrong" + preparing for multiplayer |
| Tiles to offending player's rack | Tiles to bag | User explicit: "tiles go back into the BAG" |
| API as primary validation | File as primary | User: "I don't trust a random file" initially, then refined to file as Layer 1 for speed, API for challenge |
| LLM validation now | LLM as future enhancement | User: "save this second escalation as a future enhancement" |

## 6. Tool/API Interface Summary

| Interface | Purpose | Mutates State? | Called By | Triggered When |
|-----------|---------|----------------|----------|---------------|
| POST /api/challenge | Challenge last word played | YES (score, bag, turn) | Frontend Challenge button | Human presses Challenge before keypress |
| GET dictionaryapi.dev/api/v2/entries/en/{word} | Validate word + get definition | NO | Flask /api/challenge | Challenge endpoint processes request |
| POST /api/play-word (MODIFIED) | Play word — rack formability only | YES | Frontend Play Word button | Human submits word |
| Bogus word generator (script) | Seed dictionary.txt | YES (file) | Developer (one-time) | Before deployment |

## 6.5 Blocking Dependencies

| Unresolved Zone | Blocks |
|-----------------|--------|
| None | All zones resolved |

## 7. Completion Promise (Ralph Loop Exit)

> "Challenge mechanic is complete when:
> 1. Human can press Challenge before typing, API is called, and correct outcome occurs for all 3 cases (200, 404, error)
> 2. Word history shows strikethrough for successfully challenged words
> 3. Score reversal is mathematically correct (exact points subtracted)
> 4. Tiles return to bag (not rack) on successful challenge
> 5. Failed challenge causes turn loss
> 6. Challenge button is disabled once typing begins and re-enabled on next turn
> 7. AI plays at least one bogus word in a test game (seeding works)
> 8. Playwright browser test demonstrates full challenge flow"

## 8. Contract Authority

**Authoritative Source**: `contracts/challenge_contract.py` (NEW)

```
REQUIREMENT_MANIFEST_CHALLENGE.md (this file)
        ↓
contracts/challenge_contract.py
        ↓
tests/test_challenge.py
        ↓
app.py (modified) + templates/index.html (modified) + dictionary.txt (seeded)
```

## 9. Future Enhancements (Documented, NOT Implemented)

| ID | Enhancement | Trigger | Description |
|----|-------------|---------|-------------|
| FUTURE-CH-1 | LLM Escalation | API error/timeout during challenge | When Free Dictionary API fails, escalate to LLM (Claude) for word validation with reasoning about validity, etymology, and usage |
| FUTURE-CH-2 | Multiplayer Challenge | Multiple human players | Allow any human player to challenge any other human player's word |

## 10. Revision History

| Date | Author | Change |
|------|--------|--------|
| 2026-02-15 | Human + AI | Initial manifest from /req-elicit |
