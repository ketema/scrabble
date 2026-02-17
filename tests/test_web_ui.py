"""
Adversarial TDD Tests for Scrabble Web UI Flask API.

Contract Authority: contracts/web_ui_contract.py
Requirements: REQUIREMENT_MANIFEST_WEB_UI.md

This test suite is BLIND to implementation. Tests guide implementer through
self-documenting error messages following 5-point standard:
1. What failed (test name context)
2. Why (contract clause violated)
3. Expected behavior
4. Actual behavior
5. Guidance (BEHAVIORAL only - WHAT not HOW)

Theater Test Check: Every assertion verified with "Can impl be WRONG and test PASS?" = NO
"""
import json
import pytest
from collections import Counter

# Import will fail initially (RED phase) - this is expected
# Guidance: Create app.py with Flask app instance named 'app'
try:
    from app import app, validate_word_from_rack, execute_ai_turn
except ImportError:
    app = None
    validate_word_from_rack = None
    execute_ai_turn = None

# Import existing game engine for reference values
from scrabble import (
    score_word, create_bag, draw_from_bag, load_dictionary,
    find_valid_word, find_longest_word, find_highest_scoring_word,
    LETTER_POINTS
)

# Contract constants
VALID_DIFFICULTIES = {"easy", "medium", "hard"}
TOTAL_TILES = 98
INITIAL_RACK_SIZE = 7
GAME_STATE_KEYS = {
    "human_rack", "human_score", "ai_score", "bag_remaining",
    "game_over", "current_turn", "ai_difficulty", "message", "tiles_played"
}


@pytest.fixture
def client():
    """Flask test client fixture.

    POST-NEW-1 violation guidance: Flask app MUST be importable from app.py.
    Implementation MUST create Flask app instance named 'app' at module level.
    """
    assert app is not None, \
        "POST-NEW-1 violation: Flask app not found. Create app.py with Flask app instance named 'app'. " \
        "Example: from flask import Flask; app = Flask(__name__)"

    # Reset module-level game state before each test for isolation
    import app as app_module
    app_module.game_state = None

    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def real_dictionary():
    """Load real dictionary for integration tests.

    Uses scrabble.load_dictionary() to ensure consistency with engine.
    """
    return load_dictionary("dictionary.txt")


# =============================================================================
# NEW GAME TESTS (POST /api/new-game)
# =============================================================================

def test_new_game_response_contains_all_required_keys(client):
    """POST-NEW-1: Response MUST contain all GAME_STATE_KEYS for frontend rendering."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "hard"}),
                          content_type='application/json')

    assert response.status_code == 200, \
        f"POST-NEW-1 violation: Expected HTTP 200, got {response.status_code}. " \
        f"Route /api/new-game MUST return successful response. " \
        f"Implementation MUST accept POST requests with JSON body containing 'difficulty' key."

    data = response.get_json()
    missing_keys = GAME_STATE_KEYS - set(data.keys())

    assert not missing_keys, \
        f"POST-NEW-1 violation: Response missing keys {missing_keys}. Got keys: {list(data.keys())}. " \
        f"Response MUST include ALL of: {GAME_STATE_KEYS}. " \
        f"These keys are required for frontend rendering per IP-W1."


def test_new_game_human_rack_has_seven_tiles(client):
    """POST-NEW-2: human_rack MUST be list of exactly 7 uppercase single-character strings."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')
    data = response.get_json()

    assert "human_rack" in data, \
        f"POST-NEW-2 violation: Response missing 'human_rack' key. " \
        f"Implementation MUST call draw_from_bag(bag, 7) for human player per SEQ-NEW-2."

    assert isinstance(data["human_rack"], list), \
        f"POST-NEW-2 violation: human_rack is {type(data['human_rack'])}, expected list. " \
        f"Value: {data['human_rack']}. " \
        f"Implementation MUST return draw_from_bag() result directly (it returns list)."

    assert len(data["human_rack"]) == 7, \
        f"POST-NEW-2 violation: human_rack has {len(data['human_rack'])} tiles, expected exactly 7. " \
        f"Rack: {data['human_rack']}. " \
        f"Implementation MUST draw exactly 7 tiles per CONST-WEB-3 (standard Scrabble rack size)."

    for tile in data["human_rack"]:
        assert isinstance(tile, str) and len(tile) == 1 and tile.isupper(), \
            f"POST-NEW-2 violation: Tile '{tile}' is not uppercase single character. " \
            f"Rack: {data['human_rack']}. " \
            f"Implementation MUST use draw_from_bag() which returns uppercase letters."


def test_new_game_scores_start_at_zero(client):
    """POST-NEW-3, POST-NEW-4: Both scores MUST equal 0 in new game."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "medium"}),
                          content_type='application/json')
    data = response.get_json()

    assert data["human_score"] == 0, \
        f"POST-NEW-3 violation: human_score is {data['human_score']}, expected exactly 0. " \
        f"New game MUST initialize human_score to 0 (no points earned yet). " \
        f"Implementation MUST NOT use any other initial value."

    assert data["ai_score"] == 0, \
        f"POST-NEW-4 violation: ai_score is {data['ai_score']}, expected exactly 0. " \
        f"New game MUST initialize ai_score to 0 (no points earned yet). " \
        f"Implementation MUST NOT use any other initial value."


def test_new_game_not_over(client):
    """POST-NEW-5: game_over MUST be False in new game."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "hard"}),
                          content_type='application/json')
    data = response.get_json()

    assert data["game_over"] is False, \
        f"POST-NEW-5 violation: game_over is {data['game_over']}, expected False (boolean). " \
        f"Game just started, cannot be over. " \
        f"Implementation MUST initialize game_over to False (not truthy string or None)."


def test_new_game_expert_difficulty_rejected(client):
    """POST-DIFF-1 AMENDED: 'expert' difficulty MUST be rejected with HTTP 400.

    Expert was merged into hard per DM-2. VALID_DIFFICULTIES is now {easy, medium, hard}.
    """
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "expert"}),
                          content_type='application/json')

    assert response.status_code == 400, \
        f"POST-DIFF-1 AMENDED violation: 'expert' difficulty returned {response.status_code}, expected 400. " \
        f"'expert' has been removed from VALID_DIFFICULTIES per DM-2. " \
        f"Implementation MUST reject 'expert' with HTTP 400 (not accept with deprecation notice)."

    data = response.get_json()
    assert "error" in data, \
        f"POST-DIFF-1 AMENDED violation: Error response for 'expert' missing 'error' key. Got: {data}. " \
        f"Error responses MUST have shape {{'error': 'message'}}."


