"""
Game Transparency & Fairness -- CL12 Behavioral Contracts
==========================================================

Authoritative Source: This file is the SINGULAR contract authority (CL12-C)
for the Game Transparency & Fairness refactoring (scoring explainability,
AI rack visibility, endgame penalties, difficulty simplification, pass
visibility, and single scoring path enforcement).

Source Requirement: REQ-SCRABBLE-TRANSPARENCY-001
Manifest: REQUIREMENT_MANIFEST_GAME_TRANSPARENCY.md
Disconnect Matrix: DM-1 through DM-8

Contract Authority Chain:
    REQUIREMENT_MANIFEST_GAME_TRANSPARENCY.md
        -> contracts/game_transparency_contract.py (THIS FILE)
            -> tests/test_game_transparency.py
                -> scrabble.py (MODIFIED -- remove tripled_score from scoring)
                   + app.py (MODIFIED -- score_breakdown, ai_rack_count,
                     rack_penalty, remove expert, pass history)
                   + templates/index.html (MODIFIED -- AI rack visual, flip
                     animation, score breakdown, penalty display, pass display)

Cross-Contract Dependencies:
    - contracts/ai_challenge_contract.py: POST-SC-* uses score values;
      verify no tripled_score dependency. CONFIRMED: challenge engine uses
      word_score passed from play_word, does not call tripled_score.
    - contracts/challenge_contract.py: POST-CH-14 excludes ai_rack from
      response. AMENDMENT NEEDED: add ai_rack_count to challenge response.
    - contracts/web_ui_contract.py: POST-NEW-9 excludes ai_rack.
      CLARIFICATION: ai_rack (tile letters) stays excluded. NEW field
      ai_rack_count (integer) is ADDED. These are not in conflict.

Revision History:
    2026-02-16: Game Transparency contracts from /design-by-contract
"""

from scrabble import LETTER_POINTS


# ===========================================================================
# DOMAIN CONSTANTS (Contractual -- values are part of the specification)
# ===========================================================================

# CONST-GT-1: Allowed difficulty levels (Expert removed per DM-2)
VALID_DIFFICULTIES_GT = {"easy", "medium", "hard"}

# CONST-GT-2: LETTER_POINTS is the SOLE source for scoring
# Imported from scrabble.py -- no alternative scoring formulas permitted
assert isinstance(LETTER_POINTS, dict), "LETTER_POINTS must be a dict"
assert len(LETTER_POINTS) == 26, "LETTER_POINTS must have 26 entries"


# ===========================================================================
# CONTRACT: score_word() -- EXISTING, NO CHANGE
# Disconnect: DM-1 (scoring fairness), DM-8 (single path)
# ===========================================================================

def score_word_authority_contract():
    """
    score_word(word: str) -> int

    This is the SOLE scoring function. Every score displayed anywhere in
    the system MUST be computable as score_word(word).

    INV-GT-1: ALL players use identical scoring formula:
        score_word(word) = sum(LETTER_POINTS[letter.lower()] for letter in word)
        No hidden bonuses. No tripled_score. No alternate formulas.
        Source: REQUIREMENT_MANIFEST_GAME_TRANSPARENCY.md INV-GT-1
        Closes: DM-1, DM-8

    INV-GT-8: No difficulty level may use a scoring formula different from
        score_word().
        Source: INV-GT-8 in manifest
        Closes: DM-1
    """
    pass


# ===========================================================================
# CONTRACT: calculate_rack_penalty(rack) -- NEW
# Disconnect: DM-6 (endgame penalty)
# ===========================================================================

