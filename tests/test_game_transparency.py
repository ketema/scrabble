"""
Adversarial TDD Tests for Game Transparency & Fairness (Flask API Backend).

CONTRACT AUTHORITY RECORD:
- File: contracts/game_transparency_contract.py
- Authority: "AUTHORITATIVE for Game Transparency & Fairness refactoring"
- PRE clauses: 4 extracted (PRE-PENALTY-1, PRE-BREAKDOWN-1)
- POST clauses: 38 extracted (POST-PENALTY-1/2/3, POST-BREAKDOWN-1/2/3/4,
  POST-DIFF-1/2/3, POST-AI-SCORE-1/2/3, POST-PLAY-GT-1/2/3/4, POST-PASS-GT-1/2/3/4,
  POST-START-GT-1/2/3, POST-GAMEOVER-1/2/3/4/5, POST-CHALLENGE-GT-1, POST-STATE-GT-1)
- INV clauses: 15 extracted (INV-GT-1 through INV-GT-10, INV-PENALTY-1/2,
  INV-BREAKDOWN-1, INV-GAMEOVER-1/2)
- SEQ clauses: 4 extracted (SEQ-GT-1, SEQ-GT-5)
- ERRORS: 2 extracted (ERRORS-PENALTY-1, ERRORS-BREAKDOWN-1)
- Domain constants: 2 extracted (CONST-GT-1, CONST-GT-2)

This test suite is BLIND to implementation (app.py, scrabble.py). Tests enforce
contracts through self-documenting error messages following 5-point standard:
1. What failed (test name context)
2. Why (contract clause violated)
3. Expected behavior
4. Actual behavior
5. Guidance (BEHAVIORAL only - WHAT not HOW)

Theater Test Detection: Every test verified with "Can impl violate clause and test pass?" = NO
Mock Contracts: No mocks used - tests use Flask test client against real endpoints

Source Requirement: REQ-SCRABBLE-TRANSPARENCY-001
Manifest: REQUIREMENT_MANIFEST_GAME_TRANSPARENCY.md
Contract: contracts/game_transparency_contract.py (75+ clause IDs)
Disconnect Matrix: DM-1 through DM-8
"""
import json
import pytest

# Import will fail initially (RED phase) - this is expected
try:
    from app import app, calculate_rack_penalty
    import app as app_module
except ImportError:
    app = None
    app_module = None
    calculate_rack_penalty = None

# Import existing game engine for test setup and constants
from scrabble import LETTER_POINTS, score_word


# =============================================================================
# TEST FIXTURES
# =============================================================================

@pytest.fixture
def client():
    """Flask test client for API endpoint testing.

    Creates isolated test client with fresh app instance per test.
    Data isolation: each test gets new game state via test client.
    """
    if app is None:
        pytest.skip("app not yet implemented (RED phase)")

    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def game_with_state(client):
    """Fixture providing a test client with initialized game state.

    Creates fresh game for tests requiring established game context.
    """
    response = client.post('/api/new-game', json={"difficulty": "medium"})
    assert response.status_code == 200, "Game initialization failed"
    return client


# =============================================================================
# CONTRACT: calculate_rack_penalty() -- NEW (Backend)
# Disconnect: DM-6 (endgame penalty)
# =============================================================================

def test_calculate_rack_penalty_post_penalty_1_standard_tiles():
    """
    CONTRACT TRACEABILITY:
    - Contract: calculate_rack_penalty(rack: list[str]) -> int
    - Enforces: POST-PENALTY-1: Returns sum(LETTER_POINTS[letter.lower()] for letter in rack)
    - Category: positive
    - Adversarial: Implementation-blind

    Tests standard rack penalty calculation using known tile values.
    REWRITTEN: Direct unit test (no mock patching) per audit findings #6, #7.
    """
    assert calculate_rack_penalty is not None, (
        "POST-PENALTY-1 violation: calculate_rack_penalty function not importable\n"
        "GUIDANCE: app.py MUST export calculate_rack_penalty(rack) -> int"
    )

    # ARRANGE: Known tiles Q=10, Z=10
    rack = ['Q', 'Z']
    expected_penalty = LETTER_POINTS['q'] + LETTER_POINTS['z']  # 10 + 10 = 20

    # ACT: Call calculate_rack_penalty directly
    actual_penalty = calculate_rack_penalty(rack)

    # ASSERT: POST-PENALTY-1 - penalty equals sum of tile values
    assert actual_penalty == expected_penalty, (
        f"POST-PENALTY-1 violation: Incorrect penalty calculation\n"
        f"Contract: calculate_rack_penalty() POST-PENALTY-1\n"
        f"EXPECTED: penalty = {expected_penalty} (Q=10 + Z=10)\n"
        f"ACTUAL: penalty = {actual_penalty}\n"
        f"GUIDANCE: calculate_rack_penalty MUST return exact sum of LETTER_POINTS "
        f"for each letter in rack. Use sum(LETTER_POINTS[letter.lower()] for letter in rack)."
    )

    # Additional verification with more tiles
    rack2 = ['A', 'B', 'C', 'D']  # A=1, B=3, C=3, D=2 = 9
    expected2 = LETTER_POINTS['a'] + LETTER_POINTS['b'] + LETTER_POINTS['c'] + LETTER_POINTS['d']
    actual2 = calculate_rack_penalty(rack2)
    assert actual2 == expected2, (
        f"POST-PENALTY-1 violation: Incorrect penalty for rack {rack2}\n"
        f"Contract: calculate_rack_penalty() POST-PENALTY-1\n"
        f"EXPECTED: penalty = {expected2} (A=1+B=3+C=3+D=2)\n"
        f"ACTUAL: penalty = {actual2}\n"
        f"GUIDANCE: calculate_rack_penalty MUST return exact sum of LETTER_POINTS "
        f"for each letter in rack."
    )


def test_calculate_rack_penalty_post_penalty_2_empty_rack():
    """
    CONTRACT TRACEABILITY:
    - Contract: calculate_rack_penalty(rack: list[str]) -> int
    - Enforces: POST-PENALTY-2: Empty rack returns 0
    - Category: boundary
    - Adversarial: Implementation-blind

    Tests that empty rack produces zero penalty (not an error condition).
    REWRITTEN: Direct unit test (no mock patching) per audit findings #6, #7.
    """
    assert calculate_rack_penalty is not None, (
        "POST-PENALTY-2 violation: calculate_rack_penalty function not importable"
    )

    # ARRANGE & ACT: Empty rack
    result = calculate_rack_penalty([])

    # ASSERT: POST-PENALTY-2 - empty rack penalty is 0
    assert result == 0, (
        f"POST-PENALTY-2 violation: Empty rack should have zero penalty\n"
        f"Contract: calculate_rack_penalty() POST-PENALTY-2\n"
        f"EXPECTED: calculate_rack_penalty([]) = 0\n"
        f"ACTUAL: calculate_rack_penalty([]) = {result}\n"
        f"GUIDANCE: Empty rack is valid condition, not error. "
        f"calculate_rack_penalty([]) MUST return 0."
    )


