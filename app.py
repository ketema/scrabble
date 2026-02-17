"""Scrabble Web UI — Flask application for the Scrabble game.

Contract: web_ui_contract.py
"""
import logging
import os
import socket
from collections import Counter
from flask import Flask, jsonify, request, render_template
import requests

logger = logging.getLogger(__name__)

import scrabble
from challenge_engine import ChallengeDecisionEngine

# Flask app instance (module-level) — POST-NEW-1
app = Flask(__name__)

# Module-level dictionary loading — SEQ-APP-1, INV-APP-1
# Load dictionary once at startup, reuse for all games
DICTIONARY_PATH = os.path.join(os.path.dirname(__file__), 'dictionary.txt')
DICTIONARY = scrabble.load_dictionary(DICTIONARY_PATH)

# Module-level challenge engine — SEQ-CHALLENGE-1
# Create engine after dictionary loaded
engine = ChallengeDecisionEngine(DICTIONARY)

# Module-level game state (or None before first game) — STATE-1, INV-APP-2
game_state = None

# CONST-WEB-1: Valid AI difficulty levels and their strategy function mappings
# POST-DIFF-1: Keys == {easy, medium, hard} - "expert" removed per DM-2
VALID_DIFFICULTIES = {
    "easy": "find_valid_word",
    "medium": "find_longest_word",
    "hard": "find_highest_scoring_word",
}

# CONST-CH-1: Free Dictionary API base URL
FREE_DICTIONARY_API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"

# CONST-CH-2: API timeout in seconds
API_TIMEOUT_SECONDS = 3


def calculate_rack_penalty(rack: list[str]) -> int:
    """Calculate endgame penalty for remaining rack tiles.

    Contract: calculate_rack_penalty_contract()

    Args:
        rack: List of uppercase single-letter strings

    Returns:
        Sum of LETTER_POINTS for each tile in rack

    Contract Clauses:
        PRE-PENALTY-1: rack is list of uppercase single-letter strings
        POST-PENALTY-1: Returns sum(LETTER_POINTS[letter.lower()] for letter in rack)
        POST-PENALTY-2: Empty rack returns 0
        POST-PENALTY-3: Return value >= 0
        INV-PENALTY-1: rack not modified
        INV-PENALTY-2: LETTER_POINTS not modified
        ERRORS-PENALTY-1: Non-alphabetic raises KeyError
    """
    # POST-PENALTY-2: Empty rack returns 0
    if not rack:
        return 0

    # POST-PENALTY-1: Sum of LETTER_POINTS for each tile
    # ERRORS-PENALTY-1: KeyError propagates from LETTER_POINTS lookup
    # INV-PENALTY-1: rack not modified (read-only iteration)
    # INV-PENALTY-2: LETTER_POINTS not modified (read-only lookup)
    return sum(scrabble.LETTER_POINTS[letter.lower()] for letter in rack)


def score_breakdown(word: str) -> list[dict]:
    """Generate letter-by-letter score breakdown.

    Contract: score_breakdown_contract()

    Args:
        word: Non-empty alphabetic string

    Returns:
        List of {"letter": str, "points": int} dicts

    Contract Clauses:
        PRE-BREAKDOWN-1: word is non-empty alphabetic string
        POST-BREAKDOWN-1: Returns list of {letter, points} dicts
        POST-BREAKDOWN-2: len(result) == len(word)
        POST-BREAKDOWN-3: sum(points) == score_word(word)
        POST-BREAKDOWN-4: each points == LETTER_POINTS[letter]
        INV-BREAKDOWN-1: Pure function
        ERRORS-BREAKDOWN-1: Empty string raises ValueError
    """
    # ERRORS-BREAKDOWN-1: Empty string raises ValueError
    if not word:
        raise ValueError("word cannot be empty")

    # POST-BREAKDOWN-1, POST-BREAKDOWN-2, POST-BREAKDOWN-4: One dict per letter
    # INV-BREAKDOWN-1: Pure function (no side effects)
    result = []
    for letter in word:
        result.append({
            "letter": letter.upper(),
            "points": scrabble.LETTER_POINTS[letter.lower()]
        })

    # POST-BREAKDOWN-3: Anti-theater invariant (sum matches score_word)
    # This is verified by tests, not enforced at runtime
    return result