def calculate_rack_penalty_contract():
    """
    calculate_rack_penalty(rack: list[str]) -> int

    Calculate the endgame penalty for a player's remaining rack tiles.
    Penalty = sum of LETTER_POINTS for each tile in rack.

    PRE-PENALTY-1: rack is a list of uppercase single-letter strings.
        Each letter MUST be a key in LETTER_POINTS (case-insensitive).
        Rationale: Rack contains standard Scrabble tiles.

    POST-PENALTY-1: Returns int == sum(LETTER_POINTS[letter.lower()]
        for letter in rack).
        Rationale: Standard Scrabble endgame penalty rule.
        Closes: DM-6

    POST-PENALTY-2: For empty rack, returns 0.
        Rationale: No tiles = no penalty. Not an error condition.

    POST-PENALTY-3: Return value >= 0.
        Rationale: All letter values are positive.

    INV-PENALTY-1: rack list is NOT modified.
        Rationale: Read-only calculation.

    INV-PENALTY-2: LETTER_POINTS is NOT modified.
        Rationale: Read-only lookup.

    INV-GT-6: Final score = raw_score - calculate_rack_penalty(rack).
        Source: INV-GT-6 in manifest
        Closes: DM-6

    ERRORS-PENALTY-1: If rack contains a non-alphabetic character,
        raises KeyError (propagated from LETTER_POINTS lookup).
        Rationale: Invalid tile should never reach this function.
    """
    pass


# ===========================================================================
# CONTRACT: score_breakdown(word) -- NEW helper
# Disconnect: DM-3 (score visibility)
# ===========================================================================

def score_breakdown_contract():
    """
    score_breakdown(word: str) -> list[dict]

    Generate letter-by-letter score breakdown for a word.

    PRE-BREAKDOWN-1: word is a non-empty string of alphabetic characters.
        Rationale: Same preconditions as score_word.

    POST-BREAKDOWN-1: Returns list of dicts, one per letter in word.
        Each dict has exactly two keys:
        {"letter": str (uppercase), "points": int}
        Rationale: Frontend needs per-letter decomposition.
        Closes: DM-3

    POST-BREAKDOWN-2: len(result) == len(word).
        Rationale: One entry per letter.

    POST-BREAKDOWN-3: sum(item["points"] for item in result) == score_word(word).
        Rationale: INV-GT-2 -- breakdown must sum to displayed total.
        This is the CRITICAL anti-theater invariant.
        Closes: DM-3

    POST-BREAKDOWN-4: For each item in result:
        item["points"] == LETTER_POINTS[item["letter"].lower()]
        Rationale: Each letter's points match the standard table.

    INV-BREAKDOWN-1: Function is pure -- no side effects.
        Rationale: Used in response building.

    ERRORS-BREAKDOWN-1: Empty string raises ValueError.
        Rationale: Fail fast on invalid input.
    """
    pass


# ===========================================================================
# CONTRACT: DIFFICULTY_STRATEGIES mapping -- AMEND
# Disconnect: DM-2 (difficulty levels)
# ===========================================================================

def difficulty_strategies_contract():
    """
    DIFFICULTY_STRATEGIES (module-level dict in app.py, currently VALID_DIFFICULTIES)

    AMEND: Remove "expert" key entirely.

    POST-DIFF-1: VALID_DIFFICULTIES keys == {"easy", "medium", "hard"}.
        "expert" MUST NOT be a key.
        Rationale: Expert removed per user decision. DM-2.
        Closes: DM-2

    POST-DIFF-2: All strategy functions mapped by VALID_DIFFICULTIES
        return a word string (str), NOT a tuple.
        Rationale: Single scoring path -- score computed via score_word().
        Closes: DM-8

    POST-DIFF-3: "easy" maps to find_valid_word.
        "medium" maps to find_longest_word.
        "hard" maps to find_highest_scoring_word.
        Rationale: Existing difficulty semantics preserved minus expert.

    INV-GT-8: No difficulty level may use a scoring formula different
        from score_word().
        Rationale: Scoring fairness.
    """
    pass


# ===========================================================================
# CONTRACT: execute_ai_turn(game_state) -- AMEND
# Disconnect: DM-1, DM-8 (scoring fairness, single path)
# ===========================================================================