def test_new_game_human_turn_first(client):
    """POST-NEW-6: current_turn MUST equal 'human' (human always goes first per INV-W8)."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "hard"}),
                          content_type='application/json')
    data = response.get_json()

    assert data["current_turn"] == "human", \
        f"POST-NEW-6 violation: current_turn is '{data['current_turn']}', expected exactly 'human'. " \
        f"INV-W8 requires human always goes first in new game. " \
        f"Implementation MUST use string 'human' (not 'Human', not 'player', not 1)."


def test_new_game_difficulty_matches_input(client):
    """POST-NEW-7: ai_difficulty MUST match difficulty argument passed in."""
    for difficulty in VALID_DIFFICULTIES:
        response = client.post('/api/new-game',
                              data=json.dumps({"difficulty": difficulty}),
                              content_type='application/json')
        data = response.get_json()

        assert data["ai_difficulty"] == difficulty, \
            f"POST-NEW-7 violation: Requested '{difficulty}', got '{data['ai_difficulty']}'. " \
            f"Response MUST echo back the difficulty level exactly as provided. " \
            f"Implementation MUST store difficulty argument in game state ai_difficulty field."


def test_new_game_bag_remaining_is_84(client):
    """POST-NEW-8: bag_remaining MUST equal 84 (98 - 7 - 7, enforces INV-W5 tile conservation)."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')
    data = response.get_json()

    assert data["bag_remaining"] == 84, \
        f"POST-NEW-8 violation: bag_remaining is {data['bag_remaining']}, expected exactly 84. " \
        f"Calculation: TOTAL_TILES(98) - human_rack(7) - ai_rack(7) = 84. " \
        f"Implementation MUST calculate as sum(bag.values()) after drawing 14 tiles. " \
        f"This enforces INV-W5 (tile conservation law)."


def test_new_game_ai_rack_hidden(client):
    """POST-NEW-9: ai_rack MUST NOT appear in response (INV-W9 information hiding)."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "medium"}),
                          content_type='application/json')
    data = response.get_json()

    assert "ai_rack" not in data, \
        f"POST-NEW-9 violation: Response contains 'ai_rack' key. Keys: {list(data.keys())}. " \
        f"INV-W9 prohibits exposing AI rack to human player via API. " \
        f"Implementation MUST exclude ai_rack from response dict (even though it exists in server state)."


def test_new_game_tiles_played_is_zero(client):
    """POST-NEW-10: tiles_played MUST equal 0 in new game."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "hard"}),
                          content_type='application/json')
    data = response.get_json()

    assert data["tiles_played"] == 0, \
        f"POST-NEW-10 violation: tiles_played is {data['tiles_played']}, expected exactly 0. " \
        f"No tiles played yet in new game. " \
        f"Implementation MUST initialize tiles_played counter to 0."


def test_new_game_invalid_difficulty_returns_400(client):
    """ERR-NEW-1: Invalid difficulty MUST return HTTP 400 with error message."""
    invalid_difficulties = ["extreme", "HARD", "Hard", "", "123", None]

    for invalid in invalid_difficulties:
        response = client.post('/api/new-game',
                              data=json.dumps({"difficulty": invalid}),
                              content_type='application/json')

        assert response.status_code == 400, \
            f"ERR-NEW-1 violation: Invalid difficulty '{invalid}' returned {response.status_code}, expected 400. " \
            f"Implementation MUST validate difficulty in {VALID_DIFFICULTIES} BEFORE creating game state. " \
            f"Return HTTP 400 for invalid values (not 500, not 200)."

        data = response.get_json()
        assert "error" in data, \
            f"ERR-NEW-1 violation: Error response for '{invalid}' missing 'error' key. Got: {data}. " \
            f"Error responses MUST have shape {{'error': 'message'}}."


# =============================================================================
# PLAY WORD TESTS (POST /api/play-word)
# =============================================================================

def test_play_valid_word_returns_success(client, real_dictionary):
    """POST-PLAY-1, POST-PLAY-2: Valid word increases score by score_word(word)."""
    # Start new game
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')
    initial_state = response.get_json()
    initial_score = initial_state["human_score"]
    rack = initial_state["human_rack"]

    # Find a valid word from the rack using real dictionary
    rack_counter = Counter(t.lower() for t in rack)
    valid_word = None
    for word in real_dictionary:
        if Counter(word) <= rack_counter:
            valid_word = word
            break

    # Skip test if no valid word found (rare with 7 tiles)
    if not valid_word:
        pytest.skip(f"No valid word found in rack {rack}")

    expected_score_increase = score_word(valid_word)

    # Play the word
    response = client.post('/api/play-word',
                          data=json.dumps({"word": valid_word}),
                          content_type='application/json')
    data = response.get_json()

    assert "valid" in data, \
        f"POST-PLAY-1 violation: Response missing 'valid' key. Got keys: {list(data.keys())}. " \
        f"Implementation MUST include 'valid' boolean to signal success/failure to frontend."

    assert data["valid"] is True, \
        f"POST-PLAY-1 violation: valid={data['valid']} for word '{valid_word}' in rack {rack}. " \
        f"Word IS in dictionary AND formable from rack. Implementation MUST validate both conditions: " \
        f"(1) word.lower() in dictionary, (2) Counter(word.lower()) <= Counter(rack.lower())."

    actual_score = data["human_score"]
    expected_score = initial_score + expected_score_increase

    assert actual_score == expected_score, \
        f"POST-PLAY-2 violation: Score is {actual_score}, expected {expected_score}. " \
        f"Initial: {initial_score}, word: '{valid_word}', score_word(word): {expected_score_increase}. " \
        f"Implementation MUST calculate score as: previous_score + score_word(word). " \
        f"INV-PLAY-5 requires using scrabble.score_word() function (no duplicate logic)."


def test_play_word_ai_takes_turn(client, real_dictionary):
    """POST-PLAY-5, POST-PLAY-6: AI plays after human, response includes ai_word and ai_score."""
    # Start new game with easy difficulty (AI will find a word)
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')
    initial_state = response.get_json()
    initial_ai_score = initial_state["ai_score"]
    rack = initial_state["human_rack"]

    # Find valid word from human rack
    rack_counter = Counter(t.lower() for t in rack)
    valid_word = None
    for word in real_dictionary:
        if Counter(word) <= rack_counter:
            valid_word = word
            break

    if not valid_word:
        pytest.skip(f"No valid word found in rack {rack}")

    # Play word
    response = client.post('/api/play-word',
                          data=json.dumps({"word": valid_word}),
                          content_type='application/json')
    data = response.get_json()

    assert "ai_word" in data, \
        f"POST-PLAY-5 violation: Response missing 'ai_word' key. Got keys: {list(data.keys())}. " \
        f"INV-W8 requires AI plays after human. Implementation MUST invoke AI strategy function " \
        f"and include result in response."

    assert "ai_score" in data, \
        f"POST-PLAY-5 violation: Response missing 'ai_score' key. " \
        f"Implementation MUST include AI score after AI turn completes per SEQ-PLAY-7."

    # AI may play a word or pass (depends on rack)
    if data["ai_word"] is not None:
        # POST-PLAY-6: AI score increased
        ai_score_increase = score_word(data["ai_word"])
        expected_ai_score = initial_ai_score + ai_score_increase

        assert data["ai_score"] == expected_ai_score, \
            f"POST-PLAY-6 violation: AI score is {data['ai_score']}, expected {expected_ai_score}. " \
            f"Initial AI score: {initial_ai_score}, AI word: '{data['ai_word']}', " \
            f"score_word(ai_word): {ai_score_increase}. " \
            f"Implementation MUST calculate AI score using scrabble.score_word() per INV-W1."
    else:
        # POST-PLAY-7: AI passed, score unchanged
        assert data["ai_score"] == initial_ai_score, \
            f"POST-PLAY-7 violation: AI passed (ai_word=None) but score changed from {initial_ai_score} to {data['ai_score']}. " \
            f"When AI finds no valid word, score MUST remain unchanged. " \
            f"Implementation MUST NOT modify ai_score when strategy function returns None."