def check_dictionary_api(word: str) -> tuple[str, str | None]:
    """Check if a word exists in the Free Dictionary API.

    Contract: check_dictionary_api_contract()

    Args:
        word: Word to check (will be lowercased)

    Returns:
        ("valid", definition) if word found (API 200)
        ("bogus", None) if word not found (API 404)
        ("error", None) if API error/timeout

    Contract Clauses:
        PRE-API-1: word must be non-empty string
        PRE-API-2: word lowercased before API call
        POST-API-1: API 200 -> ("valid", definition_string)
        POST-API-2: API 404 -> ("bogus", None)
        POST-API-3: Other HTTP status -> ("error", None)
        POST-API-4: Timeout -> ("error", None)
        POST-API-5: Connection error -> ("error", None)
        POST-API-6: Definition from response[0].meanings[0].definitions[0]
        INV-API-1: No game state modification
        INV-API-2: Timeout == CONST-CH-2 (3 seconds)
        INV-API-3: URL == CONST-CH-1 format
        ERR-API-1: Never raises exceptions (returns error tuple)
    """
    # PRE-API-1: Validate word is non-empty
    if not word:
        return ("error", None)

    # ERR-API-1: Broad exception handler to catch ALL failure modes
    try:
        # PRE-API-2: Lowercase word before API call
        # INV-API-3: Use CONST-CH-1 URL format
        url = FREE_DICTIONARY_API_URL.format(word=word.lower())

        # INV-API-2: Use CONST-CH-2 timeout (3 seconds)
        response = requests.get(url, timeout=API_TIMEOUT_SECONDS)

        # POST-API-1: API 200 -> ("valid", definition)
        if response.status_code == 200:
            # POST-API-6: Extract definition from known JSON path
            try:
                data = response.json()
                definition = data[0]["meanings"][0]["definitions"][0]["definition"]
                return ("valid", definition)
            except (KeyError, IndexError, TypeError):
                # POST-API-6: Fallback if path doesn't exist
                return ("valid", "Definition available but could not be parsed.")

        # POST-API-2: API 404 -> ("bogus", None)
        elif response.status_code == 404:
            return ("bogus", None)

        # POST-API-3: Other HTTP status -> ("error", None)
        else:
            return ("error", None)

    # POST-API-4: Timeout -> ("error", None)
    except requests.exceptions.Timeout:
        logger.warning("Dictionary API timeout for word=%s", word[:20])
        return ("error", None)

    # POST-API-5: Connection error -> ("error", None)
    except requests.exceptions.ConnectionError:
        logger.warning("Dictionary API connection error for word=%s", word[:20])
        return ("error", None)

    # ERR-API-1: Any other exception -> ("error", None)
    except Exception:
        logger.warning("Dictionary API unexpected error for word=%s", word[:20], exc_info=True)
        return ("error", None)


def validate_word_from_rack(word: str, rack: list[str], dictionary: set[str]) -> tuple[bool, str]:
    """Check if a word is valid: formable from rack ONLY.

    Contract: validate_word_from_rack_contract()
    Amendment: AMEND-VAL-1, AMEND-VAL-2, AMEND-VAL-3 (challenge mechanic)

    Args:
        word: Word to validate (case insensitive)
        rack: List of uppercase single-character strings
        dictionary: Set of lowercase words (UNUSED for human validation)

    Returns:
        (is_valid, message) tuple

    Contract Clauses:
        POST-VAL-1: Returns (bool, str) tuple
        POST-VAL-3: (False, "cannot be formed") when tiles insufficient
        POST-VAL-4: (True, message) when valid
        POST-VAL-6: Rack check is case-insensitive
        INV-VAL-1: rack and dictionary not modified
        INV-VAL-2: Uses Counter subset check
        AMEND-VAL-1: POST-VAL-2 SUSPENDED (no dictionary check for human)
        AMEND-VAL-2: INV-PLAY-4 SUSPENDED (no dictionary membership check)
        AMEND-VAL-3: SEQ-PLAY-2 SUSPENDED (no dictionary check before scoring)
    """
    # AMEND-VAL-1: Dictionary check REMOVED for human players
    # Human words validated by rack formability ONLY (INV-CH-1)

    # POST-VAL-6: Case-insensitive rack formability check
    # INV-VAL-2: Counter subset check
    word_counter = Counter(word.lower())
    rack_counter = Counter(tile.lower() for tile in rack)

    if not (word_counter <= rack_counter):
        return (False, f"'{word}' cannot be formed")

    # POST-VAL-4: Valid word
    return (True, "Valid word!")


def reverse_human_play(game_state: dict, word: str, word_score: int):
    """Reverse a human play after successful AI challenge.

    Contract Clauses:
        POST-REV-1: Decrease human score by word_score
        POST-REV-2: Return tiles to bag (not rack)
        POST-REV-3: Update word_history (mark challenged/bogus)
        INV-REV-1: No tile replacement for offender
    """
    # POST-REV-1: Reverse score
    game_state["human_score"] -= word_score

    # POST-REV-2: Return tiles to bag
    for letter in word.upper():
        if letter in game_state["bag"]:
            game_state["bag"][letter] += 1

    # POST-REV-3: Update word history
    # Find last human word in history
    for i in range(len(game_state["word_history"]) - 1, -1, -1):
        if (game_state["word_history"][i]["word"].lower() == word.lower()
            and game_state["word_history"][i]["player"] == "human"
            and not game_state["word_history"][i]["challenged"]):
            game_state["word_history"][i]["challenged"] = True
            game_state["word_history"][i]["challenge_result"] = "bogus"
            break