def execute_ai_turn_amendment_contract():
    """
    execute_ai_turn(game_state: dict) -> dict

    AMEND: Remove expert branch. All difficulties use single scoring path.

    POST-AI-SCORE-1: For ALL difficulty levels, ai_score_value is computed
        as score_word(ai_word). NEVER from a tuple return.
        Rationale: INV-GT-1 -- identical formula for all players.
        Closes: DM-1, DM-8

    POST-AI-SCORE-2: The `if difficulty in ["hard", "expert"]` branch
        MUST be REMOVED. All strategies return str, all scores via
        score_word().
        Rationale: DM-8 -- single scoring code path.

    POST-AI-SCORE-3: execute_ai_turn MUST NOT call
        find_highest_scoring_word_with_triple() for any difficulty.
        Rationale: tripled_score eliminated from game.

    SEQ-GT-1: execute_ai_turn MUST call score_word(ai_word) for scoring.
        Source: SEQ-GT-1, IP-GT-1 (all difficulties)
        Breaks if missing: AI gets hidden scoring advantage.
    """
    pass


# ===========================================================================
# CONTRACT: play_word() response -- AMEND
# Disconnect: DM-3 (score breakdown), DM-4 (AI rack count)
# ===========================================================================

def play_word_response_amendment_contract():
    """
    play_word() -> JSON response

    AMEND: Add score_breakdown and ai_rack_count to response.

    POST-PLAY-GT-1: Response JSON includes "score_breakdown" field:
        list of {"letter": str, "points": int} for the human word.
        score_breakdown == score_breakdown(word)
        Rationale: INV-GT-2 -- scoring transparency.
        Closes: DM-3
        Source: SEQ-GT-2, IP-GT-1

    POST-PLAY-GT-2: Response JSON includes "ai_rack_count" field:
        int == len(game_state["ai_rack"]) at time of response.
        Rationale: INV-GT-4 -- AI rack countability.
        Closes: DM-4
        Source: SEQ-GT-3, IP-GT-2

    POST-PLAY-GT-3: If AI played a word, response includes
        "ai_score_breakdown" field:
        list of {"letter": str, "points": int} for the AI word.
        ai_score_breakdown == score_breakdown(ai_word)
        Rationale: INV-GT-2 -- scoring transparency for BOTH players.
        Closes: DM-3

    POST-PLAY-GT-4: sum(item["points"] for item in score_breakdown)
        == the displayed word_score for human.
        Rationale: Anti-theater -- breakdown matches total.

    INV-GT-3: Response MUST NOT contain "ai_rack" key (tile LETTERS hidden).
        Rationale: AI tile letters remain private.
        NOTE: POST-NEW-9 from web_ui_contract.py still enforced.
        ai_rack_count (integer) is a NEW field, not a violation.
    """
    pass


# ===========================================================================
# CONTRACT: pass_turn() response -- AMEND
# Disconnect: DM-4 (AI rack count), DM-7 (pass visibility)
# ===========================================================================

def pass_turn_response_amendment_contract():
    """
    pass_turn() -> JSON response

    AMEND: Add ai_rack_count, pass entry in word_history, consecutive_passes.

    POST-PASS-GT-1: Response JSON includes "ai_rack_count" field:
        int == len(game_state["ai_rack"]) at time of response.
        Rationale: INV-GT-4 -- AI rack countability.
        Closes: DM-4
        Source: SEQ-GT-4, IP-GT-2

    POST-PASS-GT-2: Human pass action MUST be recorded in word_history:
        {"player": "human", "word": "PASS", "score": 0,
         "challenged": False, "challenge_result": None, "definition": None}
        Rationale: INV-GT-9 -- state visibility.
        Closes: DM-7

    POST-PASS-GT-3: If AI passes, AI pass action MUST be recorded in word_history:
        {"player": "ai", "word": "PASS", "score": 0,
         "challenged": False, "challenge_result": None, "definition": None}
        Rationale: INV-GT-9 -- state visibility for both players.
        Closes: DM-7

    POST-PASS-GT-4: Response JSON includes "consecutive_passes" field:
        int == game_state["consecutive_passes"]
        Rationale: INV-GT-9 -- pass count visible.
        Closes: DM-7

    POST-PASS-GT-5: Response JSON ALWAYS includes penalty preview fields
        for transparency, even before game_over:
        "human_penalty": int (current rack penalty if game ended now)
        "ai_penalty": int (current AI rack penalty if game ended now)
        "human_remaining_tiles": list[str] (human rack)
        "ai_remaining_tiles": list[str] (AI rack letters -- visible only
            at game_over per INV-GAMEOVER-2, empty list otherwise)
        Rationale: INV-GT-7 -- scoring explainability at all times.
        Note: ai_remaining_tiles reveals letters ONLY when game_over == True.
        Before game_over, ai_remaining_tiles == [] (hidden per INV-GT-3).
    """
    pass


