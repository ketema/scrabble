"""
Scrabble Challenge Mechanic — CL12 Behavioral Contracts
========================================================

Authoritative Source: This file is the SINGULAR contract authority (CL12-C)
for the Scrabble Challenge mechanic (API challenge, dictionary API integration,
validation modification, bogus word seeding, and challenge UX).

Source Requirement: REQ-SCRABBLE-CHALLENGE-001
Manifest: REQUIREMENT_MANIFEST_CHALLENGE.md

Contract Authority Chain:
    REQUIREMENT_MANIFEST_CHALLENGE.md
        -> contracts/challenge_contract.py (THIS FILE)
            -> tests/test_challenge.py
                -> app.py (modified) + templates/index.html (modified)
                   + dictionary.txt (seeded) + seed_bogus_words.py (new)

Dependency: contracts/web_ui_contract.py (existing web UI contracts)
    This contract AMENDS validate_word_from_rack_contract() to remove
    dictionary membership check for human players during normal play.
    AI validation is UNCHANGED (still uses dictionary.txt).

Revision History:
    2026-02-15: Challenge mechanic contracts from /design-by-contract
"""

from collections import Counter


# =============================================================================
# DOMAIN CONSTANTS (Contractual — values are part of the specification)
# =============================================================================

# CONST-CH-1: Free Dictionary API base URL.
# Source: REQ-SCRABBLE-CHALLENGE-001 Section 6 (Tool/API Interface Summary)
FREE_DICTIONARY_API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"

# CONST-CH-2: API timeout in seconds.
# Source: REQ-SCRABBLE-CHALLENGE-001 Section 3.5 (Lifecycle Paths)
API_TIMEOUT_SECONDS = 3

# CONST-CH-3: Bogus word seeding percentage range.
# Source: REQ-SCRABBLE-CHALLENGE-001 Section 5 (Bogus count zone)
BOGUS_SEED_PERCENT_MIN = 5
BOGUS_SEED_PERCENT_MAX = 8

# CONST-CH-4: Challenge outcome codes.
# Source: REQ-SCRABBLE-CHALLENGE-001 Section 6 (Challenge Outcome Matrix)
CHALLENGE_OUTCOME_VALID = "valid"         # API 200 — word is real
CHALLENGE_OUTCOME_BOGUS = "bogus"         # API 404 — word is fake
CHALLENGE_OUTCOME_ERROR = "error"         # API error/timeout — inconclusive

assert BOGUS_SEED_PERCENT_MIN < BOGUS_SEED_PERCENT_MAX, \
    "CONST-CH-3 violation: min must be less than max"
assert API_TIMEOUT_SECONDS > 0, \
    "CONST-CH-2 violation: timeout must be positive"


# =============================================================================
# GAME STATE EXTENSION (Contractual — additional keys for challenge mechanic)
# =============================================================================