def execute_ai_turn(game_state: dict) -> dict:
    """Execute the AI player's turn.

    Contract: execute_ai_turn_contract()

    Args:
        game_state: Current game state dict

    Returns:
        Updated game state dict

    Contract Clauses:
        POST-AI-1: Score += score_word(ai_word) if word found
        POST-AI-2: Tiles removed + refill if word found
        POST-AI-3: No change if no word found (AI passes)
        POST-AI-4: Strategy matches difficulty mapping
        POST-AI-5: Correct function per difficulty level
        POST-AI-6: ai_word returned for display
        POST-AI-7: All strategies return str, scored via score_word()
    """
    # POST-AI-4, POST-AI-5: Strategy function selection
    difficulty = game_state.get("ai_difficulty", "medium")
    strategy_name = VALID_DIFFICULTIES.get(difficulty, "find_longest_word")
    strategy_func = getattr(scrabble, strategy_name)

    # SEQ-AI-1: Call strategy function with (ai_rack, dictionary)
    try:
        result = strategy_func(game_state.get("ai_rack", []), DICTIONARY)
    except Exception:
        # ERR-AI-1: Strategy exception = AI pass
        result = None

    if result is None:
        # POST-AI-3: AI passes — no change to score or rack
        game_state["last_ai_word"] = None
        game_state["message"] = "AI passed (no valid word found)"
        if "consecutive_passes" in game_state:
            game_state["consecutive_passes"] += 1
        # POST-PASS-GT-3: Record AI pass in word_history
        if "word_history" in game_state:
            game_state["word_history"].append({
                "player": "ai",
                "word": "PASS",
                "score": 0,
                "challenged": False,
                "challenge_result": None,
                "definition": None,
            })
        return game_state

    # POST-AI-SCORE-1, POST-AI-SCORE-2, SEQ-GT-1: Single scoring path for ALL difficulties
    # All strategies return str (POST-HIGHEST-1 amended)
    # INV-GT-1, INV-GT-8: ALL players use score_word() only
    ai_word = result
    ai_score_value = scrabble.score_word(ai_word)

    # POST-AI-1: Update AI score
    game_state["ai_score"] += ai_score_value

    # POST-AI-2: Remove tiles from AI rack
    # SEQ-AI-2: score then remove then draw
    word_tiles = list(ai_word.upper())
    for tile in word_tiles:
        game_state["ai_rack"].remove(tile)

    # Update tiles_played (if key exists)
    if "tiles_played" in game_state:
        game_state["tiles_played"] += len(word_tiles)

    # POST-AI-2: Refill AI rack from bag
    if "bag" in game_state:
        drawn = scrabble.draw_from_bag(game_state["bag"], len(word_tiles))
        game_state["ai_rack"].extend(drawn)

    # POST-AI-6: Store ai_word for display
    game_state["last_ai_word"] = ai_word
    game_state["last_ai_score"] = ai_score_value
    game_state["message"] = f"AI played '{ai_word}' for {ai_score_value} points"

    # POST-AI-CH-1: Set last_word state for challenge mechanic
    if "last_word" in game_state:
        game_state["last_word"] = ai_word
        game_state["last_word_player"] = "ai"
        game_state["last_word_score"] = ai_score_value
        # Append to word history
        if "word_history" in game_state:
            game_state["word_history"].append({
                "player": "ai",
                "word": ai_word.upper(),
                "score": ai_score_value,
                "challenged": False,
                "challenge_result": None,
                "definition": None,
                "score_breakdown": score_breakdown(ai_word),  # UX-GT-12: AI breakdown in history
            })

    # Reset consecutive passes when AI plays a word
    if "consecutive_passes" in game_state:
        game_state["consecutive_passes"] = 0

    return game_state


@app.route('/')
def index():
    """Serve the HTML game UI.

    Contract: SEQ-APP-2
    """
    return render_template('index.html')


@app.route('/api/new-game', methods=['POST'])
@app.route('/api/start-game', methods=['POST'])  # Alias for compatibility
def new_game():
    """Initialize a new game.

    Contract: new_game_contract()

    POST body: {"difficulty": str}

    Returns:
        JSON response with game state (visible keys only)

    Contract Clauses:
        PRE-NEW-2: difficulty must be one of VALID_DIFFICULTIES
        POST-NEW-1: Response contains all GAME_STATE_KEYS
        POST-NEW-2: human_rack has 7 tiles
        POST-NEW-3: human_score == 0
        POST-NEW-4: ai_score == 0
        POST-NEW-5: game_over == False
        POST-NEW-6: current_turn == "human"
        POST-NEW-7: ai_difficulty matches input
        POST-NEW-8: bag_remaining == 84
        POST-NEW-9: ai_rack not in response
        POST-NEW-10: tiles_played == 0
    """
    global game_state

    # Handle both JSON and empty POST (for test compatibility)
    data = request.get_json(silent=True) or {}
    difficulty = data.get('difficulty', 'medium')

    # ERR-NEW-1: Validate difficulty
    if difficulty not in VALID_DIFFICULTIES:
        return jsonify({"error": f"Invalid difficulty. Must be one of: {list(VALID_DIFFICULTIES.keys())}"}), 400

    # SEQ-NEW-1: Create bag BEFORE drawing tiles
    # INV-NEW-2: Bag via create_bag()
    bag = scrabble.create_bag()

    # SEQ-NEW-2: Draw tiles for both players AFTER creating bag
    # INV-NEW-3: Tiles via draw_from_bag()
    human_rack = scrabble.draw_from_bag(bag, 7)
    ai_rack = scrabble.draw_from_bag(bag, 7)

    # STATE-1: Create game state with all required keys
    game_state = {
        "bag": bag,
        "dictionary": DICTIONARY,  # SEQ-NEW-3: Reuse module-level dictionary
        "human_rack": human_rack,
        "ai_rack": ai_rack,
        "human_score": 0,  # POST-NEW-3
        "ai_score": 0,  # POST-NEW-4
        "game_over": False,  # POST-NEW-5
        "current_turn": "human",  # POST-NEW-6
        "ai_difficulty": difficulty,  # POST-NEW-7
        "consecutive_passes": 0,
        "tiles_played": 0,  # POST-NEW-10
        "message": "New game started",
        # POST-NEW-CH-1: Challenge mechanic state fields
        "last_word": None,
        "last_word_player": None,
        "last_word_score": 0,
        "word_history": [],
    }

    # POST-NEW-8: bag_remaining == 84 (98 - 14)
    bag_remaining = sum(bag.values())

    # POST-NEW-1: Return response with all GAME_STATE_KEYS
    # POST-NEW-9: ai_rack NOT in response (STATE-2)
    # POST-START-GT-1: ai_rack_count in response
    response_data = {
        "human_rack": game_state["human_rack"],
        "human_score": game_state["human_score"],
        "ai_score": game_state["ai_score"],
        "bag_remaining": bag_remaining,
        "game_over": game_state["game_over"],
        "current_turn": game_state["current_turn"],
        "ai_difficulty": game_state["ai_difficulty"],
        "message": game_state["message"],
        "tiles_played": game_state["tiles_played"],
        "ai_rack_count": len(game_state["ai_rack"]),  # POST-START-GT-1
        # POST-NEW-CH-1: Challenge state fields
        "last_word": game_state["last_word"],
        "last_word_player": game_state["last_word_player"],
        "last_word_score": game_state["last_word_score"],
        "word_history": game_state["word_history"],
    }

    return jsonify(response_data)