# ===========================================================================
# CONTRACT: start_game() response -- AMEND
# Disconnect: DM-2 (difficulty), DM-4 (AI rack count)
# ===========================================================================

def start_game_response_amendment_contract():
    """
    start_game() (new_game handler) -> JSON response

    AMEND: Add ai_rack_count. Difficulty validation excludes "expert".

    POST-START-GT-1: Response JSON includes "ai_rack_count" field:
        int == len(game_state["ai_rack"]) == 7 (initial draw).
        Rationale: INV-GT-4 -- AI rack countability from game start.
        Closes: DM-4
        Source: IP-GT-2

    POST-START-GT-2: If difficulty parameter == "expert", MUST reject
        with error OR default to "hard".
        Rationale: Expert removed per DM-2.
        Closes: DM-2

    POST-START-GT-3: Accepted difficulty values are exactly
        {"easy", "medium", "hard"}.
        Rationale: POST-DIFF-1.
        Closes: DM-2
        Source: SEQ-GT-10, IP-GT-5
    """
    pass


# ===========================================================================
# CONTRACT: game_over handler -- AMEND (in play_word and pass_turn)
# Disconnect: DM-6 (endgame penalty)
# ===========================================================================

def game_over_amendment_contract():
    """
    Game over handler (embedded in play_word() and pass_turn())

    AMEND: Apply rack penalties to final scores.

    SEQ-GT-5: When game_over == True, handler MUST call
        calculate_rack_penalty() for BOTH players BEFORE building
        the final response.
        Source: SEQ-GT-5, IP-GT-4
        Breaks if missing: Penalties not applied.

    POST-GAMEOVER-1: human_penalty == calculate_rack_penalty(
        game_state["human_rack"])
        Rationale: Standard Scrabble endgame rule.
        Closes: DM-6

    POST-GAMEOVER-2: ai_penalty == calculate_rack_penalty(
        game_state["ai_rack"])
        Rationale: Same rule for both players (INV-GT-1).
        Closes: DM-6

    POST-GAMEOVER-3: game_state["human_score"] -= human_penalty
        Final human_score = raw_human_score - human_penalty.
        Rationale: INV-GT-6.
        Closes: DM-6

    POST-GAMEOVER-4: game_state["ai_score"] -= ai_penalty
        Final ai_score = raw_ai_score - ai_penalty.
        Rationale: INV-GT-6 applied equally.
        Closes: DM-6

    POST-GAMEOVER-5: Response includes penalty breakdown fields:
        "human_penalty": int (penalty deducted from human)
        "ai_penalty": int (penalty deducted from AI)
        "human_remaining_tiles": list[str] (human rack at game end)
        "ai_remaining_tiles": list[str] (AI rack at game end, revealed)
        Rationale: INV-GT-7 -- penalty transparency.
        Closes: DM-6
        Source: SEQ-GT-6, IP-GT-4

    INV-GAMEOVER-1: Penalties applied EXACTLY ONCE. If game_over
        transitions from False to True, penalties computed at that
        moment. Subsequent reads of game_state show penalized scores.
        Rationale: Prevent double penalty.

    INV-GAMEOVER-2: ai_remaining_tiles reveals actual AI rack letters.
        This is the ONLY time AI rack letters are exposed.
        Rationale: User decision -- "Both racks revealed face-up at game end."
    """
    pass


# ===========================================================================
# CONTRACT: challenge_word() response -- AMEND
# Disconnect: DM-4 (AI rack count)
# ===========================================================================

def challenge_response_amendment_contract():
    """
    challenge_word() -> JSON response

    AMEND: Add ai_rack_count to challenge response.

    POST-CHALLENGE-GT-1: Response JSON includes "ai_rack_count" field:
        int == len(game_state["ai_rack"]) at time of response.
        Rationale: INV-GT-4 -- AI rack countability.
        Amendment to: POST-CH-14 (which excludes ai_rack letters).
        CLARIFICATION: ai_rack (list of letters) stays excluded.
        ai_rack_count (integer) is NEW and does not violate POST-CH-14.
        Closes: DM-4
    """
    pass