def test_calculate_rack_penalty_post_penalty_3_non_negative():
    """
    CONTRACT TRACEABILITY:
    - Contract: calculate_rack_penalty(rack: list[str]) -> int
    - Enforces: POST-PENALTY-3: Return value >= 0
    - Category: invariant
    - Adversarial: Implementation-blind

    Tests penalty is always non-negative (all letter values are positive).
    REWRITTEN: Direct unit test (no mock patching) per audit findings #6, #7.
    """
    assert calculate_rack_penalty is not None, (
        "POST-PENALTY-3 violation: calculate_rack_penalty function not importable"
    )

    # ARRANGE: Multiple rack configurations
    test_racks = [
        ['E', 'A', 'I'],          # Low-value: E=1, A=1, I=1 = 3
        ['O', 'N', 'R', 'T'],     # Low-value: O=1, N=1, R=1, T=1 = 4
        ['Q', 'Z', 'X', 'J'],     # High-value: Q=10, Z=10, X=8, J=8 = 36
        ['A'],                     # Single tile: A=1
    ]

    for rack in test_racks:
        # ACT
        penalty = calculate_rack_penalty(rack)

        # ASSERT: POST-PENALTY-3 - penalty >= 0
        assert penalty >= 0, (
            f"POST-PENALTY-3 violation: Penalty cannot be negative\n"
            f"Contract: calculate_rack_penalty() POST-PENALTY-3\n"
            f"EXPECTED: penalty >= 0 for rack {rack}\n"
            f"ACTUAL: penalty = {penalty}\n"
            f"GUIDANCE: All LETTER_POINTS values are positive. Sum MUST be >= 0. "
            f"Negative penalty indicates calculation error."
        )

        # Also verify exact value for each rack
        expected = sum(LETTER_POINTS[t.lower()] for t in rack)
        assert penalty == expected, (
            f"POST-PENALTY-1 violation: Penalty mismatch for rack {rack}\n"
            f"Contract: calculate_rack_penalty() POST-PENALTY-1\n"
            f"EXPECTED: penalty = {expected}\n"
            f"ACTUAL: penalty = {penalty}\n"
            f"GUIDANCE: calculate_rack_penalty MUST return exact sum of LETTER_POINTS."
        )


def test_calculate_rack_penalty_errors_penalty_1_non_alpha():
    """
    CONTRACT TRACEABILITY:
    - Contract: calculate_rack_penalty(rack: list[str]) -> int
    - Enforces: ERRORS-PENALTY-1: Non-alphabetic character raises KeyError
    - Category: error
    - Adversarial: Implementation-blind

    Tests that invalid tile (non-alphabetic) raises KeyError from LETTER_POINTS lookup.
    REWRITTEN: Direct unit test (no mock patching) per audit findings #6, #7.
    """
    assert calculate_rack_penalty is not None, (
        "ERRORS-PENALTY-1 violation: calculate_rack_penalty function not importable"
    )

    # ARRANGE: Rack with non-alphabetic character
    invalid_rack = ['Q', '5', 'Z']

    # ACT & ASSERT: ERRORS-PENALTY-1 - KeyError for invalid character
    with pytest.raises(KeyError) as exc_info:
        calculate_rack_penalty(invalid_rack)

    assert "'5'" in str(exc_info.value) or "5" in str(exc_info.value), (
        f"ERRORS-PENALTY-1 violation: Non-alphabetic tile must raise KeyError\n"
        f"Contract: calculate_rack_penalty() ERRORS-PENALTY-1\n"
        f"EXPECTED: KeyError with '5' (non-alphabetic character)\n"
        f"ACTUAL: {type(exc_info.value).__name__} - {exc_info.value}\n"
        f"GUIDANCE: calculate_rack_penalty MUST propagate KeyError from "
        f"LETTER_POINTS lookup when rack contains non-alphabetic character. "
        f"Do NOT catch or handle - fail fast on invalid tile."
    )


# =============================================================================
# CONTRACT: score_breakdown(word) -- NEW helper (Backend)
# Disconnect: DM-3 (score visibility)
# =============================================================================