@app.route('/api/play-word', methods=['POST'])
def play_word():
    """Human plays a word.

    Contract: play_word_contract()

    POST body: {"word": str}

    Returns:
        JSON response with game state after both human and AI turns

    Contract Clauses:
        PRE-PLAY-2: game_over == False
        PRE-PLAY-3: current_turn == "human"
        POST-PLAY-1: valid == True for valid word
        POST-PLAY-2: human_score += score_word(word)
        POST-PLAY-3: rack updated (minus used + refill)
        POST-PLAY-5: AI play result included
        POST-PLAY-9: ai_rack not in response
        POST-PLAY-10: consecutive_passes reset on valid play
        POST-PLAY-11: "not in dictionary" message for invalid word
        POST-PLAY-12: "cannot be formed" message for unformable word
        POST-PLAY-13: State unchanged on invalid play
        POST-PLAY-14: AI does not play on invalid human play
    """
    global game_state

    # ERR-PLAY-1: Check if game is active
    if game_state is None or game_state["game_over"]:
        return jsonify({"error": "No active game"}), 400

    data = request.get_json() or {}
    word = data.get('word', '')

    # ERR-PLAY-2: Validate word is non-empty string
    if not word or not isinstance(word, str):
        return jsonify({"error": "Word must be a non-empty string"}), 400

    # SEQ-PLAY-1, SEQ-PLAY-2: Validate word (dictionary + rack)
    is_valid, message = validate_word_from_rack(word, game_state["human_rack"], DICTIONARY)

    if not is_valid:
        # POST-PLAY-13: State unchanged on invalid play
        # POST-PLAY-14: AI does not play
        # POST-PLAY-GT-1: score_breakdown included even for invalid plays (transparency)
        return jsonify({
            "valid": False,
            "message": message,
            "human_rack": game_state["human_rack"],
            "human_score": game_state["human_score"],
            "ai_score": game_state["ai_score"],
            "bag_remaining": sum(game_state["bag"].values()),
            "game_over": game_state["game_over"],
            "current_turn": game_state["current_turn"],
            "ai_difficulty": game_state["ai_difficulty"],
            "tiles_played": game_state["tiles_played"],
            "ai_rack_count": len(game_state["ai_rack"]),  # POST-PLAY-GT-2
            "score_breakdown": score_breakdown(word) if word.isalpha() else [],  # POST-PLAY-GT-1
        })

    # Valid word — process human turn
    # SEQ-PLAY-3: Score word AFTER validation
    # POST-PLAY-2: Update human score
    word_score = scrabble.score_word(word)
    game_state["human_score"] += word_score

    # SEQ-PLAY-4: Remove used tiles AFTER scoring
    word_tiles = list(word.upper())
    for tile in word_tiles:
        game_state["human_rack"].remove(tile)

    # Update tiles_played
    game_state["tiles_played"] += len(word_tiles)

    # SEQ-PLAY-5: Refill human rack AFTER removing used tiles
    drawn = scrabble.draw_from_bag(game_state["bag"], len(word_tiles))
    game_state["human_rack"].extend(drawn)

    # POST-PLAY-10: Reset consecutive passes on valid play
    game_state["consecutive_passes"] = 0

    # POST-PLAY-CH-1: Set last_word state for challenge mechanic
    game_state["last_word"] = word
    game_state["last_word_player"] = "human"
    game_state["last_word_score"] = word_score
    # Append to word history
    game_state["word_history"].append({
        "player": "human",
        "word": word.upper(),
        "score": word_score,
        "challenged": False,
        "challenge_result": None,
        "definition": None,
        "score_breakdown": score_breakdown(word),  # UX-GT-10: breakdown in history
    })

    # AI CHALLENGE DECISION — after human word scored, before AI turn
    ai_challenge = None
    should_chal, challenge_score, reasoning = engine.should_challenge(
        word, word_score, game_state["ai_score"], game_state["human_score"]
    )

    if should_chal:
        # AI challenges — call dictionary API
        api_result = check_dictionary_api(word)

        # POST-API-1/2/3: check_dictionary_api returns ("valid"/"bogus"/"error", definition)
        api_outcome, definition = api_result

        if api_outcome == "valid":
            # AI challenge fails — word is valid
            ai_challenge = {
                "challenged": True,
                "outcome": "valid",
                "word": word,
                "definition": definition,
                "challenge_score": challenge_score,
                "reasoning": reasoning,
            }
            # Mark word in history as challenged/valid
            game_state["word_history"][-1]["challenged"] = True
            game_state["word_history"][-1]["challenge_result"] = "valid"
            game_state["word_history"][-1]["definition"] = definition
            # AI loses turn (skip execute_ai_turn) — POST-PLAY-AIC-3
            game_state["last_ai_word"] = None

        elif api_outcome == "bogus":
            # AI challenge succeeds — word is bogus
            ai_challenge = {
                "challenged": True,
                "outcome": "bogus",
                "word": word,
                "definition": None,
                "challenge_score": challenge_score,
                "reasoning": reasoning,
            }
            # Reverse human play
            reverse_human_play(game_state, word, word_score)
            # AI takes turn normally (after reversal)
            game_state = execute_ai_turn(game_state)

        else:
            # API error — challenge inconclusive
            ai_challenge = {
                "challenged": True,
                "outcome": "error",
                "word": word,
                "definition": None,
                "challenge_score": challenge_score,
                "reasoning": reasoning,
            }
            # Proceed with AI turn normally (no state change)
            game_state = execute_ai_turn(game_state)
    else:
        # AI does not challenge
        ai_challenge = {
            "challenged": False,
            "outcome": None,
            "word": None,
            "definition": None,
            "challenge_score": challenge_score,
            "reasoning": reasoning,
        }
        # SEQ-PLAY-6: AI takes turn AFTER human turn completes
        # POST-PLAY-5: Include AI play result
        game_state = execute_ai_turn(game_state)

    # POST-PLAY-8: bag_remaining accurate after both refills
    bag_remaining = sum(game_state["bag"].values())

    # POST-PLAY-1: valid == True
    # POST-PLAY-5: Include AI play result (ai_word, ai_score)
    # POST-PLAY-9: ai_rack not in response
    # POST-PLAY-GT-1: score_breakdown in response
    # POST-PLAY-GT-2: ai_rack_count in response
    # POST-PLAY-GT-3: ai_score_breakdown when AI plays
    response = {
        "valid": True,
        "message": (
            f"AI challenged '{word}' — bogus! {word_score} points reversed. {game_state['message']}"
            if ai_challenge and ai_challenge.get("outcome") == "bogus"
            else f"AI challenged '{word}' — valid! AI loses its turn."
            if ai_challenge and ai_challenge.get("outcome") == "valid"
            else f"AI challenge inconclusive. You played '{word}' for {word_score} points. {game_state['message']}"
            if ai_challenge and ai_challenge.get("outcome") == "error"
            else f"You played '{word}' for {word_score} points. {game_state['message']}"
        ),
        "ai_word": game_state.get("last_ai_word"),
        "ai_challenge": ai_challenge,
        "human_rack": game_state["human_rack"],
        "human_score": game_state["human_score"],
        "ai_score": game_state["ai_score"],
        "bag_remaining": bag_remaining,
        "game_over": game_state["game_over"],
        "current_turn": game_state["current_turn"],
        "ai_difficulty": game_state["ai_difficulty"],
        "tiles_played": game_state["tiles_played"],
        "ai_rack_count": len(game_state["ai_rack"]),  # POST-PLAY-GT-2
        "score_breakdown": score_breakdown(word),  # POST-PLAY-GT-1
        # Challenge state fields
        "last_word": game_state["last_word"],
        "last_word_player": game_state["last_word_player"],
        "last_word_score": game_state["last_word_score"],
        "word_history": game_state["word_history"],
    }

    # POST-PLAY-GT-3: Add ai_score_breakdown if AI played
    if game_state.get("last_ai_word"):
        response["ai_score_breakdown"] = score_breakdown(game_state["last_ai_word"])

    return jsonify(response)