# ===========================================================================
# CONTRACT: game_state response -- AMEND
# Disconnect: DM-4 (AI rack count)
# ===========================================================================

def game_state_response_amendment_contract():
    """
    get_game_state() -> JSON response

    AMEND: Add ai_rack_count.

    POST-STATE-GT-1: Response JSON includes "ai_rack_count" field:
        int == len(game_state["ai_rack"]) at time of response.
        Rationale: INV-GT-4 -- AI rack countability.
        Closes: DM-4
    """
    pass


# ===========================================================================
# FRONTEND UX CONTRACTS
# ===========================================================================


# ===========================================================================
# UX CONTRACT: AI Rack Display -- NEW
# Disconnect: DM-4 (AI rack invisible), DM-5 (animation disconnected)
# ===========================================================================

def ai_rack_display_contract():
    """
    Frontend AI Rack Display -- UX Behavioral Contract

    UX-GT-1: AI player area MUST show N face-down tile elements where
        N == ai_rack_count from the most recent server response.
        Rationale: INV-GT-4 -- AI rack countability.
        Closes: DM-4

    UX-GT-2: Face-down tiles MUST have consistent back styling:
        - No letter visible
        - Uniform tile-back appearance (color, pattern, or blank)
        - Same dimensions as human tiles
        Rationale: INV-GT-3 -- AI tile letters hidden.
        Closes: DM-4

    UX-GT-3: ai_rack_count MUST be updated on EVERY server response
        (play_word, pass_turn, challenge_word, start_game, game_state).
        Rationale: INV-GT-5 -- count accuracy.
        Closes: DM-4

    UX-GT-4: Face-down tile count displayed MUST equal ai_rack_count
        at ALL times. If count changes (AI plays or draws), tiles are
        added/removed from the face-down display.
        Rationale: INV-GT-5 -- count accuracy.
        Closes: DM-4
    """
    pass


# ===========================================================================
# UX CONTRACT: AI Play Flip Animation -- AMEND showAiTurn()
# Disconnect: DM-5 (animation disconnected from rack)
# ===========================================================================

def ai_play_flip_animation_contract():
    """
    Frontend AI Play Flip Animation -- UX Behavioral Contract

    AMEND: Replace current tile-append animation with flip-reveal.

    UX-GT-5: When AI plays a word, N tiles (N == word.length) from the
        face-down rack MUST flip from face-down to face-up.
        Rationale: INV-GT-10 -- tiles come FROM rack.
        Closes: DM-5

    UX-GT-6: Each flipped tile MUST reveal:
        - The letter (uppercase)
        - The point value (from LETTER_POINTS)
        Rationale: User requirement -- "tiles should have their point
        values displayed."
        Closes: DM-5

    UX-GT-7: After flip-reveal completes, consumed tiles MUST be removed
        from the face-down rack display.
        Rationale: Rack count must reflect actual AI rack after play.
        Closes: DM-5

    UX-GT-8: New tiles drawn by AI MUST appear as face-down additions
        to the rack display.
        Rationale: Rack count updated to new ai_rack_count.
        Closes: DM-5

    UX-GT-9: Flip animation MUST be sequential (one tile at a time),
        NOT simultaneous.
        Rationale: User requirement -- "tiles flipping and revealing
        themselves."
        Closes: DM-5

    SEQ-GT-8: showAiTurn() MUST perform flip-reveal animation DURING
        AI word display, REPLACING the current createTile() append.
        Source: SEQ-GT-8 in manifest, IP-GT-3
        Breaks if missing: AI tiles still materialize from nothing.
    """
    pass


# ===========================================================================
# UX CONTRACT: Score Breakdown Display -- NEW
# Disconnect: DM-3 (score visibility)
# ===========================================================================

