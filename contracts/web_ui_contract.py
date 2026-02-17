"""
Scrabble Web UI — CL12 Behavioral Contracts
=============================================

Authoritative Source: This file is the SINGULAR contract authority (CL12-C)
for the Scrabble Web UI layer (Flask API + game orchestration).

Source Requirement: REQ-SCRABBLE-WEB-001
Manifest: REQUIREMENT_MANIFEST_WEB_UI.md

Contract Authority Chain:
    REQUIREMENT_MANIFEST_WEB_UI.md
        -> contracts/web_ui_contract.py (THIS FILE)
            -> tests/test_web_ui.py
                -> app.py + templates/index.html

Dependency: contracts/scrabble_contract.py (existing game engine contracts)
    The web UI layer calls scrabble.py functions. Those functions have their
    own contracts in scrabble_contract.py. This file specifies the ORCHESTRATION
    contracts — how the web layer composes those functions into a game.

Revision History:
    2026-02-13: Web UI contracts — game orchestration, API routes, validation
"""

from collections import Counter


# =============================================================================
# DOMAIN CONSTANTS (Contractual — values are part of the specification)
# =============================================================================

# CONST-WEB-1: Valid AI difficulty levels and their strategy function mappings.
# Source: REQ-SCRABBLE-WEB-001 Section 5 (High-Entropy Zones)
VALID_DIFFICULTIES = {
    "easy": "find_valid_word",
    "medium": "find_longest_word",
    "hard": "find_highest_scoring_word",
    # AMENDED by REQ-SCRABBLE-TRANSPARENCY-001 (POST-DIFF-1):
    # "expert" removed. Was: "find_highest_scoring_word_with_triple"
}

assert len(VALID_DIFFICULTIES) == 3, \
    "CONST-WEB-1 violation: must have exactly 3 difficulty levels (expert removed per POST-DIFF-1)"
assert all(isinstance(k, str) and isinstance(v, str)
           for k, v in VALID_DIFFICULTIES.items()), \
    "CONST-WEB-1 violation: all keys and values must be strings"

# CONST-WEB-2: Standard Scrabble bag total tile count.
TOTAL_TILES = 98

# CONST-WEB-3: Initial rack size.
INITIAL_RACK_SIZE = 7

# CONST-WEB-4: Required keys in game state response (visible to human).
GAME_STATE_KEYS = {
    "human_rack", "human_score", "ai_score", "bag_remaining",
    "game_over", "current_turn", "ai_difficulty", "message",
    "tiles_played",
}


# =============================================================================
# GAME STATE STRUCTURE (Contractual — defines server-side state shape)
# =============================================================================