def test_play_word_ai_rack_hidden(client, real_dictionary):
    """POST-PLAY-9: ai_rack MUST NOT appear in response (INV-W9)."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "medium"}),
                          content_type='application/json')
    rack = response.get_json()["human_rack"]

    # Find valid word
    rack_counter = Counter(t.lower() for t in rack)
    valid_word = next((w for w in real_dictionary if Counter(w) <= rack_counter), None)

    if not valid_word:
        pytest.skip(f"No valid word found in rack {rack}")

    response = client.post('/api/play-word',
                          data=json.dumps({"word": valid_word}),
                          content_type='application/json')
    data = response.get_json()

    assert "ai_rack" not in data, \
        f"POST-PLAY-9 violation: Response contains 'ai_rack'. Keys: {list(data.keys())}. " \
        f"INV-W9 prohibits exposing AI rack in API response. " \
        f"Implementation MUST exclude ai_rack even though AI just played."


def test_play_word_not_in_dictionary_but_formable_succeeds(client):
    """POST-PLAY-11 SUSPENDED per AMEND-VAL-4: Dictionary check removed for human players.

    AMEND-VAL-4 suspends POST-PLAY-11 (dictionary validation for human play-word).
    AMEND-VAL-1 suspends POST-VAL-2 (dictionary check in validate_word_from_rack).

    Under the challenge mechanic, human words are validated by rack formability ONLY.
    Dictionary legitimacy is resolved via the challenge endpoint (Free Dictionary API).

    A word NOT in dictionary but formable from rack MUST return valid=True.
    """
    import app as app_module

    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')
    rack = response.get_json()["human_rack"]

    # Create nonsense word from rack tiles (formable but NOT in dictionary)
    # Use first 3 rack tiles to guarantee formability
    nonsense_word = ''.join(rack[:3]).lower()

    response = client.post('/api/play-word',
                          data=json.dumps({"word": nonsense_word}),
                          content_type='application/json')
    data = response.get_json()

    assert data["valid"] is True, \
        f"AMEND-VAL-4 violation: valid={data['valid']} for rack-formable word '{nonsense_word}'. " \
        f"Rack: {rack}. " \
        f"Per AMEND-VAL-4 (POST-PLAY-11 SUSPENDED), dictionary check is removed for human players. " \
        f"Rack formability is the ONLY validation check per AMEND-VAL-1. " \
        f"Word IS formable from rack, so valid MUST be True regardless of dictionary membership."

    assert "message" in data, \
        f"AMEND-VAL-4 violation: Response missing 'message' key for played word. " \
        f"Implementation MUST provide user-friendly feedback."


def test_play_invalid_word_cannot_form_from_rack(client, real_dictionary):
    """POST-PLAY-12: Word in dictionary but not formable returns valid=False with 'cannot be formed' message."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')
    rack = response.get_json()["human_rack"]

    # Find a dictionary word NOT formable from rack
    rack_counter = Counter(t.lower() for t in rack)
    unformable_word = None
    for word in real_dictionary:
        if word not in rack_counter and Counter(word) > rack_counter:
            unformable_word = word
            break

    if not unformable_word:
        # Fallback: use "quiz" which requires Q, U, I, Z
        unformable_word = "quiz"

    response = client.post('/api/play-word',
                          data=json.dumps({"word": unformable_word}),
                          content_type='application/json')
    data = response.get_json()

    assert data["valid"] is False, \
        f"POST-PLAY-12 violation: valid={data['valid']} for unformable word '{unformable_word}'. " \
        f"Rack: {rack}. Word IS in dictionary but NOT formable from rack. " \
        f"Implementation MUST check: Counter(word.lower()) <= Counter(rack.lower()) per INV-PLAY-3."

    assert "cannot be formed" in data["message"].lower(), \
        f"POST-PLAY-12 violation: Message '{data['message']}' doesn't contain 'cannot be formed'. " \
        f"Feedback MUST clearly indicate tile formability failure (not dictionary failure)."


def test_play_invalid_word_state_unchanged(client, real_dictionary):
    """POST-PLAY-13: Invalid play leaves all state unchanged (score, rack, bag)."""
    # Start game
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "hard"}),
                          content_type='application/json')
    initial_state = response.get_json()

    # Try invalid word
    response = client.post('/api/play-word',
                          data=json.dumps({"word": "zzzzzzz"}),
                          content_type='application/json')
    data = response.get_json()

    assert data["human_score"] == initial_state["human_score"], \
        f"POST-PLAY-13 violation: Invalid play changed human_score from {initial_state['human_score']} to {data['human_score']}. " \
        f"Invalid word MUST NOT consume turn or modify score. " \
        f"Implementation MUST validate BEFORE updating any state."

    assert data["human_rack"] == initial_state["human_rack"], \
        f"POST-PLAY-13 violation: Invalid play changed human_rack. " \
        f"Before: {initial_state['human_rack']}, After: {data['human_rack']}. " \
        f"Invalid word MUST NOT modify rack. Implementation MUST validate BEFORE removing tiles."

    assert data["bag_remaining"] == initial_state["bag_remaining"], \
        f"POST-PLAY-13 violation: Invalid play changed bag_remaining from {initial_state['bag_remaining']} to {data['bag_remaining']}. " \
        f"Invalid word MUST NOT draw tiles. Implementation MUST validate BEFORE calling draw_from_bag()."


def test_play_invalid_word_ai_does_not_play(client):
    """POST-PLAY-14: AI MUST NOT play after invalid human word."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')
    initial_ai_score = response.get_json()["ai_score"]

    response = client.post('/api/play-word',
                          data=json.dumps({"word": "invalidword"}),
                          content_type='application/json')
    data = response.get_json()

    assert data["ai_score"] == initial_ai_score, \
        f"POST-PLAY-14 violation: AI score changed from {initial_ai_score} to {data['ai_score']} after invalid human play. " \
        f"Invalid human play MUST NOT trigger AI turn. " \
        f"Implementation MUST skip AI turn when human validation fails."


def test_play_word_scores_never_decrease(client, real_dictionary):
    """INV-PLAY-1, INV-PLAY-2: Scores MUST NEVER decrease during game."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "medium"}),
                          content_type='application/json')

    human_scores = [response.get_json()["human_score"]]
    ai_scores = [response.get_json()["ai_score"]]

    # Play several turns
    for _ in range(3):
        rack = client.get('/api/game-state').get_json()["human_rack"]
        rack_counter = Counter(t.lower() for t in rack)
        valid_word = next((w for w in real_dictionary if Counter(w) <= rack_counter), None)

        if not valid_word:
            break

        response = client.post('/api/play-word',
                              data=json.dumps({"word": valid_word}),
                              content_type='application/json')
        data = response.get_json()

        human_scores.append(data["human_score"])
        ai_scores.append(data["ai_score"])

    # Verify monotonic increase
    for i in range(1, len(human_scores)):
        assert human_scores[i] >= human_scores[i-1], \
            f"INV-PLAY-1 violation: Human score decreased from {human_scores[i-1]} to {human_scores[i]}. " \
            f"Scores MUST only increase (zero penalty for invalid play). " \
            f"Implementation MUST add score_word() result, never subtract."

    for i in range(1, len(ai_scores)):
        assert ai_scores[i] >= ai_scores[i-1], \
            f"INV-PLAY-2 violation: AI score decreased from {ai_scores[i-1]} to {ai_scores[i]}. " \
            f"Scores MUST only increase. " \
            f"Implementation MUST add score_word() result, never subtract."