def score_breakdown_display_contract():
    """
    Frontend Score Breakdown Display -- UX Behavioral Contract

    UX-GT-10: Word history entries MUST show letter-by-letter score
        breakdown alongside the word.
        Rationale: INV-GT-2 -- scoring transparency.
        Closes: DM-3

    UX-GT-11: Breakdown format: "Q(10) U(1) E(1) R(1) N(1) S(1) = 15"
        Each letter followed by its point value in parentheses,
        space-separated, with " = total" at end.
        Rationale: User-specified format.
        Closes: DM-3

    UX-GT-12: Breakdown MUST be visible for BOTH human and AI words
        in the word history.
        Rationale: INV-GT-1 -- equal visibility for both players.
        Closes: DM-3
    """
    pass


# ===========================================================================
# UX CONTRACT: Game Over Penalty Display -- AMEND showGameOver()
# Disconnect: DM-6 (endgame penalty)
# ===========================================================================

def game_over_penalty_display_contract():
    """
    Frontend Game Over Penalty Display -- UX Behavioral Contract

    AMEND: showGameOver() to display penalty breakdown and reveal racks.

    UX-GT-13: Game over screen MUST show remaining tiles per player.
        Human tiles shown face-up (already visible).
        AI tiles shown face-up (revealed at game end).
        Rationale: INV-GT-7 -- penalty transparency.
        Closes: DM-6

    UX-GT-14: Game over screen MUST show penalty amount per player.
        Format: "Rack penalty: -X points"
        Rationale: INV-GT-7 -- penalty transparency.
        Closes: DM-6

    UX-GT-15: Both racks MUST be revealed face-up at game end.
        AI rack tiles flip from face-down to face-up.
        Rationale: User decision -- "Both racks revealed face-up at game end."
        Closes: DM-6

    UX-GT-16: Final score display MUST clearly show:
        "Raw Score - Penalty = Final Score" for EACH player.
        Rationale: INV-GT-7 -- penalty calculation visible.
        Closes: DM-6

    SEQ-GT-9: showGameOver() MUST render rack penalty display
        DURING game over display.
        Source: SEQ-GT-9 in manifest, IP-GT-4
        Breaks if missing: Penalties not visible.
    """
    pass


# ===========================================================================
# UX CONTRACT: Difficulty Selector -- AMEND
# Disconnect: DM-2 (dead difficulty level)
# ===========================================================================

def difficulty_selector_contract():
    """
    Frontend Difficulty Selector -- UX Behavioral Contract

    AMEND: Remove Expert option.

    UX-GT-17: Difficulty selector MUST offer exactly 3 options:
        Easy, Medium, Hard. No Expert option.
        Rationale: Expert merged into Hard per user decision.
        Closes: DM-2

    SEQ-GT-10: Frontend difficulty selector MUST NOT include "expert"
        value in any <option> element.
        Source: SEQ-GT-10 in manifest, IP-GT-5
        Breaks if missing: User selects Expert, backend rejects.
    """
    pass


# ===========================================================================
# UX CONTRACT: Pass Visibility -- NEW
# Disconnect: DM-7 (passes invisible)
# ===========================================================================

def pass_visibility_contract():
    """
    Frontend Pass Visibility -- UX Behavioral Contract

    UX-GT-18: Pass actions MUST appear in word history.
        Display "PASS" entry for the player who passed.
        Rationale: INV-GT-9 -- state visibility.
        Closes: DM-7

    UX-GT-19: Consecutive pass count MUST be visible in game state area.
        Either as explicit counter or inferable from pass entries in
        word history.
        Rationale: INV-GT-9 -- user can track approaching game end.
        Closes: DM-7
    """
    pass


# ===========================================================================
# CROSS-CONTRACT AMENDMENTS
# ===========================================================================