def game_state_structure_contract():
    """
    Contract for: Internal game state (module-level dict)

    The game state is a server-side dict holding all game information.
    This is the AUTHORITATIVE source of truth (INV-W4).

    Source: REQ-SCRABBLE-WEB-001, Section 3.5 Lifecycle Paths

    --- STRUCTURE ---

    STATE-1: Game state MUST contain the following keys:
        - "bag": dict[str, int] — tile bag from create_bag()
        - "dictionary": set[str] — word set from load_dictionary()
        - "human_rack": list[str] — human player's tiles (uppercase)
        - "ai_rack": list[str] — AI player's tiles (uppercase)
        - "human_score": int — human cumulative score (>= 0)
        - "ai_score": int — AI cumulative score (>= 0)
        - "game_over": bool — whether game has ended
        - "current_turn": str — "human" or "ai"
        - "ai_difficulty": str — one of VALID_DIFFICULTIES keys
        - "consecutive_passes": int — count of consecutive passes (0, 1, or 2)
        - "tiles_played": int — total tiles played by both players
        - "message": str — last action message for display
        - "last_ai_word": str or None — last word played by AI (for display)
        - "last_ai_score": int or None — score of last AI word (for display)

    STATE-2: AI rack (state["ai_rack"]) MUST NEVER appear in any API
        response to the frontend.
        Rationale: INV-W9 (information hiding).
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# WEB UI: NEW GAME — POST /api/new-game
# =============================================================================

def new_game_contract():
    """
    Contract for: new_game(difficulty: str) -> dict

    Initializes a new game: creates bag, loads dictionary, deals tiles
    to both players, sets AI strategy.

    Source: REQ-SCRABBLE-WEB-001, SEQ-W1, IP-W1

    --- PRECONDITIONS ---

    PRE-NEW-1: difficulty MUST be a string.
        Rationale: Type safety.

    PRE-NEW-2: difficulty MUST be one of VALID_DIFFICULTIES keys
        ("easy", "medium", "hard", "expert").
        Rationale: Only these four map to existing strategy functions (INV-W6).

    --- POSTCONDITIONS ---

    POST-NEW-1: Return value MUST be a dict containing all keys in
        GAME_STATE_KEYS (visible state for the frontend).
        Rationale: IP-W1 defines the response shape.

    POST-NEW-2: returned["human_rack"] MUST be a list of exactly 7
        uppercase single-character strings.
        Rationale: Standard Scrabble initial hand (CONST-WEB-3).

    POST-NEW-3: returned["human_score"] MUST equal 0.
        Rationale: New game starts with zero score.

    POST-NEW-4: returned["ai_score"] MUST equal 0.
        Rationale: New game starts with zero score.

    POST-NEW-5: returned["game_over"] MUST be False.
        Rationale: Game just started.

    POST-NEW-6: returned["current_turn"] MUST equal "human".
        Rationale: Human always goes first (INV-W8).

    POST-NEW-7: returned["ai_difficulty"] MUST equal the difficulty
        argument passed in.
        Rationale: Confirms strategy selection.

    POST-NEW-8: returned["bag_remaining"] MUST equal
        TOTAL_TILES - (2 * INITIAL_RACK_SIZE) == 84.
        Rationale: 98 total tiles minus 7 for each player = 84 remaining.
        Enforces INV-W5 (tile conservation).

    POST-NEW-9: returned MUST NOT contain "ai_rack" key.
        Rationale: INV-W9 (information hiding).

    POST-NEW-10: returned["tiles_played"] MUST equal 0.
        Rationale: No tiles played yet.

    --- INVARIANTS ---

    INV-NEW-1: Dictionary MUST be loaded via scrabble.load_dictionary().
        Rationale: INV-W3 (use existing function).

    INV-NEW-2: Bag MUST be created via scrabble.create_bag().
        Rationale: INV-W7 (use existing function, don't modify).

    INV-NEW-3: Tiles MUST be drawn via scrabble.draw_from_bag().
        Rationale: INV-W7 (use existing function).

    --- SEQUENCING (Integration Contracts) ---

    SEQ-NEW-1: new_game MUST call scrabble.create_bag() to create the bag
        BEFORE drawing any tiles.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W1, IP-W7

    SEQ-NEW-2: new_game MUST call scrabble.draw_from_bag(bag, 7) exactly
        twice (once per player) AFTER creating the bag.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W1, IP-W8

    SEQ-NEW-3: new_game MUST use the dictionary loaded via
        scrabble.load_dictionary() — the same dictionary instance used
        for all subsequent find_* calls.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W1, IP-W9

    --- ERRORS ---

    ERR-NEW-1: MUST return error response (HTTP 400) with {"error": message}
        if difficulty is not one of VALID_DIFFICULTIES keys.
        Rationale: Invalid difficulty has no strategy mapping.

    --- VERIFICATION EXAMPLES ---

        new_game("hard")["human_score"] == 0
        new_game("hard")["ai_score"] == 0
        new_game("hard")["bag_remaining"] == 84
        new_game("hard")["game_over"] == False
        new_game("hard")["current_turn"] == "human"
        new_game("hard")["ai_difficulty"] == "hard"
        len(new_game("hard")["human_rack"]) == 7
        "ai_rack" not in new_game("hard")
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# WEB UI: PLAY WORD — POST /api/play-word
# =============================================================================

def play_word_contract():
    """
    Contract for: play_word(word: str) -> dict

    Human plays a word: validates against dictionary and rack, scores it,
    updates rack, refills from bag, then AI takes its turn.

    Source: REQ-SCRABBLE-WEB-001, SEQ-W2 through SEQ-W8, IP-W2

    --- PRECONDITIONS ---

    PRE-PLAY-1: word MUST be a non-empty string.
        Rationale: Empty word is not a valid play (use pass instead).

    PRE-PLAY-2: Game MUST be active (game_over == False).
        Rationale: Cannot play after game ends.

    PRE-PLAY-3: It MUST be the human player's turn (current_turn == "human").
        Rationale: INV-W8 (turn order).

    --- POSTCONDITIONS (valid word) ---

    POST-PLAY-1: If word is valid (in dictionary AND formable from rack),
        returned["valid"] MUST be True.
        Rationale: Signals successful play to frontend.

    POST-PLAY-2: If word is valid, returned["human_score"] MUST equal
        previous_human_score + scrabble.score_word(word).
        Rationale: INV-W1 (scoring via score_word only).

    POST-PLAY-3: If word is valid, returned["human_rack"] MUST contain
        the original tiles MINUS the tiles used in the word, PLUS newly
        drawn tiles from bag.
        Rationale: SEQ-W5 (remove used) + SEQ-W6 (refill).

    POST-PLAY-4: If word is valid, len(returned["human_rack"]) MUST equal
        min(7, len(previous_rack) - len(word) + tiles_available_in_bag).
        Rationale: Rack replenished up to 7, limited by bag contents.

    POST-PLAY-5: If word is valid, the response MUST contain AI's play result:
        returned["ai_word"] (str or None) and returned["ai_score"] (int).
        Rationale: AI plays immediately after human (INV-W8).

    POST-PLAY-6: If AI finds a valid word, returned["ai_score"] MUST equal
        previous_ai_score + scrabble.score_word(ai_word).
        Rationale: INV-W1 (AI scoring via score_word).

    POST-PLAY-7: If AI finds no valid word, returned["ai_word"] MUST be None
        and returned["ai_score"] MUST equal previous_ai_score (unchanged).
        Rationale: AI passes when no valid play exists.

    POST-PLAY-8: returned["bag_remaining"] MUST equal the number of tiles
        remaining in the bag after both human refill and AI refill.
        Rationale: Accurate bag count for display.

    POST-PLAY-9: returned MUST NOT contain "ai_rack" key.
        Rationale: INV-W9 (information hiding).

    POST-PLAY-10: returned["consecutive_passes"] MUST be 0 after a valid
        human play (a word play resets the pass counter).
        Rationale: Consecutive passes only count consecutive pass actions.

    --- POSTCONDITIONS (invalid word) ---

    POST-PLAY-11: If word is NOT in dictionary, returned["valid"] MUST be
        False and returned["message"] MUST contain "not in dictionary"
        (case-insensitive).
        Rationale: Clear feedback for invalid dictionary word.

    POST-PLAY-12: If word is in dictionary but NOT formable from rack,
        returned["valid"] MUST be False and returned["message"] MUST
        contain "cannot be formed" (case-insensitive).
        Rationale: Clear feedback for insufficient tiles.

    POST-PLAY-13: If word is invalid, game state MUST be unchanged —
        human_score, human_rack, ai_score, bag all remain as before.
        Rationale: Invalid play consumes nothing.

    POST-PLAY-14: If word is invalid, AI does NOT take a turn.
        Rationale: Turn not consumed by invalid play.

    --- POSTCONDITIONS (game end) ---

    POST-PLAY-15: If after both players' turns, the bag is empty AND
        either player cannot form a valid word, returned["game_over"]
        MUST be True.
        Rationale: End condition from manifest.

    --- INVARIANTS ---

    INV-PLAY-1: Human score MUST NEVER decrease.
        Rationale: Scores only increase (no penalty for invalid play).

    INV-PLAY-2: AI score MUST NEVER decrease.
        Rationale: Same as INV-PLAY-1.

    INV-PLAY-3: Validation MUST use Counter(word.lower()) <= Counter(
        tile.lower() for tile in rack) for formability check.
        Rationale: INV-W2 (Counter subset validation).

    INV-PLAY-4: Validation MUST use word.lower() in dictionary for
        dictionary membership check.
        Rationale: INV-W2 (dictionary validation).

    INV-PLAY-5: All scoring MUST invoke scrabble.score_word() — no
        inline scoring calculations.
        Rationale: INV-W1 (zero duplicate logic).

    --- SEQUENCING (Integration Contracts) ---

    SEQ-PLAY-1: play_word MUST check Counter(word) <= Counter(rack)
        BEFORE scoring or updating state.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W2, IP-W2

    SEQ-PLAY-2: play_word MUST check word.lower() in dictionary
        BEFORE scoring or updating state.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W3, IP-W2

    SEQ-PLAY-3: play_word MUST call scrabble.score_word(word)
        AFTER validation passes, BEFORE updating score.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W4, IP-W6

    SEQ-PLAY-4: play_word MUST remove used tiles from human rack
        AFTER scoring.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W5

    SEQ-PLAY-5: play_word MUST call scrabble.draw_from_bag(bag, n)
        AFTER removing used tiles.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W6, IP-W8

    SEQ-PLAY-6: play_word MUST invoke AI strategy function
        AFTER human turn completes.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W7, IP-W10

    SEQ-PLAY-7: play_word MUST call scrabble.score_word(ai_word) +
        remove AI tiles + scrabble.draw_from_bag for AI
        AFTER AI selects word.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W8, IP-W6, IP-W8

    --- ERRORS ---

    ERR-PLAY-1: MUST return error response (HTTP 400) with
        {"error": message} if game is not active (game_over == True).
        Rationale: PRE-PLAY-2 violated.

    ERR-PLAY-2: MUST return error response (HTTP 400) with
        {"error": message} if word is empty or not a string.
        Rationale: PRE-PLAY-1 violated.

    --- VERIFICATION EXAMPLES ---

        # Given rack ["Q", "U", "I", "Z", "A", "B", "C"] and "quiz" in dict:
        play_word("quiz")["valid"] == True
        play_word("quiz")["human_score"] == previous + 22

        # Given rack ["A", "B", "C", "D", "E", "F", "G"] and "xyz" not formable:
        play_word("xyz")["valid"] == False
        play_word("xyz")["human_score"] == previous  # unchanged
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# WEB UI: PASS TURN — POST /api/pass
# =============================================================================

def pass_turn_contract():
    """
    Contract for: pass_turn() -> dict

    Human passes their turn. AI still plays its turn. If both players
    pass consecutively, game ends.

    Source: REQ-SCRABBLE-WEB-001, SEQ-W9, IP-W3

    --- PRECONDITIONS ---

    PRE-PASS-1: Game MUST be active (game_over == False).
        Rationale: Cannot pass after game ends.

    PRE-PASS-2: It MUST be the human player's turn (current_turn == "human").
        Rationale: INV-W8 (turn order).

    --- POSTCONDITIONS ---

    POST-PASS-1: After human passes, AI MUST take its turn using the
        current AI strategy function.
        Rationale: INV-W8 (turns alternate), SEQ-W9.

    POST-PASS-2: If AI plays a word, returned["ai_word"] MUST be the word
        played, and returned["ai_score"] MUST be updated by
        scrabble.score_word(ai_word).
        Rationale: INV-W1 (scoring via score_word).

    POST-PASS-3: If AI also cannot play (finds no valid word), the
        consecutive_passes count increments. If consecutive_passes == 2,
        returned["game_over"] MUST be True and returned["both_passed"]
        MUST be True.
        Rationale: End condition (both pass consecutively).

    POST-PASS-4: If AI plays a word (does not pass), consecutive_passes
        MUST reset to 0.
        Rationale: Only consecutive passes trigger end.

    POST-PASS-5: returned MUST NOT contain "ai_rack" key.
        Rationale: INV-W9 (information hiding).

    POST-PASS-6: returned["human_rack"] MUST be unchanged from before
        the pass.
        Rationale: Passing does not modify human's rack.

    POST-PASS-7: returned["human_score"] MUST be unchanged from before
        the pass.
        Rationale: Passing earns zero points.

    --- SEQUENCING (Integration Contracts) ---

    SEQ-PASS-1: pass_turn MUST invoke AI strategy function(ai_rack, dictionary)
        AFTER recording human pass.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W9, IP-W10

    --- ERRORS ---

    ERR-PASS-1: MUST return error response (HTTP 400) with
        {"error": message} if game is not active.
        Rationale: PRE-PASS-1 violated.

    --- VERIFICATION EXAMPLES ---

        # Human passes, AI finds "quiz":
        pass_turn()["ai_word"] == "quiz"
        pass_turn()["ai_score"] == previous_ai + 22
        pass_turn()["human_score"] == previous_human  # unchanged

        # Human passes, AI also passes:
        pass_turn()["both_passed"] == True
        pass_turn()["game_over"] == True
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# WEB UI: GET GAME STATE — GET /api/game-state
# =============================================================================

def get_game_state_contract():
    """
    Contract for: get_game_state() -> dict

    Returns the current game state visible to the human player.

    Source: REQ-SCRABBLE-WEB-001, IP-W4

    --- PRECONDITIONS ---

    PRE-STATE-1: A game MUST have been started (new_game called at least once).
        Rationale: No state to return before first game.

    --- POSTCONDITIONS ---

    POST-STATE-1: Return value MUST be a dict containing all keys in
        GAME_STATE_KEYS.
        Rationale: Frontend needs complete state for rendering.

    POST-STATE-2: returned["human_rack"] MUST be a list of uppercase
        single-character strings.
        Rationale: Consistent tile format.

    POST-STATE-3: returned["human_score"] and returned["ai_score"]
        MUST be non-negative integers.
        Rationale: Scores never go negative.

    POST-STATE-4: returned["bag_remaining"] MUST be a non-negative integer.
        Rationale: Bag count for display.

    POST-STATE-5: returned["game_over"] MUST be a boolean.
        Rationale: Type constraint.

    POST-STATE-6: returned["current_turn"] MUST be "human" or "ai".
        Rationale: Only two players.

    POST-STATE-7: returned["ai_difficulty"] MUST be one of
        VALID_DIFFICULTIES keys.
        Rationale: CONST-WEB-1.

    POST-STATE-8: returned MUST NOT contain "ai_rack" key.
        Rationale: INV-W9 (information hiding).

    POST-STATE-9: This function MUST NOT modify game state.
        Rationale: GET is read-only.

    --- ERRORS ---

    ERR-STATE-1: MUST return error response (HTTP 400) with
        {"error": message} if no game has been started.
        Rationale: PRE-STATE-1 violated.

    --- VERIFICATION EXAMPLES ---

        get_game_state()["human_score"] >= 0
        get_game_state()["ai_score"] >= 0
        get_game_state()["bag_remaining"] >= 0
        "ai_rack" not in get_game_state()
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# WEB UI: SET DIFFICULTY — POST /api/set-difficulty
# =============================================================================

def set_difficulty_contract():
    """
    Contract for: set_difficulty(difficulty: str) -> dict

    Changes the AI strategy for the current game.

    Source: REQ-SCRABBLE-WEB-001, IP-W5

    --- PRECONDITIONS ---

    PRE-DIFF-1: difficulty MUST be a string.
        Rationale: Type safety.

    PRE-DIFF-2: difficulty MUST be one of VALID_DIFFICULTIES keys.
        Rationale: Only four valid strategies (CONST-WEB-1).

    --- POSTCONDITIONS ---

    POST-DIFF-1: returned["ai_difficulty"] MUST equal the difficulty
        argument.
        Rationale: Confirms the change.

    POST-DIFF-2: Game state ai_difficulty MUST be updated to the new
        difficulty value.
        Rationale: Subsequent AI turns use new strategy.

    POST-DIFF-3: No other game state (scores, racks, bag, turn) MUST
        be modified.
        Rationale: Difficulty change is a configuration change only.

    --- ERRORS ---

    ERR-DIFF-1: MUST return error response (HTTP 400) with
        {"error": message} if difficulty is not one of VALID_DIFFICULTIES.
        Rationale: PRE-DIFF-2 violated.

    --- VERIFICATION EXAMPLES ---

        set_difficulty("expert")["ai_difficulty"] == "expert"
        set_difficulty("easy")["ai_difficulty"] == "easy"
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# WEB UI: VALIDATE WORD FROM RACK — Helper function
# =============================================================================

def validate_word_from_rack_contract():
    """
    Contract for: validate_word_from_rack(word: str, rack: list[str],
                                           dictionary: set[str]) -> tuple[bool, str]

    Checks if a word is valid: (1) in the dictionary, AND (2) formable
    from the rack tiles. Returns (is_valid, message).

    Source: REQ-SCRABBLE-WEB-001, INV-W2

    --- PRECONDITIONS ---

    PRE-VAL-1: word MUST be a non-empty string.
        Rationale: Empty string is not a playable word.

    PRE-VAL-2: rack MUST be a list of uppercase single-character strings.
        Rationale: Rack tile format consistency.

    PRE-VAL-3: dictionary MUST be a set of lowercase strings.
        Rationale: Dictionary format from load_dictionary().

    --- POSTCONDITIONS ---

    POST-VAL-1: Returns a tuple (bool, str) where first element is
        validity and second is a human-readable message.
        Rationale: Structured result for both code and display.

    POST-VAL-2: If word.lower() is NOT in dictionary, MUST return
        (False, message) where message contains "not in dictionary".
        Rationale: INV-W2 (dictionary check).

    POST-VAL-3: If word IS in dictionary but Counter(word.lower()) is
        NOT <= Counter(tile.lower() for tile in rack), MUST return
        (False, message) where message contains "cannot be formed".
        Rationale: INV-W2 (Counter subset check).

    POST-VAL-4: If word passes both checks, MUST return (True, message)
        where message indicates success.
        Rationale: Valid play.

    POST-VAL-5: Dictionary check MUST be case-insensitive.
        Rationale: INV-10 from scrabble_contract.py (case-insensitive).

    POST-VAL-6: Rack formability check MUST be case-insensitive.
        Rationale: INV-10 (case-insensitive comparisons).

    --- INVARIANTS ---

    INV-VAL-1: This function MUST NOT modify rack or dictionary.
        Rationale: Validation is read-only.

    INV-VAL-2: Validation MUST use Counter subset check (not permutations,
        not any other method).
        Rationale: INV-W2 specifies Counter subset as the method.

    --- ERRORS ---

    ERR-VAL-1: MUST raise TypeError if word is not a string.
        Rationale: Type safety.

    ERR-VAL-2: MUST raise TypeError if rack is not a list.
        Rationale: Type safety.

    --- VERIFICATION EXAMPLES ---

        validate_word_from_rack("quiz", ["Q","U","I","Z","A","B","C"], dict_with_quiz)
            == (True, "Valid word!")
        validate_word_from_rack("xyz", ["A","B","C","D","E","F","G"], dict_with_xyz)
            == (False, "'xyz' cannot be formed from your rack")
        validate_word_from_rack("zzz", ["Z","Z","A","B","C","D","E"], dict_without_zzz)
            == (False, "'zzz' is not in the dictionary")
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# WEB UI: AI TURN EXECUTION — Internal helper
# =============================================================================

def execute_ai_turn_contract():
    """
    Contract for: execute_ai_turn(game_state: dict) -> dict

    Executes the AI player's turn: selects word using strategy function,
    scores it, updates rack, refills from bag.

    Source: REQ-SCRABBLE-WEB-001, SEQ-W7, SEQ-W8

    --- PRECONDITIONS ---

    PRE-AI-1: game_state MUST contain a valid ai_rack (list of uppercase
        single-character strings).
        Rationale: AI needs tiles to play.

    PRE-AI-2: game_state MUST contain ai_difficulty matching a key in
        VALID_DIFFICULTIES.
        Rationale: Strategy selection.

    PRE-AI-3: game_state["game_over"] MUST be False.
        Rationale: No AI turn after game ends.

    --- POSTCONDITIONS ---

    POST-AI-1: If strategy function returns a valid word, AI score MUST
        increase by the appropriate score value:
        - For "easy"/"medium": score_word(ai_word) (INV-W1)
        - For "hard"/"expert": tuple score from strategy return value (POST-AI-7)
        Rationale: INV-W1 (all scoring ultimately derived from score_word),
        but hard/expert strategies pre-compute and return the score.

    POST-AI-2: If strategy function returns a valid word, used tiles
        MUST be removed from ai_rack and replaced via draw_from_bag.
        Rationale: Same rack management as human.

    POST-AI-3: If strategy function returns None (no valid word), AI
        score MUST remain unchanged and ai_rack MUST remain unchanged.
        Rationale: AI passes.

    POST-AI-4: The strategy function used MUST match VALID_DIFFICULTIES
        mapping for current ai_difficulty.
        Rationale: INV-W6 (AI uses existing find_* functions).

    POST-AI-5: For "easy" difficulty, MUST use find_valid_word(rack, dict).
        For "medium", MUST use find_longest_word(rack, dict).
        For "hard", MUST use find_highest_scoring_word(rack, dict).
        AMENDED by REQ-SCRABBLE-TRANSPARENCY-001: "expert" removed.
        Rationale: CONST-WEB-1 mapping (3 levels per POST-DIFF-1).

    POST-AI-6: The word played by AI (if any) MUST be returned as
        ai_word for display to human.
        Rationale: Human sees what AI played.

    POST-AI-7: DEPRECATED by REQ-SCRABBLE-TRANSPARENCY-001 (POST-AI-SCORE-1).
        ALL strategies now return str. ALL scores computed via score_word().
        Was: "hard/expert return tuple, use tuple score directly."
        Now: Single scoring path for all difficulties (INV-GT-1, DM-8).
        Rationale: Use existing function return values correctly.
        Note: For "expert", the score includes the triple bonus.

    --- SEQUENCING (Integration Contracts) ---

    SEQ-AI-1: execute_ai_turn MUST call the strategy function from
        VALID_DIFFICULTIES[ai_difficulty] with (ai_rack, dictionary).
        Source: REQ-SCRABBLE-WEB-001, SEQ-W7, IP-W10

    SEQ-AI-2: If strategy returns a word, execute_ai_turn MUST call
        scrabble.score_word(word) (for easy/medium) or use tuple score
        (for hard/expert), THEN remove tiles, THEN draw_from_bag.
        Source: REQ-SCRABBLE-WEB-001, SEQ-W8, IP-W6, IP-W8

    --- ERRORS ---

    ERR-AI-1: If strategy function raises an exception, MUST treat as
        AI pass (no word played, no score change).
        Rationale: Graceful degradation.
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# WEB UI: FLASK APP LIFECYCLE
# =============================================================================

def flask_app_lifecycle_contract():
    """
    Contract for: Flask application module-level initialization

    The Flask app loads the dictionary once at startup and serves
    the HTML page at the root route.

    Source: REQ-SCRABBLE-WEB-001, Section 3.5 Lifecycle Paths

    --- SEQUENCING (Integration Contracts) ---

    SEQ-APP-1: Flask app module MUST call scrabble.load_dictionary()
        at module level (import time) to load the dictionary ONCE.
        The resulting set MUST be stored and reused for all games.
        Source: REQ-SCRABBLE-WEB-001, INV-W3, IP-W9

    SEQ-APP-2: GET / MUST serve an HTML page containing the game UI.
        The HTML MUST be a complete, self-contained page with inline
        JavaScript for API interaction.
        Source: REQ-SCRABBLE-WEB-001, Section 6

    --- INVARIANTS ---

    INV-APP-1: The dictionary MUST NOT be reloaded between games.
        Rationale: Performance — load once, reuse always.

    INV-APP-2: Only ONE game can be active at a time (module-level state).
        Rationale: Coding dojo simplicity — no concurrent games.

    INV-APP-3: scrabble.py MUST NOT be modified by the web layer.
        Rationale: INV-W7 (code purity).

    --- UX CONTRACT (Frontend Behavioral Specifications) ---

    UX-RACK-1: Frontend MUST have a keyboard event handler (keyup or input)
        for rack-aware typing feedback.
        Source: Option D (hybrid free-text with rack awareness).

    UX-RACK-2: Frontend MUST define a shake animation for invalid letter input
        (letter not available in rack).
        Source: Option D decision 1a.

    UX-RACK-3: Frontend MUST define CSS visual states (used/highlight/dim/opacity)
        for consumed rack tiles during word typing.
        Source: Option D.

    UX-RACK-4: When rack contains DUPLICATE letters (e.g., two M's),
        typing that letter multiple times MUST consume tiles LEFT-MOST FIRST.
        Each keystroke consumes the next available instance of that letter.
        Example: Rack [Z, O, W, M, N, M, E], word "MEMO":
          - Keystroke 'M' → tile index 3 (first M) highlighted
          - Keystroke 'E' → tile index 6 (E) highlighted
          - Keystroke 'M' → tile index 5 (second M) highlighted
          - Keystroke 'O' → tile index 1 (O) highlighted
        Source: Decision 1b (duplicate letter highlighting — left-most first).

    UX-GAME-OVER-1: Frontend MUST have a game-over display structure
        (overlay, modal, or distinct section).
        Source: Decision 3a (winner announcement).

    UX-GAME-OVER-2: Frontend MUST have a "Play Again" button (hidden until
        game over).
        Source: Decision 3c (play again fade-in).

    UX-AI-1: Frontend MUST have an AI "thinking" presentation element
        (animation, text, or visual indicator shown during AI turn delay).
        Source: Decision 2a (AI thinking delay).

    UX-LETTER-1: Frontend MUST contain letter point values (LETTER_POINTS
        or equivalent mapping) for tile display.
        Source: INV-W1 (letter values for tile rendering).

    CONST-WEB-1: Difficulty selector MUST include exactly four levels:
        Easy, Medium, Hard, Expert.
        Source: REQ-SCRABBLE-WEB-001 Section 5.
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CLAUSE ID SUMMARY (for CL12-E test traceability)
# =============================================================================
#
# --- Game State Structure ---
# STATE-1:     Game state dict has required keys
# STATE-2:     AI rack never in API response
#
# --- New Game (POST /api/new-game) ---
# PRE-NEW-1:   difficulty is a string
# PRE-NEW-2:   difficulty is one of VALID_DIFFICULTIES
# POST-NEW-1:  Response contains all GAME_STATE_KEYS
# POST-NEW-2:  human_rack is list of 7 uppercase chars
# POST-NEW-3:  human_score == 0
# POST-NEW-4:  ai_score == 0
# POST-NEW-5:  game_over == False
# POST-NEW-6:  current_turn == "human"
# POST-NEW-7:  ai_difficulty matches input
# POST-NEW-8:  bag_remaining == 84
# POST-NEW-9:  ai_rack not in response
# POST-NEW-10: tiles_played == 0
# INV-NEW-1:   Dictionary via load_dictionary()
# INV-NEW-2:   Bag via create_bag()
# INV-NEW-3:   Tiles via draw_from_bag()
# SEQ-NEW-1:   create_bag() before drawing
# SEQ-NEW-2:   draw_from_bag(bag, 7) x2 after bag creation
# SEQ-NEW-3:   Dictionary from load_dictionary() reused
# ERR-NEW-1:   400 for invalid difficulty
#
# --- Play Word (POST /api/play-word) ---
# PRE-PLAY-1:  word is non-empty string
# PRE-PLAY-2:  game_over == False
# PRE-PLAY-3:  current_turn == "human"
# POST-PLAY-1: valid == True for valid word
# POST-PLAY-2: human_score += score_word(word)
# POST-PLAY-3: rack updated (minus used + refill)
# POST-PLAY-4: rack size = min(7, remaining + available)
# POST-PLAY-5: AI play result included (ai_word, ai_score)
# POST-PLAY-6: AI score += score_word(ai_word) if AI plays
# POST-PLAY-7: AI word == None if AI passes
# POST-PLAY-8: bag_remaining accurate after both refills
# POST-PLAY-9: ai_rack not in response
# POST-PLAY-10: consecutive_passes reset on valid play
# POST-PLAY-11: valid == False, "not in dictionary" message
# POST-PLAY-12: valid == False, "cannot be formed" message
# POST-PLAY-13: State unchanged on invalid play
# POST-PLAY-14: AI does not play on invalid human play
# POST-PLAY-15: game_over == True when end condition met
# INV-PLAY-1:  Human score never decreases
# INV-PLAY-2:  AI score never decreases
# INV-PLAY-3:  Counter subset for formability
# INV-PLAY-4:  word.lower() in dictionary check
# INV-PLAY-5:  All scoring via score_word()
# SEQ-PLAY-1:  Counter check before scoring
# SEQ-PLAY-2:  Dictionary check before scoring
# SEQ-PLAY-3:  score_word() after validation
# SEQ-PLAY-4:  Remove tiles after scoring
# SEQ-PLAY-5:  draw_from_bag() after removal
# SEQ-PLAY-6:  AI strategy after human turn
# SEQ-PLAY-7:  AI score + tiles + draw after AI word
# ERR-PLAY-1:  400 for game_over == True
# ERR-PLAY-2:  400 for empty/non-string word
#
# --- Pass Turn (POST /api/pass) ---
# PRE-PASS-1:  game_over == False
# PRE-PASS-2:  current_turn == "human"
# POST-PASS-1: AI takes turn after human pass
# POST-PASS-2: AI score updated if AI plays
# POST-PASS-3: game_over == True if both_passed
# POST-PASS-4: consecutive_passes reset if AI plays
# POST-PASS-5: ai_rack not in response
# POST-PASS-6: human_rack unchanged on pass
# POST-PASS-7: human_score unchanged on pass
# SEQ-PASS-1:  AI strategy invoked after human pass
# ERR-PASS-1:  400 for game_over == True
#
# --- Get Game State (GET /api/game-state) ---
# PRE-STATE-1:  Game started at least once
# POST-STATE-1: Response contains all GAME_STATE_KEYS
# POST-STATE-2: human_rack is list of uppercase chars
# POST-STATE-3: Scores are non-negative integers
# POST-STATE-4: bag_remaining >= 0
# POST-STATE-5: game_over is boolean
# POST-STATE-6: current_turn is "human" or "ai"
# POST-STATE-7: ai_difficulty in VALID_DIFFICULTIES
# POST-STATE-8: ai_rack not in response
# POST-STATE-9: Function does not modify state
# ERR-STATE-1:  400 if no game started
#
# --- Set Difficulty (POST /api/set-difficulty) ---
# PRE-DIFF-1:   difficulty is a string
# PRE-DIFF-2:   difficulty in VALID_DIFFICULTIES
# POST-DIFF-1:  Response ai_difficulty matches input
# POST-DIFF-2:  Game state updated
# POST-DIFF-3:  No other state modified
# ERR-DIFF-1:   400 for invalid difficulty
#
# --- Validate Word from Rack (helper) ---
# PRE-VAL-1:    word is non-empty string
# PRE-VAL-2:    rack is list of uppercase single-char strings
# PRE-VAL-3:    dictionary is set of lowercase strings
# POST-VAL-1:   Returns (bool, str) tuple
# POST-VAL-2:   (False, "not in dictionary") when word not in dict
# POST-VAL-3:   (False, "cannot be formed") when tiles insufficient
# POST-VAL-4:   (True, message) when valid
# POST-VAL-5:   Dictionary check is case-insensitive
# POST-VAL-6:   Rack check is case-insensitive
# INV-VAL-1:    rack and dictionary not modified
# INV-VAL-2:    Uses Counter subset check
# ERR-VAL-1:    TypeError if word not string
# ERR-VAL-2:    TypeError if rack not list
#
# --- AI Turn Execution (helper) ---
# PRE-AI-1:     ai_rack is valid list
# PRE-AI-2:     ai_difficulty in VALID_DIFFICULTIES
# PRE-AI-3:     game_over == False
# POST-AI-1:    Score += appropriate value (score_word for easy/medium, tuple score for hard/expert)
# POST-AI-2:    Tiles removed + refill if word found
# POST-AI-3:    No change if no word found (AI passes)
# POST-AI-4:    Strategy matches difficulty mapping
# POST-AI-5:    Correct function per difficulty level
# POST-AI-6:    ai_word returned for display
# POST-AI-7:    Use tuple score for hard/expert, score_word for easy/medium
# SEQ-AI-1:     Strategy function called with (ai_rack, dictionary)
# SEQ-AI-2:     Score then remove then draw for AI
# ERR-AI-1:     Strategy exception = AI pass
#
# --- Flask App Lifecycle ---
# SEQ-APP-1:    load_dictionary() at module level
# SEQ-APP-2:    GET / serves HTML page
# INV-APP-1:    Dictionary not reloaded between games
# INV-APP-2:    One active game at a time
# INV-APP-3:    scrabble.py not modified
#
# --- UX (Frontend Behavioral) ---
# UX-RACK-1:    Keyboard event handler for rack-aware typing
# UX-RACK-2:    Shake animation for invalid letter input
# UX-RACK-3:    CSS visual states for consumed rack tiles
# UX-RACK-4:    Duplicate letters consumed left-most first
# UX-GAME-OVER-1: Game-over display structure
# UX-GAME-OVER-2: Play Again button (hidden until game over)
# UX-AI-1:      AI thinking presentation element
# UX-LETTER-1:  Letter point values in frontend
# CONST-WEB-1:  Difficulty selector with 4 levels