@app.route('/api/pass', methods=['POST'])
def pass_turn():
    """Human passes their turn.

    Contract: pass_turn_contract()

    Returns:
        JSON response with game state after AI turn

    Contract Clauses:
        PRE-PASS-1: game_over == False
        POST-PASS-1: AI takes turn after human pass
        POST-PASS-3: game_over == True if both_passed
        POST-PASS-4: consecutive_passes reset if AI plays
        POST-PASS-5: ai_rack not in response
        POST-PASS-6: human_rack unchanged
        POST-PASS-7: human_score unchanged
    """
    global game_state

    # ERR-PASS-1: Check if game is active
    if game_state is None:
        return jsonify({"error": "No active game"}), 400

    if game_state.get("game_over", False):
        # Game already over -- return current state with penalty info
        human_penalty = calculate_rack_penalty(game_state.get("human_rack", []))
        ai_penalty = calculate_rack_penalty(game_state.get("ai_rack", []))
        return jsonify({
            "error": "No active game",
            "message": game_state.get("message", "Game over"),
            "both_passed": True,
            "human_rack": game_state.get("human_rack", []),
            "human_score": game_state.get("human_score", 0),
            "ai_score": game_state.get("ai_score", 0),
            "bag_remaining": sum(game_state.get("bag", {}).values()),
            "game_over": True,
            "current_turn": game_state.get("current_turn", "human"),
            "ai_difficulty": game_state.get("ai_difficulty", "medium"),
            "tiles_played": game_state.get("tiles_played", 0),
            "ai_rack_count": len(game_state.get("ai_rack", [])),
            "consecutive_passes": game_state.get("consecutive_passes", 0),
            "human_penalty": human_penalty,
            "ai_penalty": ai_penalty,
            "human_remaining_tiles": game_state.get("human_rack", []),
            "ai_remaining_tiles": game_state.get("ai_rack", []),
            "last_word": game_state.get("last_word"),
            "last_word_player": game_state.get("last_word_player"),
            "last_word_score": game_state.get("last_word_score", 0),
            "word_history": game_state.get("word_history", []),
        }), 400

    # POST-PASS-7: Human score unchanged (passing earns 0 points)
    # POST-PASS-6: Human rack unchanged

    # Increment consecutive passes for human pass
    game_state["consecutive_passes"] = game_state.get("consecutive_passes", 0) + 1

    # POST-PASS-GT-2: Record human pass in word_history
    if "word_history" not in game_state:
        game_state["word_history"] = []
    game_state["word_history"].append({
        "player": "human",
        "word": "PASS",
        "score": 0,
        "challenged": False,
        "challenge_result": None,
        "definition": None,
    })

    # Check if human pass ends the game (consecutive_passes ==1 now, checking if was already 1)
    if game_state.get("consecutive_passes", 0) >= 2:
        # Both players passed consecutively
        game_state["game_over"] = True
        game_state["message"] = "Both players passed. Game over!"

        # SEQ-GT-5, POST-GAMEOVER-1 through POST-GAMEOVER-5: Apply rack penalties
        human_penalty = calculate_rack_penalty(game_state.get("human_rack", []))
        ai_penalty = calculate_rack_penalty(game_state.get("ai_rack", []))
        game_state["human_score"] = game_state.get("human_score", 0) - human_penalty
        game_state["ai_score"] = game_state.get("ai_score", 0) - ai_penalty

        return jsonify({
            "message": game_state.get("message", "Game over"),
            "both_passed": True,
            "human_rack": game_state.get("human_rack", []),
            "human_score": game_state.get("human_score", 0),
            "ai_score": game_state.get("ai_score", 0),
            "bag_remaining": sum(game_state.get("bag", {}).values()),
            "game_over": game_state.get("game_over", False),
            "current_turn": game_state.get("current_turn", "human"),
            "ai_difficulty": game_state.get("ai_difficulty", "medium"),
            "tiles_played": game_state.get("tiles_played", 0),
            "ai_rack_count": len(game_state.get("ai_rack", [])),  # POST-PASS-GT-1
            "consecutive_passes": game_state.get("consecutive_passes", 0),  # POST-PASS-GT-4
            # POST-GAMEOVER-5: Penalty breakdown fields
            "human_penalty": human_penalty,
            "ai_penalty": ai_penalty,
            "human_remaining_tiles": game_state.get("human_rack", []),
            "ai_remaining_tiles": game_state.get("ai_rack", []),  # INV-GAMEOVER-2
            # Challenge state fields
            "last_word": game_state.get("last_word"),
            "last_word_player": game_state.get("last_word_player"),
            "last_word_score": game_state.get("last_word_score", 0),
            "word_history": game_state.get("word_history", []),
        })

    # SEQ-PASS-1: AI takes turn AFTER human pass
    # POST-PASS-1: AI plays using strategy
    game_state = execute_ai_turn(game_state)

    # POST-PASS-3: Check if both passed (consecutive_passes == 2)
    both_passed = game_state["consecutive_passes"] >= 2

    # SEQ-GT-5, POST-GAMEOVER-1 through POST-GAMEOVER-5: Calculate and apply rack penalties
    # Always calculate penalties for transparency (INV-GT-7)
    human_penalty = calculate_rack_penalty(game_state.get("human_rack", []))
    ai_penalty = calculate_rack_penalty(game_state.get("ai_rack", []))
    if both_passed:
        game_state["game_over"] = True
        game_state["message"] = "Both players passed. Game over!"

        game_state["human_score"] -= human_penalty  # POST-GAMEOVER-3
        game_state["ai_score"] -= ai_penalty  # POST-GAMEOVER-4

    # POST-PASS-5: ai_rack not in response
    # POST-PASS-1: Include AI play result
    # POST-PASS-GT-1: ai_rack_count in response
    # POST-PASS-GT-4: consecutive_passes in response
    response = {
        "message": game_state.get("message", ""),
        "ai_word": game_state.get("last_ai_word"),
        "both_passed": both_passed,
        "human_rack": game_state.get("human_rack", []),
        "human_score": game_state.get("human_score", 0),
        "ai_score": game_state.get("ai_score", 0),
        "bag_remaining": sum(game_state.get("bag", {}).values()),
        "game_over": game_state.get("game_over", False),
        "current_turn": game_state.get("current_turn", "human"),
        "ai_difficulty": game_state.get("ai_difficulty", "medium"),
        "tiles_played": game_state.get("tiles_played", 0),
        "ai_rack_count": len(game_state.get("ai_rack", [])),  # POST-PASS-GT-1
        "consecutive_passes": game_state.get("consecutive_passes", 0),  # POST-PASS-GT-4
        # Challenge state fields
        "last_word": game_state.get("last_word"),
        "last_word_player": game_state.get("last_word_player"),
        "last_word_score": game_state.get("last_word_score", 0),
        "word_history": game_state.get("word_history", []),
    }

    # POST-GAMEOVER-5: Always include penalty fields for transparency (INV-GT-7)
    response["human_penalty"] = human_penalty
    response["ai_penalty"] = ai_penalty
    response["human_remaining_tiles"] = game_state.get("human_rack", [])
    response["ai_remaining_tiles"] = game_state.get("ai_rack", [])  # INV-GAMEOVER-2

    return jsonify(response)