def challenge_game_state_extension_contract():
    """
    Contract for: Game state extensions required by challenge mechanic.

    The challenge mechanic adds fields to the existing game_state dict
    defined in web_ui_contract.py STATE-1.

    Source: REQ-SCRABBLE-CHALLENGE-001, Section 3 (State Transition)

    --- STRUCTURE ---

    STATE-CH-1: Game state MUST additionally contain the following keys:
        - "last_word": str or None — last word played by any player
        - "last_word_player": str or None — "human" or "ai" (who played it)
        - "last_word_score": int — score awarded for last word (0 if None)
        - "word_history": list[dict] — chronological list of all words played,
          each dict containing:
            {
                "player": str,          # "human" or "ai"
                "word": str,            # the word played (uppercase)
                "score": int,           # points awarded
                "challenged": bool,     # whether this word was challenged
                "challenge_result": str or None,  # "valid", "bogus", or None
                "definition": str or None  # definition if challenge found valid
            }

    STATE-CH-2: On new game, last_word MUST be None, last_word_player
        MUST be None, last_word_score MUST be 0, and word_history MUST
        be an empty list.
        Rationale: No words played yet.

    STATE-CH-3: After ANY word is played (human or AI), last_word,
        last_word_player, and last_word_score MUST be updated to reflect
        that word.
        Rationale: Challenge targets the most recent word (INV-CH-5).

    --- CROSS-ENDPOINT AMENDMENTS (Producer contracts for STATE-CH-3) ---

    POST-PLAY-CH-1: After a SUCCESSFUL human word play in /api/play-word,
        the play_word handler MUST set:
        - game_state["last_word"] = word (the word played)
        - game_state["last_word_player"] = "human"
        - game_state["last_word_score"] = score_word(word)
        AND append to game_state["word_history"]:
        {"player": "human", "word": word, "score": score, "challenged": False,
         "challenge_result": None, "definition": None}
        Rationale: STATE-CH-3 producer for human plays.
        AMENDS: play_word_contract() in web_ui_contract.py.

    POST-AI-CH-1: After AI plays a word in execute_ai_turn(),
        execute_ai_turn MUST set:
        - game_state["last_word"] = ai_word (the word played)
        - game_state["last_word_player"] = "ai"
        - game_state["last_word_score"] = ai_score_value
        AND append to game_state["word_history"]:
        {"player": "ai", "word": ai_word, "score": ai_score_value,
         "challenged": False, "challenge_result": None, "definition": None}
        Rationale: STATE-CH-3 producer for AI plays.
        AMENDS: execute_ai_turn_contract() in web_ui_contract.py.

    POST-NEW-CH-1: new_game handler MUST initialize:
        - game_state["last_word"] = None
        - game_state["last_word_player"] = None
        - game_state["last_word_score"] = 0
        - game_state["word_history"] = []
        Rationale: STATE-CH-2 enforcement in new_game.
        AMENDS: new_game_contract() in web_ui_contract.py.
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CHALLENGE WORD — POST /api/challenge
# =============================================================================

def challenge_word_contract():
    """
    Contract for: challenge_word() -> dict

    Human challenges the last word played. Calls Free Dictionary API to
    validate. Three outcomes: valid (challenge fails), bogus (challenge
    succeeds), or error (no effect).

    Source: REQ-SCRABBLE-CHALLENGE-001, SEQ-CH-1 through SEQ-CH-5,
            IP-CH-1, IP-CH-3, IP-CH-4

    --- PRECONDITIONS ---

    PRE-CH-1: Game MUST be active (game_over == False).
        Rationale: Cannot challenge after game ends.

    PRE-CH-2: It MUST be the human player's turn (current_turn == "human").
        Rationale: INV-CH-6 (challenge is human-only).

    PRE-CH-3: A word MUST have been played (last_word is not None).
        Rationale: Nothing to challenge if no word has been played.

    PRE-CH-4: The frontend MUST NOT have sent any keypress events for
        the current turn before invoking this endpoint.
        Rationale: INV-CH-4 (challenge only before first keypress).
        Note: This is enforced CLIENT-SIDE via button disable on keypress.
        Server trusts the client for this constraint. See UX-CH-1.

    --- POSTCONDITIONS (Challenge Fails — word is valid, API 200) ---

    POST-CH-1: If API returns 200 (word found in dictionary), the
        returned dict MUST contain:
        - "outcome": "valid"
        - "word": str (the challenged word)
        - "definition": str (word definition from API response)
        - "message": str (indicating challenge failed, word is valid)
        Rationale: IP-CH-3, IP-CH-4.

    POST-CH-2: If challenge fails (word valid), NO score change occurs.
        returned["human_score"] and returned["ai_score"] MUST equal
        their pre-challenge values.
        Rationale: Valid word = no penalty to word player.

    POST-CH-3: If challenge fails (word valid), the challenger LOSES
        their turn. The AI MUST take its turn immediately, and the
        response MUST include AI play results (ai_word, ai_score).
        Rationale: INV-CH-9 (failed challenge = lose turn).

    POST-CH-4: If challenge fails, the word_history entry for the
        challenged word MUST be updated with:
        - "challenged": True
        - "challenge_result": "valid"
        - "definition": str (the definition from API)
        Rationale: History tracks challenge outcomes.

    --- POSTCONDITIONS (Challenge Succeeds — word is bogus, API 404) ---

    POST-CH-5: If API returns 404 (word not found), the returned dict
        MUST contain:
        - "outcome": "bogus"
        - "word": str (the challenged word)
        - "score_reversed": int (exact points subtracted)
        - "tiles_returned": int (number of tiles returned to bag)
        - "message": str (indicating challenge succeeded, word is bogus)
        Rationale: IP-CH-3, IP-CH-4.

    POST-CH-6: If challenge succeeds (word bogus), the offending player's
        score MUST be decreased by exactly last_word_score.
        If last_word_player == "ai":
            returned["ai_score"] == previous_ai_score - last_word_score
        Rationale: Score reversal (REQ Section 1 source prose).

    POST-CH-7: If challenge succeeds, the tiles from the bogus word
        MUST be returned to the BAG — NOT to the offending player's rack.
        For each letter in last_word: bag[letter.upper()] += 1.
        Rationale: INV-CH-7 (tiles to bag, not rack).

    POST-CH-8: If challenge succeeds, the offending player does NOT draw
        replacement tiles until their next turn.
        Rationale: INV-CH-8 (no replacement tiles).

    POST-CH-9: If challenge succeeds (word bogus), the challenger plays
        normally — their turn is NOT consumed.
        returned["current_turn"] MUST equal "human".
        Rationale: INV-CH-10 (successful challenge = challenger plays).

    POST-CH-10: If challenge succeeds, the word_history entry for the
        challenged word MUST be updated with:
        - "challenged": True
        - "challenge_result": "bogus"
        Rationale: Frontend uses this to render strikethrough.

    --- POSTCONDITIONS (API Error/Timeout — inconclusive) ---

    POST-CH-11: If API returns an error (non-200, non-404) or times out,
        the returned dict MUST contain:
        - "outcome": "error"
        - "word": str (the challenged word)
        - "message": str (indicating API failure, no effect)
        Rationale: INV-CH-11 (API error = no state change).

    POST-CH-12: If API errors or times out, NO game state change occurs.
        Scores, racks, bag, turn, word_history — all MUST remain
        identical to pre-challenge state.
        Rationale: INV-CH-11.

    POST-CH-13: If API errors or times out, LLM escalation is NOT
        performed. The response MUST indicate this is a future enhancement.
        Rationale: INV-CH-12 (LLM escalation is FUTURE-CH-1).

    --- POSTCONDITIONS (all outcomes) ---

    POST-CH-14: Response MUST NOT contain "ai_rack" key.
        Rationale: INV-W9 from web_ui_contract.py (information hiding).

    POST-CH-15: Response MUST contain all keys in GAME_STATE_KEYS
        (from web_ui_contract.py) plus challenge-specific keys.
        Rationale: Frontend needs full state for re-rendering.

    --- INVARIANTS ---

    INV-CH-1: During normal human play (POST /api/play-word), human
        words MUST be validated by rack formability ONLY — NO dictionary
        membership check. This AMENDS INV-PLAY-4 and POST-VAL-2 from
        web_ui_contract.py for human players.
        Rationale: REQ Section 4 (any word composable from rack is valid).

    INV-CH-2: AI words MUST still be selected from dictionary.txt via
        existing find_* functions. AI validation is UNCHANGED.
        Rationale: AI plays from dictionary (which includes bogus words).

    INV-CH-3: dictionary.txt MUST contain 5-8% bogus words spread
        across the scoring spectrum.
        Rationale: REQ Section 4 (seed dictionary with bogus words).

    INV-CH-4: Challenge MUST only be available before the first keypress
        of the human turn. Once typing starts, challenge is disabled.
        Rationale: REQ Zone 1 resolution.

    INV-CH-5: Challenge MUST target only the most recent word played
        (last_word). Past turns cannot be challenged.
        Rationale: REQ Zone 2 resolution.

    INV-CH-6: Both players can challenge.
        - Human challenges via /api/challenge endpoint (existing, unchanged).
        - AI challenges inline during /api/play-word (new).
        Rationale: AMENDED by REQ-SCRABBLE-AI-CHALLENGE-001 — game balance
        requires AI to challenge human bluffs. See ai_challenge_contract.py.

    INV-CH-7: On successful challenge, tiles from bogus word go to BAG,
        NOT to offending player's rack.
        Rationale: REQ Zone 4 resolution.

    INV-CH-8: Offending player does NOT draw replacement tiles until
        their next turn.
        Rationale: REQ tile recovery resolution.

    INV-CH-9: Failed challenge (word valid) = challenger loses their turn.
        Rationale: REQ Zone 5 resolution.

    INV-CH-10: Successful challenge (word bogus) = challenger plays
        normally (turn is not consumed).
        Rationale: REQ turn-after-success resolution.

    INV-CH-11: API error/timeout = NO game state change.
        Rationale: REQ source prose (genuine failure ≠ game effect).

    INV-CH-12: LLM escalation is documented as FUTURE ENHANCEMENT only.
        NOT implemented. FUTURE-CH-1 in manifest.
        Rationale: REQ source prose ("save this second escalation").

    INV-CH-13: Challenge button placed to the RIGHT of Pass Turn button.
        Rationale: REQ Zone 5 resolution (manifest INV-CH-13).

    INV-CH-14: Challenge state changes MUST be atomic. On successful
        challenge (API 404), POST-CH-6 (score reversal) + POST-CH-7
        (tiles to bag) + POST-CH-9 (turn preservation) MUST all succeed
        together. If any step fails, ALL state MUST roll back to
        pre-challenge state.
        Rationale: AI Panel finding — atomicity guarantee prevents
        partial state corruption (e.g., score reversed but tiles lost).

    INV-CH-15: The API call (check_dictionary_api) MUST complete and
        return a result BEFORE any game state mutation occurs. All state
        changes are conditional on the API result.
        Rationale: AI Panel finding — prevents partial mutation on
        API timeout. Read API result first, then mutate state atomically.

    --- SEQUENCING (Integration Contracts) ---

    SEQ-CH-1: Frontend Challenge button click MUST call POST /api/challenge
        BEFORE any keypress in word input.
        Source: REQ-SCRABBLE-CHALLENGE-001, SEQ-CH-1, IP-CH-1
        Breaks if missing: Challenge on stale word.

    SEQ-CH-2: /api/challenge MUST extract last_word from game_state
        BEFORE calling Free Dictionary API.
        Source: REQ-SCRABBLE-CHALLENGE-001, SEQ-CH-2, IP-CH-2
        Breaks if missing: Wrong word challenged.

    SEQ-CH-3: /api/challenge MUST call Free Dictionary API via
        check_dictionary_api(last_word) which calls
        GET https://api.dictionaryapi.dev/api/v2/entries/en/{word}
        with the extracted last_word.
        Source: REQ-SCRABBLE-CHALLENGE-001, SEQ-CH-2, IP-CH-2

    SEQ-CH-3.5: /api/challenge MUST store the API result (outcome, definition)
        in a transient variable BEFORE performing any state mutation.
        The stored result determines which branch executes (valid/bogus/error).
        Rationale: AI Panel finding — ensures API response is captured
        before state changes, enabling atomic state updates and
        preventing partial mutation if definition extraction fails.

    SEQ-CH-4: Score reversal MUST occur AFTER API returns 404 (not found).
        MUST NOT reverse score on 200 or error.
        Source: REQ-SCRABBLE-CHALLENGE-001, SEQ-CH-3
        Breaks if missing: Score reversed on valid word.

    SEQ-CH-5: Tile return to bag MUST occur AFTER API returns 404 AND
        AFTER score reversal.
        Source: REQ-SCRABBLE-CHALLENGE-001, SEQ-CH-4
        Breaks if missing: Tiles lost permanently.

    SEQ-CH-6: Turn assignment MUST occur AFTER challenge resolution.
        - API 200: AI takes turn (challenger loses turn)
        - API 404: Challenger plays (current_turn stays "human")
        - API error: No turn change
        Source: REQ-SCRABBLE-CHALLENGE-001, SEQ-CH-5
        Breaks if missing: Wrong player's turn.

    SEQ-CH-7: On failed challenge (API 200), AI turn MUST be executed
        via execute_ai_turn() AFTER recording challenge result.
        Source: Derived from INV-CH-9 + existing SEQ-PLAY-6 pattern.

    --- ERRORS ---

    ERR-CH-1: MUST return error response (HTTP 400) with {"error": message}
        if game is not active (game_over == True).
        Rationale: PRE-CH-1 violated.

    ERR-CH-2: MUST return error response (HTTP 400) with {"error": message}
        if no word has been played yet (last_word is None).
        Rationale: PRE-CH-3 violated.

    ERR-CH-3: MUST return error response (HTTP 400) with {"error": message}
        if it is not the human player's turn.
        Rationale: PRE-CH-2 violated.

    --- VERIFICATION EXAMPLES ---

        # Challenge a valid word (API returns 200):
        challenge_word()["outcome"] == "valid"
        challenge_word()["definition"] is not None
        challenge_word()["ai_score"] == previous_ai_score  # unchanged
        # Challenger loses turn (AI plays next)

        # Challenge a bogus word (API returns 404):
        challenge_word()["outcome"] == "bogus"
        challenge_word()["score_reversed"] == last_word_score
        challenge_word()["ai_score"] == previous_ai_score - last_word_score
        challenge_word()["current_turn"] == "human"  # challenger plays

        # API error/timeout:
        challenge_word()["outcome"] == "error"
        # No state change at all
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CHECK DICTIONARY API — Helper function
# =============================================================================