def cross_contract_amendments():
    """
    Amendments to other contracts required by Game Transparency.

    AMEND-CH-RESPONSE-1: contracts/challenge_contract.py
        POST-CH-14 says "Response MUST NOT contain ai_rack key."
        CLARIFICATION (not amendment): ai_rack_count (integer) is a
        NEW key, distinct from ai_rack (list). POST-CH-14 remains
        valid -- it prohibits the ai_rack key (tile letters). The
        new ai_rack_count key is permitted.

    AMEND-WEB-RESPONSE-1: contracts/web_ui_contract.py
        POST-NEW-9 says "ai_rack not in response."
        Same clarification: ai_rack_count is a NEW, distinct key.

    AMEND-AI-CHALLENGE-1: contracts/ai_challenge_contract.py
        POST-AI-7 says "Handle tuple vs string return types."
        SUPERSEDED: All strategies return str. Tuple handling removed.
        POST-AI-SCORE-2 in this contract takes precedence.

    AMEND-EXECUTE-AI-TURN: execute_ai_turn in app.py
        Current: if difficulty in ["hard", "expert"]: (word, score) = result
        After: ALL difficulties: ai_word = result; score = score_word(ai_word)
        Source: POST-AI-SCORE-1, POST-AI-SCORE-2

    NOTE-TRIPLED-SCORE: scrabble.find_highest_scoring_word_with_triple()
        This function is NOT deleted. It remains in scrabble.py for
        potential future use (board implementation). However, it MUST NOT
        be called from any scoring path. DIFFICULTY_STRATEGIES must not
        reference it.
    """
    pass


# ===========================================================================
# INVARIANT SUMMARY (from manifest INV-GT-1 through INV-GT-10)
# ===========================================================================

def invariant_summary():
    """
    Complete invariant listing for cross-reference.

    INV-GT-1:  Scoring Fairness -- ALL players use score_word() only.
    INV-GT-2:  Scoring Transparency -- Every score decomposable into
               visible letter-by-letter values that sum to total.
    INV-GT-3:  AI Rack Privacy -- AI tile LETTERS not visible before play.
    INV-GT-4:  AI Rack Countability -- AI tile COUNT always visible.
    INV-GT-5:  AI Rack Accuracy -- Face-down count == actual rack length.
    INV-GT-6:  Endgame Penalty -- final = raw - sum(LETTER_POINTS[tile]).
    INV-GT-7:  Penalty Transparency -- Penalty visible in game over screen.
    INV-GT-8:  Difficulty Honesty -- No difficulty uses alternate formula.
    INV-GT-9:  State Visibility -- Pass count inferable from UI.
    INV-GT-10: Animation Integrity -- Flip reveals ACTUAL rack letters.
    """
    pass