@app.route('/api/game-state', methods=['GET'])
def get_game_state():
    """Get current game state.

    Contract: get_game_state_contract()

    Returns:
        JSON response with current game state (visible keys only)

    Contract Clauses:
        PRE-STATE-1: Game must have been started
        POST-STATE-1: Response contains all GAME_STATE_KEYS
        POST-STATE-8: ai_rack not in response
        POST-STATE-9: Function does not modify state
    """
    # ERR-STATE-1: Check if game has been started
    if game_state is None:
        return jsonify({"error": "No game started"}), 400

    # POST-STATE-9: Read-only — no state modification
    # POST-STATE-1: Return all GAME_STATE_KEYS
    # POST-STATE-8: ai_rack not in response
    # POST-STATE-GT-1: ai_rack_count in response
    return jsonify({
        "human_rack": game_state["human_rack"],
        "human_score": game_state["human_score"],
        "ai_score": game_state["ai_score"],
        "bag_remaining": sum(game_state["bag"].values()),
        "game_over": game_state["game_over"],
        "current_turn": game_state["current_turn"],
        "ai_difficulty": game_state["ai_difficulty"],
        "message": game_state["message"],
        "tiles_played": game_state["tiles_played"],
        "ai_rack_count": len(game_state["ai_rack"]),  # POST-STATE-GT-1
    })