def check_dictionary_api_contract():
    """
    Contract for: check_dictionary_api(word: str) -> tuple[str, str | None]

    Calls the Free Dictionary API to validate a word. Returns the outcome
    code and definition (if valid).

    Source: REQ-SCRABBLE-CHALLENGE-001, IP-CH-2, IP-CH-3

    --- PRECONDITIONS ---

    PRE-API-1: word MUST be a non-empty string.
        Rationale: Empty string is not a valid API query.

    PRE-API-2: word MUST be lowercased before API call.
        Rationale: API expects lowercase entries.

    --- POSTCONDITIONS ---

    POST-API-1: If API returns HTTP 200, MUST return
        ("valid", definition_string) where definition_string is the
        first definition from the API response JSON.
        Rationale: Word exists in authoritative dictionary.

    POST-API-2: If API returns HTTP 404, MUST return
        ("bogus", None).
        Rationale: Word not found = bogus (for challenge purposes).

    POST-API-3: If API returns any other HTTP status (e.g., 500, 503),
        MUST return ("error", None).
        Rationale: Unexpected status = inconclusive.

    POST-API-4: If API call times out (exceeds CONST-CH-2 seconds),
        MUST return ("error", None).
        Rationale: INV-CH-11 (timeout = no game effect).

    POST-API-5: If API call raises a connection error or any exception,
        MUST return ("error", None).
        Rationale: Network failure = inconclusive.

    POST-API-6: The definition_string (when returned) MUST be extracted
        from the API response JSON path:
        response[0]["meanings"][0]["definitions"][0]["definition"]
        If this path does not exist, use a fallback message
        "Definition available but could not be parsed."
        Rationale: Known API response structure.

    --- INVARIANTS ---

    INV-API-1: This function MUST NOT modify any game state.
        Rationale: Pure lookup — side-effect free.

    INV-API-2: This function MUST use a timeout of exactly
        CONST-CH-2 (3) seconds.
        Rationale: REQ Section 3.5 (Lifecycle Paths).

    INV-API-3: This function MUST call the URL format specified in
        CONST-CH-1: https://api.dictionaryapi.dev/api/v2/entries/en/{word}
        Rationale: REQ Section 6 (Tool/API Interface Summary).

    --- ERRORS ---

    ERR-API-1: MUST NOT raise exceptions to caller. All failure modes
        MUST be captured and returned as ("error", None).
        This includes but is not limited to:
        - requests.exceptions.Timeout (API exceeded CONST-CH-2)
        - requests.exceptions.ConnectionError (network failure)
        - requests.exceptions.RequestException (any requests error)
        - KeyError, IndexError (malformed API response)
        - Any other unexpected exception
        All MUST be caught via broad exception handler and mapped to
        ("error", None).
        Rationale: Challenge endpoint handles all outcomes gracefully.
        AI Panel finding: Python requests raises 6+ exception types.

    --- VERIFICATION EXAMPLES ---

        # Known valid word:
        check_dictionary_api("hello") == ("valid", "Used as a greeting...")

        # Known bogus word:
        check_dictionary_api("xyzqwk") == ("bogus", None)

        # Timeout (simulated):
        check_dictionary_api("anything") == ("error", None)  # when API down
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# VALIDATE WORD FROM RACK — AMENDMENT for Challenge mechanic
# =============================================================================

def validate_word_from_rack_challenge_amendment():
    """
    AMENDMENT to: validate_word_from_rack_contract() in web_ui_contract.py

    The Challenge mechanic changes human word validation during normal play.
    This amendment REMOVES the dictionary membership check for human players.
    Only rack formability is checked.

    Source: REQ-SCRABBLE-CHALLENGE-001, INV-CH-1

    --- AMENDMENTS ---

    AMEND-VAL-1: POST-VAL-2 from web_ui_contract.py is SUSPENDED for
        human word validation. Dictionary membership check is REMOVED.
        Human words are validated by rack formability ONLY.
        Rationale: INV-CH-1 (any word composable from rack is playable).

    AMEND-VAL-2: INV-PLAY-4 from web_ui_contract.py is SUSPENDED for
        human word validation. word.lower() in dictionary check is REMOVED.
        Rationale: Same as AMEND-VAL-1.

    AMEND-VAL-3: SEQ-PLAY-2 from web_ui_contract.py is SUSPENDED for
        human word validation. Dictionary check before scoring is REMOVED.
        Rationale: Same as AMEND-VAL-1.

    AMEND-VAL-4: POST-PLAY-11 from web_ui_contract.py is SUSPENDED.
        "not in dictionary" is no longer a valid rejection reason during
        normal human play.
        Rationale: Human can play any rack-formable word.

    --- PRESERVED CLAUSES (unchanged) ---

    PRESERVED-VAL-1: POST-VAL-3 (rack formability via Counter subset)
        remains ACTIVE and is now the SOLE validation for human words.

    PRESERVED-VAL-2: POST-VAL-1 (returns tuple), POST-VAL-4 (True for
        valid), POST-VAL-5 (case-insensitive), POST-VAL-6 (case-insensitive
        rack check), INV-VAL-1 (no modification), INV-VAL-2 (Counter subset)
        all remain ACTIVE.

    PRESERVED-VAL-3: AI word validation (via find_* functions selecting
        from dictionary.txt) is COMPLETELY UNCHANGED. INV-CH-2.

    --- IMPLEMENTATION GUIDANCE ---

    The simplest approach: modify validate_word_from_rack() to skip the
    dictionary check, OR create a new validate_word_rack_only() function
    that performs rack formability check only. The challenge mechanic
    calls the original validate_word_from_rack() only for AI (unchanged).

    --- VERIFICATION EXAMPLES ---

        # Human plays "xyzzy" (not in any dictionary, but rack-formable):
        # Rack: ["X", "Y", "Z", "Z", "Y", "A", "B"]
        validate_rack_only("xyzzy", rack) == (True, "Valid word!")
        # Previously would have returned (False, "not in dictionary")

        # Human plays "quiz" (still rack-formable):
        # Rack: ["Q", "U", "I", "Z", "A", "B", "C"]
        validate_rack_only("quiz", rack) == (True, "Valid word!")

        # Human plays "quizzz" (not rack-formable, only one Z):
        # Rack: ["Q", "U", "I", "Z", "A", "B", "C"]
        validate_rack_only("quizzz", rack) == (False, "cannot be formed...")
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# SEED BOGUS WORDS — One-time dictionary seeding script
# =============================================================================