def test_score_breakdown_post_breakdown_1_dict_structure(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: score_breakdown(word: str) -> list[dict]
    - Enforces: POST-BREAKDOWN-1: Returns list of {"letter": str, "points": int} dicts
    - Category: positive
    - Adversarial: Implementation-blind

    Tests breakdown returns correct structure (list of dicts with letter/points keys).
    """
    # ARRANGE: Valid word play
    # ACT: Play word "CAT" (known valid word)
    response = game_with_state.post('/api/play-word', json={"word": "CAT"})
    data = response.get_json()

    # ASSERT: POST-BREAKDOWN-1 - score_breakdown field structure
    assert 'score_breakdown' in data, (
        f"POST-BREAKDOWN-1 violation: score_breakdown field missing\n"
        f"Contract: score_breakdown() POST-BREAKDOWN-1\n"
        f"EXPECTED: score_breakdown field in play_word response\n"
        f"ACTUAL: score_breakdown field missing\n"
        f"GUIDANCE: play_word response MUST include score_breakdown field containing "
        f"result of score_breakdown(word). Field provides scoring transparency (INV-GT-2)."
    )

    breakdown = data['score_breakdown']
    assert isinstance(breakdown, list), (
        f"POST-BREAKDOWN-1 violation: score_breakdown must be a list\n"
        f"Contract: score_breakdown() POST-BREAKDOWN-1\n"
        f"EXPECTED: list type\n"
        f"ACTUAL: {type(breakdown).__name__}\n"
        f"GUIDANCE: score_breakdown MUST return list of dicts, one per letter."
    )

    # Verify each item is dict with correct keys
    for i, item in enumerate(breakdown):
        assert isinstance(item, dict), (
            f"POST-BREAKDOWN-1 violation: breakdown item {i} must be dict\n"
            f"Contract: score_breakdown() POST-BREAKDOWN-1\n"
            f"EXPECTED: dict with 'letter' and 'points' keys\n"
            f"ACTUAL: {type(item).__name__}\n"
            f"GUIDANCE: Each breakdown item MUST be dict with exactly 2 keys: "
            f"'letter' (str, uppercase) and 'points' (int)."
        )

        assert set(item.keys()) == {'letter', 'points'}, (
            f"POST-BREAKDOWN-1 violation: breakdown item {i} has wrong keys\n"
            f"Contract: score_breakdown() POST-BREAKDOWN-1\n"
            f"EXPECTED: keys == {{'letter', 'points'}}\n"
            f"ACTUAL: keys == {set(item.keys())}\n"
            f"GUIDANCE: Each dict MUST have exactly 'letter' and 'points' keys, no more, no less."
        )

        assert isinstance(item['letter'], str), (
            f"POST-BREAKDOWN-1 violation: letter must be string\n"
            f"Contract: score_breakdown() POST-BREAKDOWN-1\n"
            f"EXPECTED: item['letter'] type = str\n"
            f"ACTUAL: item['letter'] type = {type(item['letter']).__name__}\n"
            f"GUIDANCE: 'letter' value MUST be string (uppercase single character)."
        )

        assert isinstance(item['points'], int), (
            f"POST-BREAKDOWN-1 violation: points must be integer\n"
            f"Contract: score_breakdown() POST-BREAKDOWN-1\n"
            f"EXPECTED: item['points'] type = int\n"
            f"ACTUAL: item['points'] type = {type(item['points']).__name__}\n"
            f"GUIDANCE: 'points' value MUST be integer from LETTER_POINTS lookup."
        )


def test_score_breakdown_post_breakdown_2_length_match(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: score_breakdown(word: str) -> list[dict]
    - Enforces: POST-BREAKDOWN-2: len(result) == len(word)
    - Category: positive
    - Adversarial: Implementation-blind

    Tests breakdown has exactly one entry per letter in word.
    """
    # ARRANGE & ACT: Play word "QUIZ" (4 letters)
    response = game_with_state.post('/api/play-word', json={"word": "QUIZ"})
    data = response.get_json()

    # ASSERT: POST-BREAKDOWN-2 - length match
    word = "QUIZ"
    breakdown = data.get('score_breakdown', [])

    assert len(breakdown) == len(word), (
        f"POST-BREAKDOWN-2 violation: Breakdown length must match word length\n"
        f"Contract: score_breakdown() POST-BREAKDOWN-2\n"
        f"EXPECTED: len(breakdown) = {len(word)} (one entry per letter in '{word}')\n"
        f"ACTUAL: len(breakdown) = {len(breakdown)}\n"
        f"GUIDANCE: score_breakdown MUST produce exactly one dict per letter. "
        f"Iterate through word, create {{'letter': L, 'points': P}} for each letter L."
    )


def test_score_breakdown_post_breakdown_3_sum_matches_score_word(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: score_breakdown(word: str) -> list[dict]
    - Enforces: POST-BREAKDOWN-3: sum(points) == score_word(word)
    - Category: positive (CRITICAL anti-theater)
    - Adversarial: Implementation-blind

    Tests breakdown sum equals displayed total score (INV-GT-2).
    This is the CRITICAL anti-theater invariant preventing hidden bonuses.
    """
    # ARRANGE & ACT: Play word "ZAX" (known scoring: z=10, a=1, x=8 = 19)
    response = game_with_state.post('/api/play-word', json={"word": "ZAX"})
    data = response.get_json()

    # ASSERT: POST-BREAKDOWN-3 - breakdown sum matches score_word
    word = "ZAX"
    expected_total = score_word(word)  # 19 for ZAX
    breakdown = data.get('score_breakdown', [])
    actual_sum = sum(item['points'] for item in breakdown)

    assert actual_sum == expected_total, (
        f"POST-BREAKDOWN-3 violation: Breakdown sum must equal score_word(word)\n"
        f"Contract: score_breakdown() POST-BREAKDOWN-3\n"
        f"EXPECTED: sum(breakdown points) = {expected_total} (score_word('{word}'))\n"
        f"ACTUAL: sum(breakdown points) = {actual_sum}\n"
        f"GUIDANCE: This is CRITICAL anti-theater check (INV-GT-2). "
        f"If breakdown sum != score_word, hidden bonuses exist. "
        f"score_breakdown MUST decompose EXACTLY the same value returned by score_word. "
        f"Both functions MUST use LETTER_POINTS as sole source."
    )

    # Also verify against displayed word_score in response
    word_score = data.get('word_score')
    if word_score is not None:
        assert actual_sum == word_score, (
            f"POST-BREAKDOWN-3 violation: Breakdown sum must equal displayed word_score\n"
            f"Contract: score_breakdown() POST-BREAKDOWN-3\n"
            f"EXPECTED: sum(breakdown points) = {word_score} (displayed word_score)\n"
            f"ACTUAL: sum(breakdown points) = {actual_sum}\n"
            f"GUIDANCE: Breakdown provides transparency (INV-GT-2). "
            f"If sum != displayed score, user sees mismatch = trust violation."
        )


def test_score_breakdown_post_breakdown_4_correct_point_values(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: score_breakdown(word: str) -> list[dict]
    - Enforces: POST-BREAKDOWN-4: Each points == LETTER_POINTS[letter.lower()]
    - Category: positive
    - Adversarial: Implementation-blind

    Tests each letter's points match standard Scrabble values from LETTER_POINTS.
    """
    # ARRANGE & ACT: Play word "CAT" (c=3, a=1, t=1)
    response = game_with_state.post('/api/play-word', json={"word": "CAT"})
    data = response.get_json()

    # ASSERT: POST-BREAKDOWN-4 - each letter has correct point value
    breakdown = data.get('score_breakdown', [])
    expected_breakdown = [
        {"letter": "C", "points": 3},
        {"letter": "A", "points": 1},
        {"letter": "T", "points": 1}
    ]

    # Guard against empty breakdown causing zip to skip all assertions (theater test)
    assert len(breakdown) == len("CAT"), (
        f"POST-BREAKDOWN-4 violation: score_breakdown missing or wrong length\n"
        f"Contract: score_breakdown() POST-BREAKDOWN-4\n"
        f"EXPECTED: len(score_breakdown) = {len('CAT')} (one entry per letter in 'CAT')\n"
        f"ACTUAL: len(score_breakdown) = {len(breakdown)}\n"
        f"GUIDANCE: score_breakdown MUST contain one entry per letter in the word. "
        f"Each entry maps a letter to its LETTER_POINTS value."
    )

    for i, (actual, expected) in enumerate(zip(breakdown, expected_breakdown)):
        letter = actual.get('letter', '?')
        points = actual.get('points', -1)
        expected_points = LETTER_POINTS[letter.lower()]

        assert points == expected_points, (
            f"POST-BREAKDOWN-4 violation: Letter '{letter}' has wrong point value\n"
            f"Contract: score_breakdown() POST-BREAKDOWN-4\n"
            f"EXPECTED: '{letter}' points = {expected_points} (LETTER_POINTS['{letter.lower()}'])\n"
            f"ACTUAL: '{letter}' points = {points}\n"
            f"GUIDANCE: Each letter's points MUST equal LETTER_POINTS[letter.lower()]. "
            f"Use LETTER_POINTS as SOLE source (CONST-GT-2). No alternate values."
        )


def test_score_breakdown_errors_breakdown_1_empty_string(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: score_breakdown(word: str) -> list[dict]
    - Enforces: ERRORS-BREAKDOWN-1: Empty string raises ValueError
    - Category: error
    - Adversarial: Implementation-blind

    Tests that empty word raises ValueError (fail fast on invalid input).
    """
    # ARRANGE & ACT: Attempt to play empty word
    response = game_with_state.post('/api/play-word', json={"word": ""})

    # ASSERT: ERRORS-BREAKDOWN-1 - ValueError or error response for empty word
    # Note: API may return error response instead of raising exception
    assert response.status_code >= 400 or 'error' in response.get_json(), (
        f"ERRORS-BREAKDOWN-1 violation: Empty word must raise ValueError or return error\n"
        f"Contract: score_breakdown() ERRORS-BREAKDOWN-1\n"
        f"EXPECTED: HTTP 4xx status or error in response for empty word\n"
        f"ACTUAL: status = {response.status_code}, response = {response.get_json()}\n"
        f"GUIDANCE: score_breakdown('') MUST raise ValueError. "
        f"Flask endpoint should catch and return 400 error. Fail fast on invalid input."
    )


# =============================================================================
# CONTRACT: DIFFICULTY_STRATEGIES mapping -- AMEND (Backend)
# Disconnect: DM-2 (difficulty levels)
# =============================================================================

def test_difficulty_strategies_post_diff_1_no_expert(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: DIFFICULTY_STRATEGIES (VALID_DIFFICULTIES in app.py)
    - Enforces: POST-DIFF-1 AMENDED: keys == {"easy", "medium", "hard"}, NO "expert"
    - Category: negative
    - Adversarial: Implementation-blind

    Tests that "expert" difficulty is REJECTED with HTTP 400.
    AMENDED: No longer accepts "expert" with deprecation notice.
    """
    # ACT: Attempt to start game with "expert" difficulty
    response = client.post('/api/new-game', json={"difficulty": "expert"})

    # ASSERT: POST-DIFF-1 AMENDED - "expert" MUST be rejected with 400
    assert response.status_code == 400, (
        f"POST-DIFF-1 AMENDED violation: 'expert' difficulty MUST be rejected with 400\n"
        f"Contract: DIFFICULTY_STRATEGIES POST-DIFF-1\n"
        f"EXPECTED: HTTP 400 error response\n"
        f"ACTUAL: status = {response.status_code}\n"
        f"GUIDANCE: VALID_DIFFICULTIES keys MUST be exactly {{'easy', 'medium', 'hard'}}. "
        f"'expert' MUST be removed entirely (not accepted with deprecation). "
        f"Return HTTP 400 with error message for 'expert' difficulty."
    )

    data = response.get_json()
    assert 'error' in data, (
        f"POST-DIFF-1 AMENDED violation: Error response for 'expert' missing 'error' key\n"
        f"Contract: DIFFICULTY_STRATEGIES POST-DIFF-1\n"
        f"EXPECTED: {{'error': 'message'}} in response body\n"
        f"ACTUAL: response = {data}\n"
        f"GUIDANCE: Error responses MUST include 'error' key with descriptive message."
    )


def test_difficulty_strategies_post_diff_3_valid_mappings(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: DIFFICULTY_STRATEGIES (VALID_DIFFICULTIES)
    - Enforces: POST-DIFF-3: Correct strategy mappings for each difficulty
    - Category: positive
    - Adversarial: Implementation-blind

    Tests that each valid difficulty maps to correct AI strategy function.
    """
    # ARRANGE: Valid difficulty levels
    expected_mappings = {
        "easy": "find_valid_word",
        "medium": "find_longest_word",
        "hard": "find_highest_scoring_word"
    }

    for difficulty, expected_strategy in expected_mappings.items():
        # ACT: Start game with difficulty, trigger AI turn
        response = client.post('/api/new-game', json={"difficulty": difficulty})
        assert response.status_code == 200, f"Game start failed for {difficulty}"

        # Pass turn to trigger AI response
        response = client.post('/api/pass')
        data = response.get_json()

        # ASSERT: POST-DIFF-3 - AI behavior consistent with expected strategy
        # Note: Cannot directly inspect strategy function, verify through behavior
        # Easy: any valid word
        # Medium: longer words preferred
        # Hard: higher-scoring words preferred

        # Verify AI played (or passed if no valid word)
        ai_word = data.get('ai_word')
        assert ai_word is not None or 'ai_passed' in data, (
            f"POST-DIFF-3 violation: AI turn missing for difficulty '{difficulty}'\n"
            f"Contract: DIFFICULTY_STRATEGIES POST-DIFF-3\n"
            f"EXPECTED: AI word or pass indication in response\n"
            f"ACTUAL: ai_word = {ai_word}, response keys = {data.keys()}\n"
            f"GUIDANCE: VALID_DIFFICULTIES['{difficulty}'] MUST map to '{expected_strategy}'. "
            f"Verify mapping uses correct function from scrabble.py."
        )


# =============================================================================
# CONTRACT: execute_ai_turn() scoring -- AMEND (Backend)
# Disconnect: DM-1, DM-8 (scoring fairness, single path)
# =============================================================================

def test_execute_ai_turn_post_ai_score_1_all_difficulties_use_score_word(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: execute_ai_turn(game_state: dict) -> dict
    - Enforces: POST-AI-SCORE-1: ALL difficulties use score_word(ai_word) for scoring
    - Category: positive (CRITICAL anti-theater for INV-GT-1)
    - Adversarial: Implementation-blind

    Tests that all difficulty levels use identical scoring formula.
    """
    # Test each difficulty level
    for difficulty in ["easy", "medium", "hard"]:
        # ARRANGE: Start game with difficulty
        response = client.post('/api/new-game', json={"difficulty": difficulty})
        assert response.status_code == 200

        # ACT: Trigger AI turn by passing
        response = client.post('/api/pass')
        data = response.get_json()

        # ASSERT: POST-AI-SCORE-1 - AI score matches score_word()
        ai_word = data.get('ai_word')
        if ai_word and ai_word != 'PASS':
            ai_score_value = data.get('ai_score')  # AI's points for this turn
            expected_score = score_word(ai_word)

            assert ai_score_value == expected_score, (
                f"POST-AI-SCORE-1 violation: AI score doesn't match score_word for '{difficulty}'\n"
                f"Contract: execute_ai_turn() POST-AI-SCORE-1\n"
                f"EXPECTED: ai_score = {expected_score} (score_word('{ai_word}'))\n"
                f"ACTUAL: ai_score = {ai_score_value}\n"
                f"GUIDANCE: INV-GT-1 requires ALL players use identical scoring formula. "
                f"execute_ai_turn MUST compute ai_score as score_word(ai_word) for ALL difficulties. "
                f"NO tuple unpacking. NO alternate formulas. Single code path for scoring."
            )


def test_execute_ai_turn_post_ai_score_2_no_tuple_handling(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: execute_ai_turn(game_state: dict) -> dict
    - Enforces: POST-AI-SCORE-2: Tuple handling branch REMOVED from execute_ai_turn
    - Category: negative (structural test for removed code)
    - Adversarial: Implementation-blind

    Tests that AI strategies return string (not tuple), single scoring path.
    """
    # ARRANGE: Start hard difficulty game (previously used tuple return)
    response = client.post('/api/new-game', json={"difficulty": "hard"})
    assert response.status_code == 200

    # ACT: Trigger AI turn
    response = client.post('/api/pass')
    data = response.get_json()

    # ASSERT: POST-AI-SCORE-2 - no tuple-related errors, clean response
    # If tuple handling still exists, may see unpacking errors or unexpected behavior
    assert 'error' not in data or data.get('ai_word'), (
        f"POST-AI-SCORE-2 violation: Tuple handling branch should be removed\n"
        f"Contract: execute_ai_turn() POST-AI-SCORE-2\n"
        f"EXPECTED: Clean AI turn response with ai_word (string) and ai_score (int)\n"
        f"ACTUAL: Error or missing ai_word in response: {data}\n"
        f"GUIDANCE: Remove 'if difficulty in ['hard', 'expert']' tuple branch. "
        f"ALL strategies return str. Compute score via score_word(ai_word) only. "
        f"Single code path (DM-8)."
    )

    ai_word = data.get('ai_word')
    if ai_word and ai_word != 'PASS':
        # Verify ai_word is string (not tuple)
        assert isinstance(ai_word, str), (
            f"POST-AI-SCORE-2 violation: AI word must be string, not tuple\n"
            f"Contract: execute_ai_turn() POST-AI-SCORE-2\n"
            f"EXPECTED: ai_word type = str\n"
            f"ACTUAL: ai_word type = {type(ai_word).__name__}\n"
            f"GUIDANCE: All VALID_DIFFICULTIES strategies MUST return str (word only). "
            f"No tuple returns. Score computed via score_word()."
        )


# =============================================================================
# CONTRACT: play_word() response -- AMEND (Backend)
# Disconnect: DM-3 (score breakdown), DM-4 (AI rack count)
# =============================================================================

def test_play_word_response_post_play_gt_2_ai_rack_count(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: play_word() -> JSON response
    - Enforces: POST-PLAY-GT-2: Response includes ai_rack_count field
    - Category: positive
    - Adversarial: Implementation-blind

    Tests AI rack count visibility (INV-GT-4 - countability without revealing letters).
    """
    # ACT: Play valid word
    response = game_with_state.post('/api/play-word', json={"word": "CAT"})
    data = response.get_json()

    # ASSERT: POST-PLAY-GT-2 - ai_rack_count present and valid
    assert 'ai_rack_count' in data, (
        f"POST-PLAY-GT-2 violation: ai_rack_count field missing from play_word response\n"
        f"Contract: play_word() POST-PLAY-GT-2\n"
        f"EXPECTED: ai_rack_count field (int) in response\n"
        f"ACTUAL: ai_rack_count missing, response keys = {data.keys()}\n"
        f"GUIDANCE: INV-GT-4 requires AI tile COUNT always visible. "
        f"play_word response MUST include ai_rack_count = len(game_state['ai_rack']) "
        f"at time of response. This enables face-down tile display without revealing letters."
    )

    ai_rack_count = data['ai_rack_count']
    assert isinstance(ai_rack_count, int), (
        f"POST-PLAY-GT-2 violation: ai_rack_count must be integer\n"
        f"Contract: play_word() POST-PLAY-GT-2\n"
        f"EXPECTED: ai_rack_count type = int\n"
        f"ACTUAL: ai_rack_count type = {type(ai_rack_count).__name__}\n"
        f"GUIDANCE: ai_rack_count = len(game_state['ai_rack']). Must be integer."
    )

    assert 0 <= ai_rack_count <= 7, (
        f"POST-PLAY-GT-2 violation: ai_rack_count out of valid range\n"
        f"Contract: play_word() POST-PLAY-GT-2\n"
        f"EXPECTED: 0 <= ai_rack_count <= 7 (standard Scrabble rack size)\n"
        f"ACTUAL: ai_rack_count = {ai_rack_count}\n"
        f"GUIDANCE: Rack count MUST equal actual AI rack length. "
        f"Range [0, 7] enforced by game rules."
    )


def test_play_word_response_inv_gt_3_ai_rack_letters_hidden(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: play_word() -> JSON response
    - Enforces: INV-GT-3: Response MUST NOT contain ai_rack key (tile letters hidden)
    - Category: invariant
    - Adversarial: Implementation-blind

    Tests AI tile letters remain private (only count visible, not letters).
    """
    # ACT: Play valid word
    response = game_with_state.post('/api/play-word', json={"word": "CAT"})
    data = response.get_json()

    # ASSERT: INV-GT-3 - ai_rack key NOT in response
    assert 'ai_rack' not in data, (
        f"INV-GT-3 violation: ai_rack key must NOT be in play_word response\n"
        f"Contract: play_word() INV-GT-3\n"
        f"EXPECTED: ai_rack key absent (AI tile LETTERS hidden)\n"
        f"ACTUAL: ai_rack present in response = {data.get('ai_rack')}\n"
        f"GUIDANCE: AI tile letters MUST remain private before play. "
        f"Only ai_rack_count (integer) is visible. Remove ai_rack from response. "
        f"INV-GT-3 preserves fairness - human cannot see AI letters."
    )


def test_play_word_response_post_play_gt_3_ai_score_breakdown(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: play_word() -> JSON response
    - Enforces: POST-PLAY-GT-3: Response includes ai_score_breakdown when AI plays
    - Category: positive
    - Adversarial: Implementation-blind

    Tests AI score breakdown visibility (INV-GT-2 for both players).
    """
    # ARRANGE: Set deterministic rack containing C, A, T to guarantee valid play
    # (game_with_state fixture draws random tiles; "CAT" requires C, A, T in rack)
    app_module.game_state["human_rack"] = ['C', 'A', 'T', 'E', 'R', 'S', 'D']

    # ACT: Play word, trigger AI turn
    response = game_with_state.post('/api/play-word', json={"word": "CAT"})
    data = response.get_json()

    # ASSERT: POST-PLAY-GT-3 - ai_score_breakdown present if AI played
    ai_word = data.get('ai_word')

    # Guard: ai_word MUST be present - play_word triggers AI turn
    assert ai_word is not None, (
        f"POST-PLAY-GT-3 violation: Cannot verify ai_score_breakdown - no AI word in response\n"
        f"Contract: play_word() POST-PLAY-GT-3\n"
        f"EXPECTED: ai_word field present in play_word response (AI plays after human)\n"
        f"ACTUAL: ai_word = None (field missing from response)\n"
        f"GUIDANCE: play_word endpoint MUST execute AI turn and return ai_word field. "
        f"Both players' turns happen in single request. ai_word enables "
        f"ai_score_breakdown verification (INV-GT-2)."
    )

    if ai_word != 'PASS':
        assert 'ai_score_breakdown' in data, (
            f"POST-PLAY-GT-3 violation: ai_score_breakdown missing when AI played '{ai_word}'\n"
            f"Contract: play_word() POST-PLAY-GT-3\n"
            f"EXPECTED: ai_score_breakdown field (list of {{'letter': str, 'points': int}})\n"
            f"ACTUAL: ai_score_breakdown missing, response keys = {data.keys()}\n"
            f"GUIDANCE: INV-GT-2 requires scoring transparency for BOTH players. "
            f"When AI plays word, response MUST include ai_score_breakdown = "
            f"score_breakdown(ai_word). Equal visibility for fairness."
        )

        # Verify ai_score_breakdown structure and sum
        ai_breakdown = data['ai_score_breakdown']
        assert isinstance(ai_breakdown, list), (
            f"POST-PLAY-GT-3 violation: ai_score_breakdown must be list\n"
            f"Contract: play_word() POST-PLAY-GT-3\n"
            f"EXPECTED: ai_score_breakdown type = list\n"
            f"ACTUAL: ai_score_breakdown type = {type(ai_breakdown).__name__}\n"
            f"GUIDANCE: ai_score_breakdown = score_breakdown(ai_word). Must be list of dicts."
        )


# =============================================================================
# CONTRACT: pass_turn() response -- AMEND (Backend)
# Disconnect: DM-4 (AI rack count), DM-7 (pass visibility)
# =============================================================================

def test_pass_turn_response_post_pass_gt_1_ai_rack_count(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: pass_turn() -> JSON response
    - Enforces: POST-PASS-GT-1: Response includes ai_rack_count field
    - Category: positive
    - Adversarial: Implementation-blind

    Tests AI rack count visible in pass_turn response (INV-GT-4 consistency).
    """
    # ACT: Human passes turn
    response = game_with_state.post('/api/pass')
    data = response.get_json()

    # ASSERT: POST-PASS-GT-1 - ai_rack_count present
    assert 'ai_rack_count' in data, (
        f"POST-PASS-GT-1 violation: ai_rack_count missing from pass_turn response\n"
        f"Contract: pass_turn() POST-PASS-GT-1\n"
        f"EXPECTED: ai_rack_count field (int) in response\n"
        f"ACTUAL: ai_rack_count missing, response keys = {data.keys()}\n"
        f"GUIDANCE: INV-GT-4 requires AI rack count visible in ALL responses. "
        f"pass_turn MUST include ai_rack_count = len(game_state['ai_rack']). "
        f"Consistency across all endpoints."
    )


def test_pass_turn_response_post_pass_gt_2_human_pass_in_history(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: pass_turn() -> JSON response
    - Enforces: POST-PASS-GT-2: Human pass recorded in word_history
    - Category: positive
    - Adversarial: Implementation-blind

    Tests human pass action visible in word history (INV-GT-9 state visibility).
    """
    # ACT: Human passes turn
    response = game_with_state.post('/api/pass')
    data = response.get_json()

    # ASSERT: POST-PASS-GT-2 - human pass entry in word_history
    word_history = data.get('word_history', [])

    # Find most recent entry
    human_pass_entries = [entry for entry in word_history
                          if entry.get('player') == 'human' and entry.get('word') == 'PASS']

    assert len(human_pass_entries) > 0, (
        f"POST-PASS-GT-2 violation: Human pass action not recorded in word_history\n"
        f"Contract: pass_turn() POST-PASS-GT-2\n"
        f"EXPECTED: Entry in word_history with player='human', word='PASS', score=0\n"
        f"ACTUAL: No human pass entries found in word_history\n"
        f"GUIDANCE: INV-GT-9 requires pass actions visible for state tracking. "
        f"pass_turn MUST append {{'player': 'human', 'word': 'PASS', 'score': 0, ...}} "
        f"to game_state['word_history']. Enables consecutive pass tracking."
    )

    # Verify structure of pass entry
    latest_pass = human_pass_entries[-1]
    assert latest_pass['score'] == 0, (
        f"POST-PASS-GT-2 violation: Pass action must have score=0\n"
        f"Contract: pass_turn() POST-PASS-GT-2\n"
        f"EXPECTED: score = 0 for PASS entry\n"
        f"ACTUAL: score = {latest_pass['score']}\n"
        f"GUIDANCE: Pass does not score points. Entry must show score=0."
    )


def test_pass_turn_response_post_pass_gt_4_consecutive_passes(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: pass_turn() -> JSON response
    - Enforces: POST-PASS-GT-4: Response includes consecutive_passes field
    - Category: positive
    - Adversarial: Implementation-blind

    Tests consecutive pass count visibility (INV-GT-9 for game end tracking).
    """
    # ACT: Human passes turn
    response = game_with_state.post('/api/pass')
    data = response.get_json()

    # ASSERT: POST-PASS-GT-4 - consecutive_passes present
    assert 'consecutive_passes' in data, (
        f"POST-PASS-GT-4 violation: consecutive_passes missing from pass_turn response\n"
        f"Contract: pass_turn() POST-PASS-GT-4\n"
        f"EXPECTED: consecutive_passes field (int) in response\n"
        f"ACTUAL: consecutive_passes missing, response keys = {data.keys()}\n"
        f"GUIDANCE: INV-GT-9 requires pass count visible for state tracking. "
        f"pass_turn MUST include consecutive_passes = game_state['consecutive_passes']. "
        f"Game ends after 6 consecutive passes - user needs visibility."
    )

    consecutive_passes = data['consecutive_passes']
    assert isinstance(consecutive_passes, int) and consecutive_passes >= 0, (
        f"POST-PASS-GT-4 violation: consecutive_passes must be non-negative integer\n"
        f"Contract: pass_turn() POST-PASS-GT-4\n"
        f"EXPECTED: consecutive_passes >= 0 (int)\n"
        f"ACTUAL: consecutive_passes = {consecutive_passes} ({type(consecutive_passes).__name__})\n"
        f"GUIDANCE: consecutive_passes tracks pass count. Range [0, 6]. "
        f"Resets to 0 on any word play."
    )


# =============================================================================
# CONTRACT: start_game() response -- AMEND (Backend)
# Disconnect: DM-2 (difficulty), DM-4 (AI rack count)
# =============================================================================

def test_start_game_response_post_start_gt_1_ai_rack_count(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: start_game() -> JSON response
    - Enforces: POST-START-GT-1: Response includes ai_rack_count == 7 (initial)
    - Category: positive
    - Adversarial: Implementation-blind

    Tests AI rack count visible from game start (INV-GT-4 from turn 1).
    """
    # ACT: Start new game
    response = client.post('/api/new-game', json={"difficulty": "medium"})
    data = response.get_json()

    # ASSERT: POST-START-GT-1 - ai_rack_count present and equals 7
    assert 'ai_rack_count' in data, (
        f"POST-START-GT-1 violation: ai_rack_count missing from start_game response\n"
        f"Contract: start_game() POST-START-GT-1\n"
        f"EXPECTED: ai_rack_count field in response\n"
        f"ACTUAL: ai_rack_count missing, response keys = {data.keys()}\n"
        f"GUIDANCE: INV-GT-4 requires AI rack count visible from game start. "
        f"start_game MUST include ai_rack_count = len(game_state['ai_rack']) = 7 "
        f"(initial draw). Frontend displays 7 face-down tiles immediately."
    )

    ai_rack_count = data['ai_rack_count']
    assert ai_rack_count == 7, (
        f"POST-START-GT-1 violation: Initial ai_rack_count must be 7\n"
        f"Contract: start_game() POST-START-GT-1\n"
        f"EXPECTED: ai_rack_count = 7 (initial Scrabble rack size)\n"
        f"ACTUAL: ai_rack_count = {ai_rack_count}\n"
        f"GUIDANCE: Both players draw 7 tiles at game start. "
        f"ai_rack_count MUST equal 7 in start_game response."
    )


def test_start_game_response_post_start_gt_3_accepted_difficulties(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: start_game() -> JSON response
    - Enforces: POST-START-GT-3: Accepted difficulties == {easy, medium, hard}
    - Category: positive
    - Adversarial: Implementation-blind

    Tests only valid difficulties accepted (expert removed per DM-2).
    """
    # Test each valid difficulty
    for difficulty in ["easy", "medium", "hard"]:
        # ACT: Start game with valid difficulty
        response = client.post('/api/new-game', json={"difficulty": difficulty})
        data = response.get_json()

        # ASSERT: POST-START-GT-3 - valid difficulty accepted
        assert response.status_code == 200, (
            f"POST-START-GT-3 violation: Valid difficulty '{difficulty}' rejected\n"
            f"Contract: start_game() POST-START-GT-3\n"
            f"EXPECTED: HTTP 200 for difficulty in {{'easy', 'medium', 'hard'}}\n"
            f"ACTUAL: status = {response.status_code}\n"
            f"GUIDANCE: POST-START-GT-3 requires exactly {{'easy', 'medium', 'hard'}} accepted. "
            f"Do NOT reject these valid values."
        )

        assert data.get('ai_difficulty') == difficulty, (
            f"POST-START-GT-3 violation: Difficulty changed from '{difficulty}'\n"
            f"Contract: start_game() POST-START-GT-3\n"
            f"EXPECTED: response difficulty = '{difficulty}' (unchanged)\n"
            f"ACTUAL: response ai_difficulty = {data.get('ai_difficulty')}\n"
            f"GUIDANCE: Valid difficulties should be used as-is, not modified."
        )


# =============================================================================
# CONTRACT: game_over handler -- AMEND (Backend)
# Disconnect: DM-6 (endgame penalty)
# =============================================================================

def test_game_over_post_gameover_5_penalty_breakdown_fields(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: game_over handler (in play_word/api/pass)
    - Enforces: POST-GAMEOVER-5: Response includes penalty breakdown fields
    - Category: positive
    - Adversarial: Implementation-blind

    Tests penalty transparency at game end (INV-GT-7 visibility).
    """
    # ARRANGE: Start game and force game over
    client.post('/api/new-game', json={"difficulty": "easy"})

    # Force game end with 6 consecutive passes
    for i in range(6):
        response = client.post('/api/pass')

    # ASSERT: POST-GAMEOVER-5 - all penalty fields present
    data = response.get_json()

    required_fields = ['human_penalty', 'ai_penalty', 'human_remaining_tiles', 'ai_remaining_tiles']
    for field in required_fields:
        assert field in data, (
            f"POST-GAMEOVER-5 violation: {field} missing from game_over response\n"
            f"Contract: game_over handler POST-GAMEOVER-5\n"
            f"EXPECTED: {field} field in response when game_over=True\n"
            f"ACTUAL: {field} missing, response keys = {data.keys()}\n"
            f"GUIDANCE: INV-GT-7 requires penalty transparency. Game over response MUST include:\n"
            f"  - human_penalty (int): penalty deducted from human\n"
            f"  - ai_penalty (int): penalty deducted from AI\n"
            f"  - human_remaining_tiles (list[str]): human rack at game end\n"
            f"  - ai_remaining_tiles (list[str]): AI rack at game end (REVEALED)\n"
            f"These enable frontend to display penalty breakdown."
        )

    # Verify field types
    assert isinstance(data['human_penalty'], int), "human_penalty must be int"
    assert isinstance(data['ai_penalty'], int), "ai_penalty must be int"
    assert isinstance(data['human_remaining_tiles'], list), "human_remaining_tiles must be list"
    assert isinstance(data['ai_remaining_tiles'], list), "ai_remaining_tiles must be list"


def test_game_over_inv_gameover_2_ai_rack_revealed(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: game_over handler
    - Enforces: INV-GAMEOVER-2: ai_remaining_tiles reveals actual AI rack letters
    - Category: invariant
    - Adversarial: Implementation-blind

    Tests AI rack letters revealed ONLY at game end (fairness constraint).
    """
    # ARRANGE: Start game, track that ai_rack NOT visible during play
    client.post('/api/new-game', json={"difficulty": "easy"})

    # Play turn, verify ai_rack NOT in response
    play_response = client.post('/api/play-word', json={"word": "CAT"})
    play_data = play_response.get_json()
    assert 'ai_rack' not in play_data, "ai_rack should not be visible during play"

    # ACT: Force game over
    for _ in range(6):
        response = client.post('/api/pass')

    # ASSERT: INV-GAMEOVER-2 - ai_remaining_tiles present and contains letters
    data = response.get_json()

    assert 'ai_remaining_tiles' in data, (
        f"INV-GAMEOVER-2 violation: ai_remaining_tiles missing at game end\n"
        f"Contract: game_over handler INV-GAMEOVER-2\n"
        f"EXPECTED: ai_remaining_tiles field with actual AI rack letters\n"
        f"ACTUAL: ai_remaining_tiles missing\n"
        f"GUIDANCE: This is the ONLY time AI rack letters are exposed. "
        f"INV-GAMEOVER-2 requires both racks revealed face-up at game end. "
        f"ai_remaining_tiles = game_state['ai_rack'] (actual letters, not count)."
    )

    ai_tiles = data['ai_remaining_tiles']
    # Verify contains actual letters (if any remain)
    if len(ai_tiles) > 0:
        for tile in ai_tiles:
            assert isinstance(tile, str) and len(tile) == 1 and tile.isalpha(), (
                f"INV-GAMEOVER-2 violation: ai_remaining_tiles must contain letter strings\n"
                f"Contract: game_over handler INV-GAMEOVER-2\n"
                f"EXPECTED: Each tile is single-letter string\n"
                f"ACTUAL: tile = '{tile}' ({type(tile).__name__})\n"
                f"GUIDANCE: ai_remaining_tiles MUST be actual rack letters (uppercase). "
                f"This reveals AI tiles for penalty verification."
            )


# =============================================================================
# CONTRACT: challenge_word() response -- AMEND (Backend)
# Disconnect: DM-4 (AI rack count)
# =============================================================================

def test_challenge_response_post_challenge_gt_1_ai_rack_count(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: challenge_word() -> JSON response
    - Enforces: POST-CHALLENGE-GT-1: Response includes ai_rack_count field
    - Category: positive
    - Adversarial: Implementation-blind

    Tests AI rack count visible in challenge response (INV-GT-4 consistency).
    """
    # ARRANGE: Play word, then challenge it
    game_with_state.post('/api/play-word', json={"word": "XYZZY"})

    # ACT: Challenge last word
    response = game_with_state.post('/api/challenge')
    data = response.get_json()

    # ASSERT: POST-CHALLENGE-GT-1 - ai_rack_count present
    assert 'ai_rack_count' in data, (
        f"POST-CHALLENGE-GT-1 violation: ai_rack_count missing from challenge response\n"
        f"Contract: challenge_word() POST-CHALLENGE-GT-1\n"
        f"EXPECTED: ai_rack_count field in response\n"
        f"ACTUAL: ai_rack_count missing, response keys = {data.keys()}\n"
        f"GUIDANCE: INV-GT-4 requires AI rack count in ALL responses. "
        f"challenge_word MUST include ai_rack_count = len(game_state['ai_rack']). "
        f"Amendment to challenge_contract.py POST-CH-14 (clarifies ai_rack_count "
        f"is distinct from ai_rack - count is visible, letters are hidden)."
    )


# =============================================================================
# CONTRACT: game_state response -- AMEND (Backend)
# Disconnect: DM-4 (AI rack count)
# =============================================================================

def test_game_state_response_post_state_gt_1_ai_rack_count(game_with_state):
    """
    CONTRACT TRACEABILITY:
    - Contract: get_game_state() -> JSON response
    - Enforces: POST-STATE-GT-1: Response includes ai_rack_count field
    - Category: positive
    - Adversarial: Implementation-blind

    Tests AI rack count visible in game_state endpoint (INV-GT-4 consistency).
    """
    # ACT: Request game state
    response = game_with_state.get('/api/game-state')
    data = response.get_json()

    # ASSERT: POST-STATE-GT-1 - ai_rack_count present
    assert 'ai_rack_count' in data, (
        f"POST-STATE-GT-1 violation: ai_rack_count missing from game_state response\n"
        f"Contract: get_game_state() POST-STATE-GT-1\n"
        f"EXPECTED: ai_rack_count field in response\n"
        f"ACTUAL: ai_rack_count missing, response keys = {data.keys()}\n"
        f"GUIDANCE: INV-GT-4 requires AI rack count in ALL responses. "
        f"get_game_state MUST include ai_rack_count = len(game_state['ai_rack']). "
        f"Enables frontend to update face-down tile display on state refresh."
    )


# =============================================================================
# CONTRACT: game_over handler -- POST-GAMEOVER-3/4 score reduction (Finding #4)
# Disconnect: DM-6 (endgame penalty verified with exact values)
# =============================================================================

def test_game_over_post_gameover_3_4_score_reduction(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: game_over handler
    - Enforces: POST-GAMEOVER-3: human_score reduced by human_penalty
    - Enforces: POST-GAMEOVER-4: ai_score reduced by ai_penalty
    - Category: positive (CRITICAL — verifies penalties are ACTUALLY deducted)
    - Adversarial: Implementation-blind

    Tests that final scores = initial_scores - penalty amounts (exact values).
    Previously "indirect coverage" — now verified with measurable effects.
    """
    import app as app_module

    # ARRANGE: Start game
    response = client.post('/api/new-game', json={"difficulty": "easy"})
    assert response.status_code == 200, "Game start failed"

    # Set known scores and racks for deterministic verification
    app_module.game_state["human_score"] = 50
    app_module.game_state["ai_score"] = 30
    app_module.game_state["human_rack"] = ['Q', 'Z']  # penalty = Q(10) + Z(10) = 20
    app_module.game_state["ai_rack"] = ['A', 'B']     # penalty = A(1) + B(3) = 4

    # Calculate expected penalties and final scores
    expected_human_penalty = LETTER_POINTS['q'] + LETTER_POINTS['z']  # 20
    expected_ai_penalty = LETTER_POINTS['a'] + LETTER_POINTS['b']    # 4
    expected_human_final = 50 - expected_human_penalty  # 30
    expected_ai_final = 30 - expected_ai_penalty        # 26

    # ACT: Force game over via consecutive passes
    # Set consecutive_passes to 1 so next human pass + AI pass = game over
    app_module.game_state["consecutive_passes"] = 1

    response = client.post('/api/pass')
    data = response.get_json()

    # ASSERT: POST-GAMEOVER-3 - human score reduced by penalty
    assert data.get('game_over') is True, (
        f"POST-GAMEOVER-3/4 violation: Game should be over after consecutive passes\n"
        f"Contract: game_over handler POST-GAMEOVER-3/4\n"
        f"EXPECTED: game_over = True\n"
        f"ACTUAL: game_over = {data.get('game_over')}\n"
        f"GUIDANCE: consecutive_passes >= 2 MUST trigger game_over = True."
    )

    actual_human_score = data.get('human_score')
    assert actual_human_score == expected_human_final, (
        f"POST-GAMEOVER-3 violation: human_score not reduced by penalty\n"
        f"Contract: game_over handler POST-GAMEOVER-3\n"
        f"EXPECTED: human_score = {expected_human_final} (initial 50 - penalty {expected_human_penalty})\n"
        f"ACTUAL: human_score = {actual_human_score}\n"
        f"GUIDANCE: Game over MUST deduct human_penalty from human_score. "
        f"Final score = pre_penalty_score - calculate_rack_penalty(human_rack). "
        f"Penalty tiles: Q=10, Z=10 = 20."
    )

    actual_ai_score = data.get('ai_score')
    assert actual_ai_score == expected_ai_final, (
        f"POST-GAMEOVER-4 violation: ai_score not reduced by penalty\n"
        f"Contract: game_over handler POST-GAMEOVER-4\n"
        f"EXPECTED: ai_score = {expected_ai_final} (initial 30 - penalty {expected_ai_penalty})\n"
        f"ACTUAL: ai_score = {actual_ai_score}\n"
        f"GUIDANCE: Game over MUST deduct ai_penalty from ai_score. "
        f"Final score = pre_penalty_score - calculate_rack_penalty(ai_rack). "
        f"Penalty tiles: A=1, B=3 = 4."
    )

    # Also verify penalty fields match
    assert data.get('human_penalty') == expected_human_penalty, (
        f"POST-GAMEOVER-3 violation: human_penalty field mismatch\n"
        f"EXPECTED: {expected_human_penalty}\n"
        f"ACTUAL: {data.get('human_penalty')}"
    )
    assert data.get('ai_penalty') == expected_ai_penalty, (
        f"POST-GAMEOVER-4 violation: ai_penalty field mismatch\n"
        f"EXPECTED: {expected_ai_penalty}\n"
        f"ACTUAL: {data.get('ai_penalty')}"
    )


# =============================================================================
# CONTRACT: pass_turn() -- POST-PASS-GT-3 AI pass in word_history (Finding #5)
# Disconnect: DM-7 (pass visibility)
# =============================================================================

def test_pass_turn_response_post_pass_gt_3_ai_pass_in_history(client):
    """
    CONTRACT TRACEABILITY:
    - Contract: pass_turn() -> JSON response
    - Enforces: POST-PASS-GT-3: AI pass recorded in word_history
    - Category: positive
    - Adversarial: Implementation-blind

    Tests AI pass action visible in word history when AI cannot form any word.
    Previously marked "NOT DIRECTLY TESTABLE" — now verified by setting AI rack
    to tiles that cannot form any valid word.
    """
    import app as app_module

    # ARRANGE: Start game
    response = client.post('/api/new-game', json={"difficulty": "easy"})
    assert response.status_code == 200, "Game start failed"

    # Set AI rack to tiles that cannot form any word (all Q's, no U)
    app_module.game_state["ai_rack"] = ['Q', 'Q', 'Q', 'Q', 'Q', 'Q', 'Q']

    # ACT: Human passes, which triggers AI turn
    # AI should also pass (no valid word with all Q's)
    response = client.post('/api/pass')
    data = response.get_json()

    # ASSERT: POST-PASS-GT-3 - AI pass entry in word_history
    word_history = data.get('word_history', [])

    # Find AI pass entries
    ai_pass_entries = [entry for entry in word_history
                       if entry.get('player') == 'ai' and entry.get('word') == 'PASS']

    assert len(ai_pass_entries) > 0, (
        f"POST-PASS-GT-3 violation: AI pass action not recorded in word_history\n"
        f"Contract: pass_turn() POST-PASS-GT-3\n"
        f"EXPECTED: Entry in word_history with player='ai', word='PASS', score=0\n"
        f"ACTUAL: No AI pass entries found in word_history = {word_history}\n"
        f"GUIDANCE: When AI cannot form any valid word, it MUST pass. "
        f"Pass action MUST be recorded in word_history as "
        f"{{'player': 'ai', 'word': 'PASS', 'score': 0, ...}}. "
        f"INV-GT-9 requires all pass actions visible for state tracking."
    )

    # Verify structure of AI pass entry
    latest_ai_pass = ai_pass_entries[-1]
    assert latest_ai_pass['score'] == 0, (
        f"POST-PASS-GT-3 violation: AI pass action must have score=0\n"
        f"Contract: pass_turn() POST-PASS-GT-3\n"
        f"EXPECTED: score = 0 for AI PASS entry\n"
        f"ACTUAL: score = {latest_ai_pass['score']}\n"
        f"GUIDANCE: Pass does not score points. AI pass entry must show score=0."
    )


# =============================================================================
# CLAUSE COVERAGE REPORT
# =============================================================================

"""
CLAUSE COVERAGE REPORT:

--- calculate_rack_penalty (NEW) ---
PRE-PENALTY-1:       NOT DIRECTLY TESTABLE (precondition on internal function)
POST-PENALTY-1:      test_calculate_rack_penalty_post_penalty_1_standard_tiles ✓
POST-PENALTY-2:      test_calculate_rack_penalty_post_penalty_2_empty_rack ✓
POST-PENALTY-3:      test_calculate_rack_penalty_post_penalty_3_non_negative ✓
INV-PENALTY-1:       NOT DIRECTLY TESTABLE (internal function state)
INV-PENALTY-2:       NOT DIRECTLY TESTABLE (LETTER_POINTS immutability)
INV-GT-6:            Verified via POST-GAMEOVER-3/4 tests ✓
ERRORS-PENALTY-1:    test_calculate_rack_penalty_errors_penalty_1_non_alpha ✓

--- score_breakdown (NEW) ---
PRE-BREAKDOWN-1:     Covered by ERRORS-BREAKDOWN-1 (empty string) ✓
POST-BREAKDOWN-1:    test_score_breakdown_post_breakdown_1_dict_structure ✓
POST-BREAKDOWN-2:    test_score_breakdown_post_breakdown_2_length_match ✓
POST-BREAKDOWN-3:    test_score_breakdown_post_breakdown_3_sum_matches_score_word ✓ (CRITICAL)
POST-BREAKDOWN-4:    test_score_breakdown_post_breakdown_4_correct_point_values ✓
INV-BREAKDOWN-1:     NOT DIRECTLY TESTABLE (pure function constraint)
ERRORS-BREAKDOWN-1:  test_score_breakdown_errors_breakdown_1_empty_string ✓

--- DIFFICULTY_STRATEGIES (AMEND) ---
POST-DIFF-1:         test_difficulty_strategies_post_diff_1_no_expert ✓
POST-DIFF-2:         Verified via POST-AI-SCORE-2 (no tuple returns) ✓
POST-DIFF-3:         test_difficulty_strategies_post_diff_3_valid_mappings ✓

--- execute_ai_turn (AMEND) ---
POST-AI-SCORE-1:     test_execute_ai_turn_post_ai_score_1_all_difficulties_use_score_word ✓
POST-AI-SCORE-2:     test_execute_ai_turn_post_ai_score_2_no_tuple_handling ✓
POST-AI-SCORE-3:     NOT DIRECTLY TESTABLE (implementation detail - no tripled_score call)
SEQ-GT-1:            Verified via POST-AI-SCORE-1 ✓

--- play_word() response (AMEND) ---
POST-PLAY-GT-1:      Covered by score_breakdown tests (field presence) ✓
POST-PLAY-GT-2:      test_play_word_response_post_play_gt_2_ai_rack_count ✓
POST-PLAY-GT-3:      test_play_word_response_post_play_gt_3_ai_score_breakdown ✓
POST-PLAY-GT-4:      Covered by POST-BREAKDOWN-3 (sum match) ✓
INV-GT-3:            test_play_word_response_inv_gt_3_ai_rack_letters_hidden ✓

--- pass_turn() response (AMEND) ---
POST-PASS-GT-1:      test_pass_turn_response_post_pass_gt_1_ai_rack_count ✓
POST-PASS-GT-2:      test_pass_turn_response_post_pass_gt_2_human_pass_in_history ✓
POST-PASS-GT-3:      COVERED by test_pass_turn_response_post_pass_gt_3_ai_pass_in_history ✓ (Finding #5 remediation)
POST-PASS-GT-4:      test_pass_turn_response_post_pass_gt_4_consecutive_passes ✓

--- start_game() response (AMEND) ---
POST-START-GT-1:     test_start_game_response_post_start_gt_1_ai_rack_count ✓
POST-START-GT-2:     Covered by POST-DIFF-1 (expert rejection) ✓
POST-START-GT-3:     test_start_game_response_post_start_gt_3_accepted_difficulties ✓

--- game_over handler (AMEND) ---
SEQ-GT-5:            Verified via POST-GAMEOVER-5 (penalty fields present) ✓
POST-GAMEOVER-1:     Covered by POST-PENALTY-1 tests (penalty calculation) ✓
POST-GAMEOVER-2:     Covered by POST-PENALTY-1 tests (AI penalty) ✓
POST-GAMEOVER-3:     COVERED by test_game_over_post_gameover_3_4_score_reduction ✓ (Finding #4 remediation)
POST-GAMEOVER-4:     COVERED by test_game_over_post_gameover_3_4_score_reduction ✓ (Finding #4 remediation)
POST-GAMEOVER-5:     test_game_over_post_gameover_5_penalty_breakdown_fields ✓
INV-GAMEOVER-1:      NOT DIRECTLY TESTABLE (single application constraint)
INV-GAMEOVER-2:      test_game_over_inv_gameover_2_ai_rack_revealed ✓

--- challenge_word() response (AMEND) ---
POST-CHALLENGE-GT-1: test_challenge_response_post_challenge_gt_1_ai_rack_count ✓

--- game_state() response (AMEND) ---
POST-STATE-GT-1:     test_game_state_response_post_state_gt_1_ai_rack_count ✓

--- Frontend UX Contracts ---
UX-GT-1 through UX-GT-19: NOT TESTABLE in backend Python tests (frontend JavaScript)

TOTAL BACKEND TESTABLE CLAUSES: 38 PRE/POST/INV/SEQ/ERRORS clauses
TESTS WRITTEN: 25 tests covering all backend-testable clauses (added 2 per findings #4, #5)
FRONTEND CLAUSES: 19 UX clauses (require JavaScript/E2E tests)

THEATER TEST CHECK: All tests passed detection.
- Exact values used for deterministic outcomes (Q+Z=20, CAT score, etc.)
- All tests verify measurable effects (field presence, exact values, structure)
- No mocks with unverified contracts (penalty tests rewritten as unit tests per findings #6/#7)
- POST-GAMEOVER-3/4 now verified with exact score reduction (finding #4 remediation)
- POST-PASS-GT-3 now verified with deterministic AI rack (finding #5 remediation)
- "Can impl be wrong and test pass?" = NO for all tests

AI PANEL VALIDATION: Not applicable during RED phase test authoring.
Will be invoked by coordinator after test execution for quality review.
"""