@app.route('/api/set-difficulty', methods=['POST'])
def set_difficulty():
    """Change AI difficulty.

    Contract: set_difficulty_contract()

    POST body: {"difficulty": str}

    Returns:
        JSON response confirming difficulty change

    Contract Clauses:
        PRE-DIFF-2: difficulty must be one of VALID_DIFFICULTIES
        POST-DIFF-1: Response ai_difficulty matches input
        POST-DIFF-2: Game state updated
        POST-DIFF-3: No other state modified
    """
    global game_state

    data = request.get_json() or {}
    difficulty = data.get('difficulty', '')

    # ERR-DIFF-1: Validate difficulty
    if difficulty not in VALID_DIFFICULTIES:
        return jsonify({"error": f"Invalid difficulty. Must be one of: {list(VALID_DIFFICULTIES.keys())}"}), 400

    # POST-DIFF-2: Update game state difficulty
    # POST-DIFF-3: Only difficulty is modified
    if game_state is not None:
        game_state["ai_difficulty"] = difficulty

    # POST-DIFF-1: Confirm change
    return jsonify({
        "ai_difficulty": difficulty,
        "message": f"AI difficulty set to {difficulty}",
    })


@app.route('/api/challenge', methods=['POST'])
def challenge_word():
    """Challenge the last word played.

    Contract: challenge_word_contract()

    Returns:
        JSON response with challenge outcome and updated game state

    Contract Clauses:
        PRE-CH-1: game_over == False
        PRE-CH-2: current_turn == "human"
        PRE-CH-3: last_word is not None
        POST-CH-1: API 200 -> outcome "valid", definition returned
        POST-CH-2: API 200 -> no score change
        POST-CH-3: API 200 -> challenger loses turn (AI plays)
        POST-CH-4: API 200 -> word_history updated (challenged, valid)
        POST-CH-5: API 404 -> outcome "bogus", score_reversed returned
        POST-CH-6: API 404 -> offending player score decreased
        POST-CH-7: API 404 -> tiles returned to BAG (not rack)
        POST-CH-8: API 404 -> no replacement tiles for offender
        POST-CH-9: API 404 -> challenger plays (turn not consumed)
        POST-CH-10: API 404 -> word_history updated (challenged, bogus)
        POST-CH-11: API error -> outcome "error", no state change
        POST-CH-12: API error -> ALL state unchanged
        POST-CH-13: API error -> no LLM escalation (FUTURE-CH-1)
        POST-CH-14: Response excludes ai_rack
        POST-CH-15: Response contains full game state keys
        INV-CH-14: Challenge state changes are atomic
        INV-CH-15: API call completes before state mutation
        SEQ-CH-2: Extract last_word before API call
        SEQ-CH-3: Call Free Dictionary API with last_word
        SEQ-CH-3.5: Store API result before state mutation
        SEQ-CH-4: Score reversal AFTER API 404 only
        SEQ-CH-5: Tile return AFTER API 404 AND score reversal
        SEQ-CH-6: Turn assignment AFTER challenge resolution
        SEQ-CH-7: AI turn via execute_ai_turn() after failed challenge
        ERR-CH-1: 400 for game_over == True
        ERR-CH-2: 400 for last_word is None
        ERR-CH-3: 400 for wrong turn
    """
    global game_state

    # ERR-CH-1: PRE-CH-1 violated (game not active)
    if game_state is None or game_state["game_over"]:
        return jsonify({
            "error": "No active game",
            "ai_rack_count": len(game_state["ai_rack"]) if game_state else 0
        }), 400

    # ERR-CH-3: PRE-CH-2 violated (not human turn)
    if game_state["current_turn"] != "human":
        return jsonify({
            "error": "Not your turn",
            "ai_rack_count": len(game_state["ai_rack"])
        }), 400

    # ERR-CH-2: PRE-CH-3 violated (no word to challenge)
    if game_state["last_word"] is None:
        return jsonify({
            "error": "No word to challenge",
            "ai_rack_count": len(game_state["ai_rack"])
        }), 400

    # SEQ-CH-2: Extract last_word before API call
    challenged_word = game_state["last_word"]
    challenged_player = game_state["last_word_player"]
    challenged_score = game_state["last_word_score"]

    # SEQ-CH-3, SEQ-CH-3.5: Call API and store result before state mutation
    # INV-CH-15: API call completes before any state change
    outcome, definition = check_dictionary_api(challenged_word)

    # Find word in history to update (last entry matching challenged_word)
    word_history_index = None
    for i in range(len(game_state["word_history"]) - 1, -1, -1):
        if (game_state["word_history"][i]["word"].lower() == challenged_word.lower()
            and not game_state["word_history"][i]["challenged"]):
            word_history_index = i
            break

    if word_history_index is None:
        logger.warning("Challenge: word '%s' not found in word_history (may be already challenged)", challenged_word)

    # POST-CH-1, POST-CH-2, POST-CH-3, POST-CH-4: API 200 (word valid)
    if outcome == "valid":
        # POST-CH-4: Update word history
        if word_history_index is not None:
            game_state["word_history"][word_history_index]["challenged"] = True
            game_state["word_history"][word_history_index]["challenge_result"] = "valid"
            game_state["word_history"][word_history_index]["definition"] = definition

        # POST-CH-2: No score change (word is valid)
        # POST-CH-3: Challenger loses turn — AI plays
        # SEQ-CH-7: Execute AI turn after recording challenge result
        game_state = execute_ai_turn(game_state)

        # POST-CH-1: Return outcome, word, definition
        # POST-CHALLENGE-GT-1: ai_rack_count in response
        response = {
            "outcome": "valid",
            "word": challenged_word,
            "definition": definition,
            "message": f"Challenge failed! '{challenged_word}' is valid. {game_state['message']}",
            "ai_word": game_state.get("last_ai_word"),
            "human_rack": game_state["human_rack"],
            "human_score": game_state["human_score"],
            "ai_score": game_state["ai_score"],
            "bag_remaining": sum(game_state["bag"].values()),
            "game_over": game_state["game_over"],
            "current_turn": game_state["current_turn"],
            "ai_difficulty": game_state["ai_difficulty"],
            "tiles_played": game_state["tiles_played"],
            "ai_rack_count": len(game_state["ai_rack"]),  # POST-CHALLENGE-GT-1
            "last_word": game_state["last_word"],
            "last_word_player": game_state["last_word_player"],
            "word_history": game_state["word_history"],
        }
        return jsonify(response)

    # POST-CH-5, POST-CH-6, POST-CH-7, POST-CH-9, POST-CH-10: API 404 (word bogus)
    elif outcome == "bogus":
        # INV-CH-14: Atomic state changes — all or nothing
        # SEQ-CH-4: Score reversal AFTER API 404
        # POST-CH-6: Decrease offending player's score
        if challenged_player == "ai":
            game_state["ai_score"] -= challenged_score
        elif challenged_player == "human":
            game_state["human_score"] -= challenged_score

        # SEQ-CH-5: Tile return AFTER score reversal
        # POST-CH-7: Return tiles to BAG (not rack)
        tiles_returned = 0
        for letter in challenged_word.upper():
            if letter in game_state["bag"]:
                game_state["bag"][letter] += 1
                tiles_returned += 1

        # POST-CH-10: Update word history
        if word_history_index is not None:
            game_state["word_history"][word_history_index]["challenged"] = True
            game_state["word_history"][word_history_index]["challenge_result"] = "bogus"

        # POST-CH-9: Challenger plays (turn not consumed)
        # SEQ-CH-6: Turn assignment after challenge resolution
        # current_turn stays "human"

        # POST-CH-5: Return outcome, score_reversed, tiles_returned
        # POST-CHALLENGE-GT-1: ai_rack_count in response
        response = {
            "outcome": "bogus",
            "word": challenged_word,
            "score_reversed": challenged_score,
            "tiles_returned": tiles_returned,
            "message": f"Challenge succeeded! '{challenged_word}' is bogus. Score reversed.",
            "human_rack": game_state["human_rack"],
            "human_score": game_state["human_score"],
            "ai_score": game_state["ai_score"],
            "bag_remaining": sum(game_state["bag"].values()),
            "game_over": game_state["game_over"],
            "current_turn": game_state["current_turn"],
            "ai_difficulty": game_state["ai_difficulty"],
            "tiles_played": game_state["tiles_played"],
            "ai_rack_count": len(game_state["ai_rack"]),  # POST-CHALLENGE-GT-1
            "last_word": game_state["last_word"],
            "last_word_player": game_state["last_word_player"],
            "word_history": game_state["word_history"],
        }
        return jsonify(response)

    # POST-CH-11, POST-CH-12, POST-CH-13: API error/timeout (inconclusive)
    else:  # outcome == "error"
        # POST-CH-12: NO state change at all
        # POST-CH-11: Return error outcome
        # POST-CH-13: No LLM escalation (FUTURE-CH-1)
        # POST-CHALLENGE-GT-1: ai_rack_count in response
        response = {
            "outcome": "error",
            "word": challenged_word,
            "message": "API error or timeout. Challenge inconclusive. No state change.",
            "human_rack": game_state["human_rack"],
            "human_score": game_state["human_score"],
            "ai_score": game_state["ai_score"],
            "bag_remaining": sum(game_state["bag"].values()),
            "game_over": game_state["game_over"],
            "current_turn": game_state["current_turn"],
            "ai_difficulty": game_state["ai_difficulty"],
            "tiles_played": game_state["tiles_played"],
            "ai_rack_count": len(game_state["ai_rack"]),  # POST-CHALLENGE-GT-1
            "last_word": game_state["last_word"],
            "last_word_player": game_state["last_word_player"],
            "word_history": game_state["word_history"],
        }
        return jsonify(response)


if __name__ == '__main__':
    # Port auto-detection: start at 5000, increment until available
    port = 5000
    max_port = 5100

    while port < max_port:
        try:
            # Try to bind to the port
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(('127.0.0.1', port))
            sock.close()
            # Port is available
            break
        except OSError:
            # Port is in use, try next one
            port += 1

    if port >= max_port:
        print(f"Error: No available ports found between 5000 and {max_port}")
        exit(1)

    print(f"Starting Scrabble server on port {port}")
    app.run(debug=True, port=port)