# ===========================================================================
# CLAUSE ID INDEX
# ===========================================================================
#
# --- Domain Constants ---
# CONST-GT-1:          Valid difficulties = {easy, medium, hard}
# CONST-GT-2:          LETTER_POINTS is sole scoring source
#
# --- score_word (authority confirmation) ---
# INV-GT-1:            All players use score_word() only
# INV-GT-8:            No difficulty uses alternate formula
#
# --- calculate_rack_penalty (NEW) ---
# PRE-PENALTY-1:       rack is list of uppercase single-letter strings
# POST-PENALTY-1:      returns sum of LETTER_POINTS for rack
# POST-PENALTY-2:      empty rack returns 0
# POST-PENALTY-3:      return value >= 0
# INV-PENALTY-1:       rack not modified
# INV-PENALTY-2:       LETTER_POINTS not modified
# INV-GT-6:            final = raw - penalty
# ERRORS-PENALTY-1:    non-alpha raises KeyError
#
# --- score_breakdown (NEW) ---
# PRE-BREAKDOWN-1:     word is non-empty alphabetic string
# POST-BREAKDOWN-1:    returns list of {letter, points} dicts
# POST-BREAKDOWN-2:    len(result) == len(word)
# POST-BREAKDOWN-3:    sum of points == score_word(word)
# POST-BREAKDOWN-4:    each points == LETTER_POINTS[letter]
# INV-BREAKDOWN-1:     pure function
# ERRORS-BREAKDOWN-1:  empty string raises ValueError
#
# --- DIFFICULTY_STRATEGIES (AMEND) ---
# POST-DIFF-1:         keys == {easy, medium, hard}, no expert
# POST-DIFF-2:         all strategies return str (not tuple)
# POST-DIFF-3:         easy=find_valid_word, medium=find_longest_word,
#                      hard=find_highest_scoring_word
#
# --- execute_ai_turn (AMEND) ---
# POST-AI-SCORE-1:     all difficulties: score = score_word(ai_word)
# POST-AI-SCORE-2:     tuple branch REMOVED
# POST-AI-SCORE-3:     find_highest_scoring_word_with_triple NOT called
# SEQ-GT-1:            execute_ai_turn calls score_word for scoring
#
# --- play_word() response (AMEND) ---
# POST-PLAY-GT-1:      score_breakdown in response
# POST-PLAY-GT-2:      ai_rack_count in response
# POST-PLAY-GT-3:      ai_score_breakdown in response (when AI plays)
# POST-PLAY-GT-4:      breakdown sum == displayed word_score
# INV-GT-3:            ai_rack (letters) NOT in response
#
# --- pass_turn() response (AMEND) ---
# POST-PASS-GT-1:      ai_rack_count in response
# POST-PASS-GT-2:      human pass in word_history
# POST-PASS-GT-3:      AI pass in word_history
# POST-PASS-GT-4:      consecutive_passes in response
# POST-PASS-GT-5:      penalty preview fields ALWAYS in response
#
# --- start_game() response (AMEND) ---
# POST-START-GT-1:     ai_rack_count in response
# POST-START-GT-2:     "expert" rejected (400 error)
# POST-START-GT-3:     accepted = {easy, medium, hard}
#
# --- game_over handler (AMEND) ---
# SEQ-GT-5:            calculate_rack_penalty BEFORE final response
# POST-GAMEOVER-1:     human_penalty computed
# POST-GAMEOVER-2:     ai_penalty computed
# POST-GAMEOVER-3:     human_score -= human_penalty
# POST-GAMEOVER-4:     ai_score -= ai_penalty
# POST-GAMEOVER-5:     penalty breakdown in response
# INV-GAMEOVER-1:      penalties applied exactly once
# INV-GAMEOVER-2:      AI rack revealed only at game end
#
# --- challenge_word() response (AMEND) ---
# POST-CHALLENGE-GT-1: ai_rack_count in response
#
# --- game_state() response (AMEND) ---
# POST-STATE-GT-1:     ai_rack_count in response
#
# --- Frontend UX: AI Rack Display (NEW) ---
# UX-GT-1:             N face-down tiles where N == ai_rack_count
# UX-GT-2:             consistent back styling, no letter visible
# UX-GT-3:             ai_rack_count updated on every response
# UX-GT-4:             displayed count == ai_rack_count at all times
#
# --- Frontend UX: AI Play Flip Animation (AMEND) ---
# UX-GT-5:             N tiles flip from face-down to face-up
# UX-GT-6:             flip reveals letter + point value
# UX-GT-7:             consumed tiles removed from face-down display
# UX-GT-8:             new drawn tiles appear face-down
# UX-GT-9:             sequential flip (one at a time)
# SEQ-GT-8:            flip-reveal replaces createTile append
#
# --- Frontend UX: Score Breakdown Display (NEW) ---
# UX-GT-10:            word history shows breakdown
# UX-GT-11:            format: "Q(10) U(1) ... = 15"
# UX-GT-12:            visible for BOTH human and AI words
#
# --- Frontend UX: Game Over Penalty Display (AMEND) ---
# UX-GT-13:            remaining tiles per player shown
# UX-GT-14:            penalty amount per player shown
# UX-GT-15:            both racks revealed face-up at game end
# UX-GT-16:            "Raw - Penalty = Final" format
# SEQ-GT-9:            penalty display during game over
#
# --- Frontend UX: Difficulty Selector (AMEND) ---
# UX-GT-17:            Easy/Medium/Hard only, no Expert
# SEQ-GT-10:           no "expert" in option elements
#
# --- Frontend UX: Pass Visibility (NEW) ---
# UX-GT-18:            pass actions in word history
# UX-GT-19:            consecutive pass count visible
#
# --- Cross-Contract Amendments ---
# AMEND-CH-RESPONSE-1:  ai_rack_count distinct from ai_rack
# AMEND-WEB-RESPONSE-1: ai_rack_count distinct from ai_rack
# AMEND-AI-CHALLENGE-1: POST-AI-7 tuple handling superseded
# AMEND-EXECUTE-AI-TURN: all difficulties return str
# NOTE-TRIPLED-SCORE:   function retained, not called from scoring