def seed_bogus_words_contract():
    """
    Contract for: seed_bogus_words(dictionary_path: str) -> dict

    Seeds dictionary.txt with bogus words (5-8% of total). Bogus words
    are homonyms of real words that sound plausible but are not real.
    Spread across the scoring spectrum.

    Source: REQ-SCRABBLE-CHALLENGE-001, INV-CH-3, IP-CH-5

    --- PRECONDITIONS ---

    PRE-SEED-1: dictionary_path MUST point to an existing file.
        Rationale: Cannot seed non-existent dictionary.

    PRE-SEED-2: dictionary_path file MUST NOT already contain bogus words
        (idempotency — run once only, or detect and skip).
        Rationale: Avoid double-seeding.

    --- POSTCONDITIONS ---

    POST-SEED-1: After seeding, the dictionary file MUST contain the
        original words PLUS new bogus words.
        Rationale: Original words preserved.

    POST-SEED-2: The number of bogus words added MUST be between
        CONST-CH-3 min and max percent of the original word count.
        For 178,691 original words: 8,935 to 14,295 bogus words.
        Rationale: INV-CH-3.

    POST-SEED-3: Bogus words MUST be spread across the scoring spectrum:
        - Low-scoring bogus words (1-5 points)
        - Medium-scoring bogus words (6-15 points)
        - High-scoring bogus words (16+ points)
        Each tier MUST contain at least 20% of total bogus words.
        Rationale: REQ "spread the words out along the scoring spectrum."

    POST-SEED-4: Bogus words MUST be derived from real words using
        deterministic transformations that produce plausible-looking
        non-words. Generation methods (at least one per bogus word):
        a) Letter substitution: swap one vowel (e.g., "quilt" → "quolt")
        b) Letter doubling: double a consonant (e.g., "brain" → "brrain")
        c) Suffix modification: alter suffix (e.g., "jumping" → "jumpling")
        d) Prefix modification: alter prefix (e.g., "review" → "reevew")
        Each bogus word MUST have Levenshtein edit distance 1-3 from its
        source word (deterministic, testable criterion).
        Rationale: REQ Zone 3 ("make them homonyms of actual words").
        AI Panel finding: Made deterministic with edit distance metric.

    POST-SEED-5: Bogus words MUST be alphabetically sorted with the
        existing dictionary words (interleaved, not appended).
        Rationale: Uniform distribution prevents AI from clustering
        on bogus words by position.

    POST-SEED-6: Returns a dict with seeding statistics:
        {
            "original_count": int,
            "bogus_added": int,
            "total_count": int,
            "percent_bogus": float,
            "score_distribution": {
                "low": int,    # 1-5 points
                "medium": int, # 6-15 points
                "high": int    # 16+ points
            }
        }
        Rationale: Verification evidence.

    --- INVARIANTS ---

    INV-SEED-1: Original dictionary words MUST NOT be modified or removed.
        Rationale: Preserve legitimate word list.

    INV-SEED-2: Bogus words MUST NOT duplicate any existing word in the
        dictionary.
        Rationale: Every bogus word must be unique.

    INV-SEED-3: Bogus words MUST consist of only lowercase a-z characters.
        Rationale: Dictionary format consistency.

    INV-SEED-4: Bogus words MUST be between 2 and 15 characters long.
        Rationale: Plausible word length for Scrabble.

    --- ERRORS ---

    ERR-SEED-1: MUST raise FileNotFoundError if dictionary_path does
        not exist.
        Rationale: PRE-SEED-1 violated.

    --- VERIFICATION EXAMPLES ---

        result = seed_bogus_words("dictionary.txt")
        result["original_count"] == 178691
        8935 <= result["bogus_added"] <= 14295
        result["percent_bogus"] >= 5.0
        result["percent_bogus"] <= 8.0
        result["score_distribution"]["low"] >= result["bogus_added"] * 0.20
        result["score_distribution"]["medium"] >= result["bogus_added"] * 0.20
        result["score_distribution"]["high"] >= result["bogus_added"] * 0.20
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# FRONTEND UX — Challenge Button and Word History
# =============================================================================

def challenge_ux_contract():
    """
    Contract for: Frontend Challenge button and word history display.

    Source: REQ-SCRABBLE-CHALLENGE-001, INV-CH-4, INV-CH-13,
            SEQ-CH-1, SEQ-CH-6, SEQ-CH-7

    --- UX CONTRACTS ---

    UX-CH-1: Frontend MUST have a Challenge button placed to the RIGHT
        of the Pass Turn button in the existing button area.
        Source: INV-CH-13, REQ Zone 5 resolution.

    UX-CH-2: Challenge button MUST be ENABLED at the start of each
        human turn IF last_word exists (a word has been played).
        Source: INV-CH-4, SEQ-CH-7.

    UX-CH-3: Challenge button MUST be DISABLED once the first keypress
        is detected in the word input field.
        Source: INV-CH-4, SEQ-CH-6.

    UX-CH-4: Challenge button MUST be DISABLED if no word has been
        played yet (last_word is None — e.g., start of game).
        Source: PRE-CH-3.

    UX-CH-5: Challenge button MUST be DISABLED during AI turn and
        re-enabled at the start of the next human turn (after AI plays).
        Source: SEQ-CH-7, INV-CH-6.

    UX-CH-6: On successful challenge (word bogus), the challenged word
        in the word history MUST be displayed with CSS strikethrough
        (text-decoration: line-through).
        Source: REQ source prose ("shown with strikethrough").

    UX-CH-7: On failed challenge (word valid), the word definition
        MUST be displayed in the existing status/message area below
        the buttons.
        Source: REQ definition display resolution.

    UX-CH-8: Word history MUST track and display challenge outcomes:
        - Unchallenged words: normal display
        - Challenged valid words: normal display + "(Challenged - Valid)"
        - Challenged bogus words: strikethrough + "(Challenged - Bogus)"
        Source: Derived from REQ source prose (strikethrough requirement).

    UX-CH-9: Challenge button MUST be styled consistently with existing
        buttons (Pass Turn, New Game) but visually distinct (e.g.,
        different color to indicate it is a special action).
        Source: REQ Zone 5 resolution (existing button area).

    UX-CH-10: After a failed challenge (challenger loses turn), the
        UI MUST clearly indicate that the turn was lost due to the
        challenge, then show AI's play result.
        Source: INV-CH-9.

    UX-CH-11: After a successful challenge, the UI MUST clearly
        indicate score reversal amount and that the challenger may
        now play their word.
        Source: INV-CH-10.
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CLAUSE ID SUMMARY (for CL12-E test traceability)
# =============================================================================
#
# --- Domain Constants ---
# CONST-CH-1:     Free Dictionary API URL
# CONST-CH-2:     API timeout (3 seconds)
# CONST-CH-3:     Bogus seed percentage (5-8%)
# CONST-CH-4:     Challenge outcome codes
#
# --- Game State Extension ---
# STATE-CH-1:     Game state additional keys (last_word, word_history, etc.)
# STATE-CH-2:     New game initializes challenge fields to None/empty
# STATE-CH-3:     last_word updated after every word played
# POST-PLAY-CH-1: play_word sets last_word after human play (cross-endpoint)
# POST-AI-CH-1:   execute_ai_turn sets last_word after AI play (cross-endpoint)
# POST-NEW-CH-1:  new_game initializes challenge state fields (cross-endpoint)
#
# --- Challenge Word (POST /api/challenge) ---
# PRE-CH-1:       game_over == False
# PRE-CH-2:       current_turn == "human"
# PRE-CH-3:       last_word is not None
# PRE-CH-4:       No keypress before challenge (client-enforced)
# POST-CH-1:      API 200 → outcome "valid", definition returned
# POST-CH-2:      API 200 → no score change
# POST-CH-3:      API 200 → challenger loses turn (AI plays)
# POST-CH-4:      API 200 → word_history updated (challenged, valid)
# POST-CH-5:      API 404 → outcome "bogus", score_reversed returned
# POST-CH-6:      API 404 → offending player score decreased
# POST-CH-7:      API 404 → tiles returned to BAG (not rack)
# POST-CH-8:      API 404 → no replacement tiles for offender
# POST-CH-9:      API 404 → challenger plays (turn not consumed)
# POST-CH-10:     API 404 → word_history updated (challenged, bogus)
# POST-CH-11:     API error → outcome "error", no state change
# POST-CH-12:     API error → ALL state unchanged
# POST-CH-13:     API error → no LLM escalation (FUTURE-CH-1)
# POST-CH-14:     Response excludes ai_rack
# POST-CH-15:     Response contains full game state keys
# INV-CH-1:       Human play = rack formability ONLY (no dict check)
# INV-CH-2:       AI still selects from dictionary.txt
# INV-CH-3:       dictionary.txt has 5-8% bogus words
# INV-CH-4:       Challenge only before first keypress
# INV-CH-5:       Challenge targets most recent word only
# INV-CH-6:       Both players can challenge (AMENDED by ai_challenge_contract.py)
# INV-CH-7:       Tiles to BAG on successful challenge
# INV-CH-8:       No replacement tiles for offending player
# INV-CH-9:       Failed challenge = challenger loses turn
# INV-CH-10:      Successful challenge = challenger plays
# INV-CH-11:      API error/timeout = no state change
# INV-CH-12:      LLM escalation = FUTURE ENHANCEMENT only
# INV-CH-13:      Challenge button right of Pass Turn
# INV-CH-14:      Challenge state changes are atomic (AI Panel)
# INV-CH-15:      API call completes before state mutation (AI Panel)
# SEQ-CH-1:       Challenge button click → POST /api/challenge before keypress
# SEQ-CH-2:       Extract last_word before API call
# SEQ-CH-3:       Call Free Dictionary API with last_word
# SEQ-CH-3.5:     Store API result before state mutation (AI Panel)
# SEQ-CH-4:       Score reversal AFTER API 404 only
# SEQ-CH-5:       Tile return AFTER API 404 AND AFTER score reversal
# SEQ-CH-6:       Turn assignment AFTER challenge resolution
# SEQ-CH-7:       AI turn via execute_ai_turn() after failed challenge
# ERR-CH-1:       400 for game_over == True
# ERR-CH-2:       400 for last_word is None
# ERR-CH-3:       400 for wrong turn
#
# --- Check Dictionary API (helper) ---
# PRE-API-1:      word is non-empty string
# PRE-API-2:      word lowercased before API call
# POST-API-1:     API 200 → ("valid", definition_string)
# POST-API-2:     API 404 → ("bogus", None)
# POST-API-3:     Other HTTP status → ("error", None)
# POST-API-4:     Timeout → ("error", None)
# POST-API-5:     Connection error → ("error", None)
# POST-API-6:     Definition from response[0].meanings[0].definitions[0]
# INV-API-1:      No game state modification
# INV-API-2:      Timeout == CONST-CH-2 (3 seconds)
# INV-API-3:      URL == CONST-CH-1 format
# ERR-API-1:      Never raises exceptions (returns error tuple)
#
# --- Validate Word Amendment ---
# AMEND-VAL-1:    POST-VAL-2 SUSPENDED (no dict check for human)
# AMEND-VAL-2:    INV-PLAY-4 SUSPENDED (no dict check for human)
# AMEND-VAL-3:    SEQ-PLAY-2 SUSPENDED (no dict check for human)
# AMEND-VAL-4:    POST-PLAY-11 SUSPENDED ("not in dictionary" gone)
# PRESERVED-VAL-1: POST-VAL-3 still active (rack formability)
# PRESERVED-VAL-2: Other POST-VAL clauses still active
# PRESERVED-VAL-3: AI validation unchanged (INV-CH-2)
#
# --- Seed Bogus Words (one-time script) ---
# PRE-SEED-1:     dictionary_path exists
# PRE-SEED-2:     Not already seeded (idempotent)
# POST-SEED-1:    Original words preserved + bogus added
# POST-SEED-2:    Bogus count = 5-8% of original
# POST-SEED-3:    Score distribution (low/medium/high, each >= 20%)
# POST-SEED-4:    Bogus words derived via edit distance 1-3 (deterministic)
# POST-SEED-5:    Bogus words sorted/interleaved alphabetically
# POST-SEED-6:    Returns statistics dict
# INV-SEED-1:     Original words not modified
# INV-SEED-2:     No duplicate words
# INV-SEED-3:     Only lowercase a-z characters
# INV-SEED-4:     Word length 2-15 characters
# ERR-SEED-1:     FileNotFoundError if path missing
#
# --- UX (Frontend Behavioral) ---
# UX-CH-1:        Challenge button right of Pass Turn
# UX-CH-2:        Enabled at human turn start (if last_word exists)
# UX-CH-3:        Disabled on first keypress
# UX-CH-4:        Disabled if no word played yet
# UX-CH-5:        Disabled during AI turn, re-enabled on next human turn
# UX-CH-6:        Strikethrough on bogus word in word history
# UX-CH-7:        Definition displayed in status area on valid word
# UX-CH-8:        Word history shows challenge outcomes
# UX-CH-9:        Button styled consistently but visually distinct
# UX-CH-10:       UI indicates turn loss on failed challenge
# UX-CH-11:       UI indicates score reversal on successful challenge