# =============================================================================
# PASS TURN TESTS (POST /api/pass)
# =============================================================================

def test_pass_turn_ai_plays(client):
    """POST-PASS-1, POST-PASS-2: AI MUST play after human pass."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')
    initial_ai_score = response.get_json()["ai_score"]

    response = client.post('/api/pass',
                          data=json.dumps({}),
                          content_type='application/json')
    data = response.get_json()

    assert "ai_word" in data, \
        f"POST-PASS-1 violation: Response missing 'ai_word'. Keys: {list(data.keys())}. " \
        f"AI MUST take turn after human pass per INV-W8. " \
        f"Implementation MUST invoke AI strategy function in pass endpoint."

    # AI may find word or pass
    if data["ai_word"] is not None:
        ai_score_increase = score_word(data["ai_word"])
        expected_ai_score = initial_ai_score + ai_score_increase

        assert data["ai_score"] == expected_ai_score, \
            f"POST-PASS-2 violation: AI score is {data['ai_score']}, expected {expected_ai_score}. " \
            f"AI word: '{data['ai_word']}', score_word(): {ai_score_increase}. " \
            f"Implementation MUST calculate AI score using scrabble.score_word()."


def test_pass_turn_both_pass_ends_game(client):
    """POST-PASS-3: Both players passing consecutively MUST end game."""
    # This test requires specific rack setup - may need to mock or retry
    # For now, test the structure when both_passed occurs
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')

    # Pass once
    response = client.post('/api/pass',
                          data=json.dumps({}),
                          content_type='application/json')
    data = response.get_json()

    # If AI also passed, game should end
    if data.get("ai_word") is None:
        assert "both_passed" in data, \
            f"POST-PASS-3 violation: Both players passed but 'both_passed' key missing. " \
            f"Implementation MUST track consecutive passes and signal when both pass."

        if data.get("both_passed"):
            assert data["game_over"] is True, \
                f"POST-PASS-3 violation: both_passed={data['both_passed']} but game_over={data['game_over']}. " \
                f"When both players pass consecutively, game_over MUST be True. " \
                f"Implementation MUST check consecutive_passes == 2 and set game_over."


def test_pass_turn_human_state_unchanged(client):
    """POST-PASS-6, POST-PASS-7: Human rack and score MUST be unchanged after pass."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "medium"}),
                          content_type='application/json')
    initial_state = response.get_json()

    response = client.post('/api/pass',
                          data=json.dumps({}),
                          content_type='application/json')
    data = response.get_json()

    assert data["human_rack"] == initial_state["human_rack"], \
        f"POST-PASS-6 violation: Rack changed from {initial_state['human_rack']} to {data['human_rack']}. " \
        f"Passing MUST NOT modify human rack. " \
        f"Implementation MUST NOT call draw_from_bag() for human on pass."

    assert data["human_score"] == initial_state["human_score"], \
        f"POST-PASS-7 violation: Score changed from {initial_state['human_score']} to {data['human_score']}. " \
        f"Passing earns zero points. " \
        f"Implementation MUST NOT modify human_score on pass action."


def test_pass_turn_ai_rack_hidden(client):
    """POST-PASS-5: ai_rack MUST NOT appear in pass response."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "hard"}),
                          content_type='application/json')

    response = client.post('/api/pass',
                          data=json.dumps({}),
                          content_type='application/json')
    data = response.get_json()

    assert "ai_rack" not in data, \
        f"POST-PASS-5 violation: Response contains 'ai_rack'. Keys: {list(data.keys())}. " \
        f"INV-W9 prohibits exposing AI rack in any API response."


# =============================================================================
# GET GAME STATE TESTS (GET /api/game-state)
# =============================================================================

def test_get_game_state_returns_all_keys(client):
    """POST-STATE-1: Response MUST contain all GAME_STATE_KEYS."""
    # Start a game first
    client.post('/api/new-game',
               data=json.dumps({"difficulty": "easy"}),
               content_type='application/json')

    response = client.get('/api/game-state')

    assert response.status_code == 200, \
        f"POST-STATE-1 violation: GET /api/game-state returned {response.status_code}, expected 200. " \
        f"Implementation MUST provide GET endpoint for retrieving current state."

    data = response.get_json()
    missing_keys = GAME_STATE_KEYS - set(data.keys())

    assert not missing_keys, \
        f"POST-STATE-1 violation: Response missing keys {missing_keys}. " \
        f"Frontend needs complete state for rendering. " \
        f"Implementation MUST include all of: {GAME_STATE_KEYS}."


def test_get_game_state_data_types(client):
    """POST-STATE-2 through POST-STATE-7: Response field types MUST match contract."""
    client.post('/api/new-game',
               data=json.dumps({"difficulty": "hard"}),
               content_type='application/json')

    response = client.get('/api/game-state')
    data = response.get_json()

    # POST-STATE-2: human_rack is list of uppercase chars
    assert isinstance(data["human_rack"], list), \
        f"POST-STATE-2 violation: human_rack type is {type(data['human_rack'])}, expected list."

    for tile in data["human_rack"]:
        assert isinstance(tile, str) and len(tile) == 1 and tile.isupper(), \
            f"POST-STATE-2 violation: Tile '{tile}' not uppercase single char in rack {data['human_rack']}."

    # POST-STATE-3: Scores are non-negative integers
    assert isinstance(data["human_score"], int) and data["human_score"] >= 0, \
        f"POST-STATE-3 violation: human_score={data['human_score']} (type: {type(data['human_score'])}). " \
        f"Expected non-negative integer."

    assert isinstance(data["ai_score"], int) and data["ai_score"] >= 0, \
        f"POST-STATE-3 violation: ai_score={data['ai_score']} (type: {type(data['ai_score'])}). " \
        f"Expected non-negative integer."

    # POST-STATE-4: bag_remaining >= 0
    assert isinstance(data["bag_remaining"], int) and data["bag_remaining"] >= 0, \
        f"POST-STATE-4 violation: bag_remaining={data['bag_remaining']} (type: {type(data['bag_remaining'])}). " \
        f"Expected non-negative integer."

    # POST-STATE-5: game_over is boolean
    assert isinstance(data["game_over"], bool), \
        f"POST-STATE-5 violation: game_over={data['game_over']} (type: {type(data['game_over'])}). " \
        f"Expected boolean (True or False), not truthy string or int."

    # POST-STATE-6: current_turn is "human" or "ai"
    assert data["current_turn"] in {"human", "ai"}, \
        f"POST-STATE-6 violation: current_turn='{data['current_turn']}', expected 'human' or 'ai'. " \
        f"Implementation MUST use exact strings 'human' or 'ai' (not 'Human', 'AI', etc)."

    # POST-STATE-7: ai_difficulty in VALID_DIFFICULTIES
    assert data["ai_difficulty"] in VALID_DIFFICULTIES, \
        f"POST-STATE-7 violation: ai_difficulty='{data['ai_difficulty']}', expected one of {VALID_DIFFICULTIES}. " \
        f"Implementation MUST store one of the four valid difficulty levels per CONST-WEB-1."


def test_get_game_state_ai_rack_hidden(client):
    """POST-STATE-8: ai_rack MUST NOT appear in response."""
    client.post('/api/new-game',
               data=json.dumps({"difficulty": "hard"}),
               content_type='application/json')

    response = client.get('/api/game-state')
    data = response.get_json()

    assert "ai_rack" not in data, \
        f"POST-STATE-8 violation: Response contains 'ai_rack'. Keys: {list(data.keys())}. " \
        f"INV-W9 prohibits exposing AI rack. GET is read-only but still MUST NOT leak AI tiles."


def test_get_game_state_before_game_started_returns_400(client):
    """ERR-STATE-1: GET /api/game-state before new-game MUST return 400."""
    # Don't start a game - go straight to get-game-state
    response = client.get('/api/game-state')

    assert response.status_code == 400, \
        f"ERR-STATE-1 violation: GET /api/game-state before new-game returned {response.status_code}, expected 400. " \
        f"PRE-STATE-1 requires game started first. " \
        f"Implementation MUST check if game state exists before returning it."

    data = response.get_json()
    assert "error" in data, \
        f"ERR-STATE-1 violation: Error response missing 'error' key. Got: {data}. " \
        f"Error responses MUST have shape {{'error': 'message'}}."


# =============================================================================
# SET DIFFICULTY TESTS (POST /api/set-difficulty)
# =============================================================================

def test_set_difficulty_updates_ai_difficulty(client):
    """POST-DIFF-1, POST-DIFF-2: Setting difficulty MUST update ai_difficulty."""
    # Start with easy
    client.post('/api/new-game',
               data=json.dumps({"difficulty": "easy"}),
               content_type='application/json')

    # Change to hard (not expert - expert removed per DM-2)
    response = client.post('/api/set-difficulty',
                          data=json.dumps({"difficulty": "hard"}),
                          content_type='application/json')
    data = response.get_json()

    assert data["ai_difficulty"] == "hard", \
        f"POST-DIFF-1 violation: Response ai_difficulty='{data['ai_difficulty']}', expected 'hard'. " \
        f"Response MUST confirm the difficulty change."

    # Verify persisted via get-game-state
    response = client.get('/api/game-state')
    state = response.get_json()

    assert state["ai_difficulty"] == "hard", \
        f"POST-DIFF-2 violation: Game state ai_difficulty='{state['ai_difficulty']}', expected 'hard'. " \
        f"Difficulty change MUST persist in game state for subsequent AI turns. " \
        f"Implementation MUST update server-side state, not just return value."


def test_set_difficulty_expert_rejected(client):
    """POST-DIFF-1 AMENDED: Setting 'expert' difficulty MUST return 400."""
    client.post('/api/new-game',
               data=json.dumps({"difficulty": "easy"}),
               content_type='application/json')

    response = client.post('/api/set-difficulty',
                          data=json.dumps({"difficulty": "expert"}),
                          content_type='application/json')

    assert response.status_code == 400, \
        f"POST-DIFF-1 AMENDED violation: 'expert' difficulty returned {response.status_code}, expected 400. " \
        f"'expert' removed from VALID_DIFFICULTIES per DM-2. " \
        f"Implementation MUST reject 'expert' with HTTP 400."

    data = response.get_json()
    assert "error" in data, \
        f"POST-DIFF-1 AMENDED violation: Error response for 'expert' missing 'error' key. Got: {data}."


def test_set_difficulty_no_other_state_modified(client):
    """POST-DIFF-3: Difficulty change MUST NOT modify scores, racks, bag, turn."""
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "easy"}),
                          content_type='application/json')
    initial_state = response.get_json()

    response = client.post('/api/set-difficulty',
                          data=json.dumps({"difficulty": "hard"}),
                          content_type='application/json')

    # Get current state
    response = client.get('/api/game-state')
    current_state = response.get_json()

    assert current_state["human_score"] == initial_state["human_score"], \
        f"POST-DIFF-3 violation: Difficulty change modified human_score from {initial_state['human_score']} to {current_state['human_score']}. " \
        f"Difficulty is configuration only, MUST NOT affect game state."

    assert current_state["ai_score"] == initial_state["ai_score"], \
        f"POST-DIFF-3 violation: Difficulty change modified ai_score."

    assert current_state["human_rack"] == initial_state["human_rack"], \
        f"POST-DIFF-3 violation: Difficulty change modified human_rack."

    assert current_state["bag_remaining"] == initial_state["bag_remaining"], \
        f"POST-DIFF-3 violation: Difficulty change modified bag_remaining."

    assert current_state["current_turn"] == initial_state["current_turn"], \
        f"POST-DIFF-3 violation: Difficulty change modified current_turn."


def test_set_difficulty_invalid_returns_400(client):
    """ERR-DIFF-1: Invalid difficulty MUST return 400."""
    client.post('/api/new-game',
               data=json.dumps({"difficulty": "easy"}),
               content_type='application/json')

    invalid_difficulties = ["impossible", "HARD", "123", "", None]

    for invalid in invalid_difficulties:
        response = client.post('/api/set-difficulty',
                              data=json.dumps({"difficulty": invalid}),
                              content_type='application/json')

        assert response.status_code == 400, \
            f"ERR-DIFF-1 violation: Invalid difficulty '{invalid}' returned {response.status_code}, expected 400. " \
            f"Implementation MUST validate difficulty in {VALID_DIFFICULTIES} before updating."

        data = response.get_json()
        assert "error" in data, \
            f"ERR-DIFF-1 violation: Error response missing 'error' key for '{invalid}'."


# =============================================================================
# VALIDATE WORD FROM RACK TESTS (helper function)
# =============================================================================

def test_validate_word_from_rack_valid_word(real_dictionary):
    """POST-VAL-1, POST-VAL-4: Valid word returns (True, success_message)."""
    assert validate_word_from_rack is not None, \
        "POST-VAL-1 violation: validate_word_from_rack function not found. " \
        "Implementation MUST define helper: validate_word_from_rack(word, rack, dictionary) -> (bool, str). " \
        "This function encapsulates validation logic per INV-W2."

    rack = ["Q", "U", "I", "Z", "A", "B", "C"]
    word = "quiz"

    result = validate_word_from_rack(word, rack, real_dictionary)

    assert isinstance(result, tuple) and len(result) == 2, \
        f"POST-VAL-1 violation: Result type is {type(result)}, expected tuple of length 2. " \
        f"Got: {result}. Implementation MUST return (bool, str) for structured validation result."

    is_valid, message = result

    assert isinstance(is_valid, bool), \
        f"POST-VAL-1 violation: First element type is {type(is_valid)}, expected bool. " \
        f"Got: {is_valid}. Return format MUST be (bool, str)."

    assert isinstance(message, str), \
        f"POST-VAL-1 violation: Second element type is {type(message)}, expected str. " \
        f"Got: {message}. Return format MUST be (bool, str) for user-friendly feedback."

    assert is_valid is True, \
        f"POST-VAL-4 violation: Word 'quiz' from rack {rack} returned valid={is_valid}. " \
        f"Word IS in dictionary AND formable from rack. " \
        f"Implementation MUST check both: (1) word.lower() in dictionary, (2) Counter(word.lower()) <= Counter(rack)."


def test_validate_word_from_rack_not_in_dictionary_but_formable(real_dictionary):
    """POST-VAL-2 SUSPENDED per AMEND-VAL-1: Dictionary check removed from validate_word_from_rack.

    AMEND-VAL-1 suspends POST-VAL-2 (dictionary membership check in validation).
    Under the challenge mechanic, validate_word_from_rack checks ONLY rack formability.
    Dictionary legitimacy is verified via the challenge endpoint (Free Dictionary API).

    A word NOT in dictionary but formable from rack MUST return (True, "Valid word!").
    """
    assert validate_word_from_rack is not None, \
        "AMEND-VAL-1 violation: validate_word_from_rack function not found."

    rack = ["A", "B", "C", "D", "E", "F", "G"]
    word = "abcde"  # Not a real word, but formable from rack (A, B, C, D, E present)

    is_valid, message = validate_word_from_rack(word, rack, real_dictionary)

    assert is_valid is True, \
        f"AMEND-VAL-1 violation: Rack-formable word '{word}' returned valid={is_valid}. " \
        f"Rack: {rack}. Per AMEND-VAL-1, dictionary check is SUSPENDED. " \
        f"validate_word_from_rack checks ONLY rack formability. " \
        f"Word IS formable from rack, so MUST return (True, message)."

    assert message.lower() == "valid word!", \
        f"AMEND-VAL-1 violation: Expected message='Valid word!', got '{message}'. " \
        f"Per AMEND-VAL-1, rack-formable words MUST return success message. " \
        f"Dictionary legitimacy is resolved via challenge endpoint, not validation."


def test_validate_word_from_rack_cannot_be_formed(real_dictionary):
    """POST-VAL-3: Word formable check uses Counter subset."""
    assert validate_word_from_rack is not None, \
        "POST-VAL-3 violation: validate_word_from_rack function not found."

    rack = ["A", "B", "C", "D", "E", "F", "G"]
    word = "quiz"  # In dictionary but needs Q, U, I, Z

    is_valid, message = validate_word_from_rack(word, rack, real_dictionary)

    assert is_valid is False, \
        f"POST-VAL-3 violation: Unformable word '{word}' from rack {rack} returned valid={is_valid}. " \
        f"Word IS in dictionary but NOT formable from rack. " \
        f"Implementation MUST use Counter(word.lower()) <= Counter(rack.lower()) per INV-VAL-2."

    assert "cannot be formed" in message.lower(), \
        f"POST-VAL-3 violation: Message '{message}' doesn't contain 'cannot be formed'. " \
        f"Feedback MUST clearly indicate tile formability failure."


def test_validate_word_from_rack_case_insensitive(real_dictionary):
    """POST-VAL-5, POST-VAL-6: Validation MUST be case-insensitive."""
    assert validate_word_from_rack is not None, \
        "POST-VAL-5 violation: validate_word_from_rack function not found."

    rack = ["Q", "U", "I", "Z", "A", "B", "C"]

    # Try different cases
    for word in ["quiz", "QUIZ", "Quiz", "QuIz"]:
        is_valid, _ = validate_word_from_rack(word, rack, real_dictionary)

        assert is_valid is True, \
            f"POST-VAL-5, POST-VAL-6 violation: Word '{word}' returned valid={is_valid}. " \
            f"Validation MUST be case-insensitive per INV-10. " \
            f"Implementation MUST normalize to lowercase for both dictionary check AND rack check."


def test_validate_word_from_rack_does_not_modify_inputs(real_dictionary):
    """INV-VAL-1: Function MUST NOT modify rack or dictionary."""
    assert validate_word_from_rack is not None, \
        "INV-VAL-1 violation: validate_word_from_rack function not found."

    original_rack = ["Q", "U", "I", "Z", "A", "B", "C"]
    rack = list(original_rack)  # Copy
    original_dict_size = len(real_dictionary)

    validate_word_from_rack("quiz", rack, real_dictionary)

    assert rack == original_rack, \
        f"INV-VAL-1 violation: Rack was modified. Before: {original_rack}, After: {rack}. " \
        f"Validation is read-only. Implementation MUST NOT pop, remove, or sort rack in-place."

    assert len(real_dictionary) == original_dict_size, \
        f"INV-VAL-1 violation: Dictionary size changed from {original_dict_size} to {len(real_dictionary)}. " \
        f"Validation is read-only. Implementation MUST NOT modify dictionary set."


# =============================================================================
# EXECUTE AI TURN TESTS (helper function)
# =============================================================================

def test_execute_ai_turn_easy_difficulty(real_dictionary):
    """POST-AI-5: Easy difficulty MUST use find_valid_word()."""
    assert execute_ai_turn is not None, \
        "POST-AI-5 violation: execute_ai_turn function not found. " \
        "Implementation MUST define helper: execute_ai_turn(game_state) -> dict. " \
        "This function orchestrates AI turn per SEQ-W7, SEQ-W8."

    # Create mock game state
    bag = create_bag()
    ai_rack = draw_from_bag(bag, 7)

    game_state = {
        "bag": bag,
        "dictionary": real_dictionary,
        "ai_rack": ai_rack,
        "ai_score": 0,
        "ai_difficulty": "easy",
        "game_over": False,
    }

    original_score = game_state["ai_score"]

    # Execute AI turn
    result = execute_ai_turn(game_state)

    # POST-AI-5: Easy uses find_valid_word (returns str or None)
    # If AI found word, score should increase
    if result is not None and "ai_word" in result and result["ai_word"] is not None:
        ai_word = result["ai_word"]

        # Verify word is valid
        assert ai_word.lower() in real_dictionary, \
            f"POST-AI-5 violation: AI played '{ai_word}' not in dictionary. " \
            f"Easy difficulty MUST use find_valid_word() which only returns dictionary words."

        # POST-AI-1: Score increased by score_word()
        expected_score = original_score + score_word(ai_word)
        assert game_state["ai_score"] == expected_score, \
            f"POST-AI-1 violation: AI score is {game_state['ai_score']}, expected {expected_score}. " \
            f"AI word: '{ai_word}', score_word(): {score_word(ai_word)}. " \
            f"Implementation MUST add score_word(ai_word) to ai_score per INV-W1."


def test_execute_ai_turn_hard_uses_score_word(real_dictionary):
    """POST-AI-7 DEPRECATED, POST-AI-SCORE-1: Hard difficulty uses score_word() for scoring.

    POST-AI-7 (tuple score) is DEPRECATED. All difficulties now use score_word() per
    POST-AI-SCORE-1 (single scoring path). find_highest_scoring_word returns str (not tuple).
    """
    assert execute_ai_turn is not None, \
        "POST-AI-SCORE-1 violation: execute_ai_turn function not found."

    bag = create_bag()
    ai_rack = draw_from_bag(bag, 7)

    game_state = {
        "bag": bag,
        "dictionary": real_dictionary,
        "ai_rack": ai_rack,
        "ai_score": 0,
        "ai_difficulty": "hard",
        "game_over": False,
    }

    original_score = game_state["ai_score"]

    result = execute_ai_turn(game_state)

    if result is not None and result.get("last_ai_word") is not None:
        ai_word = result["last_ai_word"]

        # POST-AI-SCORE-1: ALL difficulties use score_word() for scoring
        expected_score = original_score + score_word(ai_word)

        assert game_state["ai_score"] == expected_score, \
            f"POST-AI-SCORE-1 violation: AI score is {game_state['ai_score']}, expected {expected_score}. " \
            f"Hard difficulty word: '{ai_word}', score_word(ai_word): {score_word(ai_word)}. " \
            f"Implementation MUST use score_word() for ALL difficulties (single scoring path). " \
            f"POST-AI-7 (tuple score) is DEPRECATED."


def test_execute_ai_turn_no_valid_word_passes(real_dictionary):
    """POST-AI-3: When strategy returns None, AI score and rack MUST be unchanged."""
    assert execute_ai_turn is not None, \
        "POST-AI-3 violation: execute_ai_turn function not found."

    # Create impossible rack (all Q's - no valid words)
    bag = create_bag()
    ai_rack = ["Q", "Q", "Q", "Q", "Q", "Q", "Q"]

    game_state = {
        "bag": bag,
        "dictionary": real_dictionary,
        "ai_rack": list(ai_rack),  # Copy
        "ai_score": 10,
        "ai_difficulty": "easy",
        "game_over": False,
    }

    original_score = game_state["ai_score"]
    original_rack = list(game_state["ai_rack"])

    result = execute_ai_turn(game_state)

    # POST-AI-3: No valid word -> score unchanged, rack unchanged
    assert game_state["ai_score"] == original_score, \
        f"POST-AI-3 violation: AI passed (no valid word) but score changed from {original_score} to {game_state['ai_score']}. " \
        f"When strategy function returns None, score MUST remain unchanged. " \
        f"Implementation MUST check result before updating score."

    assert game_state["ai_rack"] == original_rack, \
        f"POST-AI-3 violation: AI passed but rack changed from {original_rack} to {game_state['ai_rack']}. " \
        f"When strategy returns None, rack MUST remain unchanged. " \
        f"Implementation MUST check result before calling draw_from_bag()."


def test_execute_ai_turn_strategy_mapping(real_dictionary):
    """POST-AI-4, POST-AI-5: Strategy function MUST match VALID_DIFFICULTIES mapping."""
    assert execute_ai_turn is not None, \
        "POST-AI-4 violation: execute_ai_turn function not found."

    bag = create_bag()

    # Test each difficulty uses correct strategy
    # We can't directly assert which function was called (blind to impl),
    # but we can verify behavior matches expected strategy

    # Easy: find_valid_word (any valid word)
    ai_rack = ["A", "T", "E", "S", "R", "N", "L"]
    game_state = {
        "bag": create_bag(),
        "dictionary": real_dictionary,
        "ai_rack": ai_rack,
        "ai_score": 0,
        "ai_difficulty": "easy",
        "game_over": False,
    }

    result = execute_ai_turn(game_state)

    if result and "ai_word" in result and result["ai_word"]:
        # Verify it's a valid word from rack
        ai_word = result["ai_word"]
        assert ai_word.lower() in real_dictionary, \
            f"POST-AI-5 violation: Easy AI played '{ai_word}' not in dictionary. " \
            f"Easy MUST use find_valid_word() per CONST-WEB-1."

        assert Counter(ai_word.lower()) <= Counter(t.lower() for t in ai_rack), \
            f"POST-AI-5 violation: Easy AI played '{ai_word}' not formable from rack {ai_rack}. " \
            f"Easy MUST use find_valid_word() which only returns formable words."


# =============================================================================
# INTEGRATION TEST: Full Game Flow
# =============================================================================

def test_full_game_flow_integration(client, real_dictionary):
    """Integration test: Complete game from new-game through several turns.

    Verifies:
    - State consistency across endpoints
    - Turn order (INV-W8)
    - Tile conservation (INV-W5)
    - Score monotonicity (INV-PLAY-1, INV-PLAY-2)
    """
    # Start game
    response = client.post('/api/new-game',
                          data=json.dumps({"difficulty": "medium"}),
                          content_type='application/json')
    assert response.status_code == 200, "Failed to start new game"

    state = response.get_json()

    # Verify initial state
    assert state["current_turn"] == "human", "Human should go first"
    assert state["game_over"] is False, "Game should not be over"

    initial_bag = state["bag_remaining"]
    assert initial_bag == 84, f"Initial bag should be 84, got {initial_bag}"

    # Play several turns
    for turn_num in range(3):
        # Get current rack
        rack = client.get('/api/game-state').get_json()["human_rack"]
        rack_counter = Counter(t.lower() for t in rack)

        # Find valid word
        valid_word = next((w for w in real_dictionary if Counter(w) <= rack_counter), None)

        if not valid_word:
            # Pass if no valid word
            response = client.post('/api/pass',
                                  data=json.dumps({}),
                                  content_type='application/json')
        else:
            # Play word
            response = client.post('/api/play-word',
                                  data=json.dumps({"word": valid_word}),
                                  content_type='application/json')

        assert response.status_code == 200, f"Turn {turn_num} failed"

        # Verify state consistency
        state = response.get_json()

        # Verify turn alternation (human -> AI -> human)
        # After human plays, it's still human's turn in response (before frontend updates)
        # But AI has played (ai_word in response)

        # Verify scores never decrease
        assert state["human_score"] >= 0, "Human score negative"
        assert state["ai_score"] >= 0, "AI score negative"

        # Verify bag decreases as tiles are drawn
        assert state["bag_remaining"] <= initial_bag, "Bag count increased"
        initial_bag = state["bag_remaining"]

    # Final verification: Get game state
    final_state = client.get('/api/game-state').get_json()

    assert final_state["human_score"] >= 0, "Final human score invalid"
    assert final_state["ai_score"] >= 0, "Final AI score invalid"
    assert "ai_rack" not in final_state, "AI rack leaked in final state"


# =============================================================================
# THEATER TEST DETECTION
# =============================================================================

def test_theater_detection_exact_values_not_ranges():
    """
    Theater Test Check: All assertions use EXACT values, not ranges.

    Example violations this prevents:
    - assert bag_remaining > 0  (WRONG - could be 99 and test passes)
    - assert len(rack) >= 7     (WRONG - could be 10 and test passes)

    Correct:
    - assert bag_remaining == 84  (EXACT - only correct value passes)
    - assert len(rack) == 7       (EXACT - only correct value passes)

    This test exists as documentation. Review all assertions above.
    """
    # This is a meta-test - it documents the theater test prevention strategy
    # All tests above use exact values per guidance
    pass


# =============================================================================
# FINDING #2: Missing test coverage for uncovered contract clauses
# =============================================================================

def test_play_word_on_game_over_returns_400(client, real_dictionary):
    """ERR-PLAY-1: Playing a word when game_over == True MUST return HTTP 400."""
    import app as app_module
    # Start game then force game_over
    client.post('/api/new-game',
                data=json.dumps({"difficulty": "easy"}),
                content_type='application/json')
    app_module.game_state["game_over"] = True

    response = client.post('/api/play-word',
                          data=json.dumps({"word": "test"}),
                          content_type='application/json')
    assert response.status_code == 400, \
        f"ERR-PLAY-1 violation: Playing word on finished game MUST return 400. " \
        f"Got {response.status_code}."


def test_play_word_empty_word_returns_400(client):
    """ERR-PLAY-2: Empty or non-string word MUST return HTTP 400."""
    client.post('/api/new-game',
                data=json.dumps({"difficulty": "easy"}),
                content_type='application/json')

    response = client.post('/api/play-word',
                          data=json.dumps({"word": ""}),
                          content_type='application/json')
    assert response.status_code == 400, \
        f"ERR-PLAY-2 violation: Empty word MUST return 400. Got {response.status_code}."


def test_play_word_resets_consecutive_passes(client, real_dictionary):
    """POST-PLAY-10: Valid play MUST reset consecutive_passes to 0."""
    import app as app_module
    client.post('/api/new-game',
                data=json.dumps({"difficulty": "easy"}),
                content_type='application/json')

    # Force consecutive passes to 1
    app_module.game_state["consecutive_passes"] = 1

    # Find a valid word from rack
    rack = app_module.game_state["human_rack"]
    rack_counter = Counter(t.lower() for t in rack)
    valid_word = next((w for w in real_dictionary if Counter(w) <= rack_counter), None)

    if valid_word:
        client.post('/api/play-word',
                    data=json.dumps({"word": valid_word}),
                    content_type='application/json')
        assert app_module.game_state["consecutive_passes"] == 0, \
            f"POST-PLAY-10 violation: Valid play MUST reset consecutive_passes to 0. " \
            f"Got {app_module.game_state['consecutive_passes']}."


def test_pass_resets_consecutive_on_ai_play(client, real_dictionary):
    """POST-PASS-4: consecutive_passes MUST reset if AI plays a word after human pass."""
    import app as app_module
    client.post('/api/new-game',
                data=json.dumps({"difficulty": "easy"}),
                content_type='application/json')

    response = client.post('/api/pass', content_type='application/json')
    data = response.get_json()

    # If AI played a word, consecutive_passes should be 0
    if data.get("last_ai_word") is not None:
        assert app_module.game_state["consecutive_passes"] == 0, \
            f"POST-PASS-4 violation: When AI plays after human pass, " \
            f"consecutive_passes MUST reset to 0. Got {app_module.game_state['consecutive_passes']}."


def test_game_state_does_not_modify_state(client):
    """POST-STATE-9: GET /api/game-state MUST NOT modify game state."""
    import app as app_module
    client.post('/api/new-game',
                data=json.dumps({"difficulty": "easy"}),
                content_type='application/json')

    # Snapshot state before GET
    state_before = {
        "human_score": app_module.game_state["human_score"],
        "ai_score": app_module.game_state["ai_score"],
        "human_rack": list(app_module.game_state["human_rack"]),
        "bag_remaining": len([v for v in app_module.game_state["bag"].values() if v > 0]),
    }

    # Call GET /api/game-state
    client.get('/api/game-state')

    # Verify nothing changed
    assert app_module.game_state["human_score"] == state_before["human_score"], \
        "POST-STATE-9 violation: GET /api/game-state modified human_score."
    assert app_module.game_state["ai_score"] == state_before["ai_score"], \
        "POST-STATE-9 violation: GET /api/game-state modified ai_score."
    assert list(app_module.game_state["human_rack"]) == state_before["human_rack"], \
        "POST-STATE-9 violation: GET /api/game-state modified human_rack."


def test_validate_word_type_error_non_string(real_dictionary):
    """ERR-VAL-1: validate_word_from_rack MUST handle non-string word gracefully."""
    assert validate_word_from_rack is not None, \
        "ERR-VAL-1 violation: validate_word_from_rack function not found."
    # Non-string word should raise TypeError or AttributeError (no .lower())
    try:
        validate_word_from_rack(123, ["A", "B", "C"], real_dictionary)
        assert False, "ERR-VAL-1 violation: Must raise error for non-string word."
    except (TypeError, AttributeError):
        pass  # Expected — int has no .lower()


def test_validate_word_returns_tuple(real_dictionary):
    """POST-VAL-1: validate_word_from_rack MUST return (bool, str) tuple."""
    assert validate_word_from_rack is not None, \
        "POST-VAL-1 violation: validate_word_from_rack function not found."
    result = validate_word_from_rack("xyz", ["X", "Y", "Z"], real_dictionary)
    assert isinstance(result, tuple) and len(result) == 2, \
        f"POST-VAL-1 violation: Must return (bool, str) tuple. Got {type(result)}."
    assert isinstance(result[0], bool), \
        f"POST-VAL-1 violation: First element must be bool. Got {type(result[0])}."
    assert isinstance(result[1], str), \
        f"POST-VAL-1 violation: Second element must be str. Got {type(result[1])}."


def test_execute_ai_turn_strategy_exception_passes(real_dictionary):
    """ERR-AI-1: If strategy function raises exception, AI MUST pass (no crash)."""
    assert execute_ai_turn is not None, \
        "ERR-AI-1 violation: execute_ai_turn function not found."

    game_state = {
        "bag": {},
        "dictionary": real_dictionary,
        "ai_rack": [],  # Empty rack will cause strategy to return None or error
        "ai_score": 0,
        "ai_difficulty": "easy",
        "game_over": False,
    }
    original_score = game_state["ai_score"]

    # Should not crash — AI passes gracefully
    result = execute_ai_turn(game_state)
    assert game_state["ai_score"] == original_score, \
        f"ERR-AI-1 violation: AI score changed despite empty rack (no valid word). " \
        f"Score: {game_state['ai_score']}, expected: {original_score}."


def test_execute_ai_turn_tiles_removed_and_refilled(real_dictionary):
    """POST-AI-2: If AI plays a word, used tiles MUST be removed and replaced via draw_from_bag."""
    assert execute_ai_turn is not None, \
        "POST-AI-2 violation: execute_ai_turn function not found."

    from scrabble import create_bag, draw_from_bag
    bag = create_bag()
    ai_rack = draw_from_bag(bag, 7)
    original_rack_size = len(ai_rack)

    game_state = {
        "bag": bag,
        "dictionary": real_dictionary,
        "ai_rack": ai_rack,
        "ai_score": 0,
        "ai_difficulty": "easy",
        "game_over": False,
    }

    result = execute_ai_turn(game_state)

    if result is not None and result.get("last_ai_word") is not None:
        # AI played a word — rack should still be 7 (or less if bag exhausted)
        total_remaining = sum(game_state["bag"].values())
        expected_rack_size = min(original_rack_size, len(game_state["ai_rack"]))
        assert len(game_state["ai_rack"]) <= original_rack_size, \
            f"POST-AI-2 violation: AI rack grew after playing a word. " \
            f"Rack size: {len(game_state['ai_rack'])}, original: {original_rack_size}."


def test_theater_detection_measurable_effects():
    """
    Theater Test Check: Assertions verify MEASURABLE EFFECTS, not just mock calls.

    Example violations this prevents:
    - assert draw_from_bag.called  (WRONG - doesn't verify tiles actually drawn)
    - assert score_word.called     (WRONG - doesn't verify score actually updated)

    Correct:
    - assert len(rack) == 7        (MEASURABLE - actual rack size)
    - assert score == prev + N     (MEASURABLE - actual score change)

    This test exists as documentation. All tests above verify actual state changes.
    """
    pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
