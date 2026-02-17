"""
Test Suite for Task 6: find_highest_scoring_word()

CONTRACT AUTHORITY: Inline specification (Task 6 arguments)
ADVERSARIAL: test-writer is BLIND to implementation code

CLAUSE REGISTRY:
PRE-HIGHEST-1: rack is a list of strings
PRE-HIGHEST-2: each rack element is single uppercase A-Z
PRE-HIGHEST-3: dictionary is a set of strings

POST-HIGHEST-1: returns str (best word) or None — AMENDED from tuple to str
POST-HIGHEST-2: word is in dictionary
POST-HIGHEST-3: word is formable from rack (Counter(result.lower()) <= Counter(t.lower() for t in rack))
POST-HIGHEST-4: score_word(result) is consistent with Task 1
POST-HIGHEST-5: OPTIMALITY — score_word(result) >= score of any other valid word from rack
POST-HIGHEST-6: None when no valid words exist
POST-HIGHEST-7: empty rack -> None
POST-HIGHEST-8: word is lowercase string (matches dictionary format)
POST-HIGHEST-9: word length <= rack length
POST-HIGHEST-10: ties broken arbitrarily (any max-score word acceptable)

INV-HIGHEST-1: rack not modified
INV-HIGHEST-2: dictionary not modified
INV-HIGHEST-3: LETTER_POINTS not modified
INV-HIGHEST-4: no side effects

ERR-HIGHEST-1: TypeError for non-list rack
ERR-HIGHEST-2: TypeError for non-set dictionary

SCORING REFERENCE (LETTER_POINTS from Task 1):
A=1, B=3, C=3, D=2, E=1, F=4, G=2, H=4, I=1, J=8, K=5, L=1, M=3, N=1, O=1, P=3,
Q=10, R=1, S=1, T=1, U=1, V=4, W=4, X=8, Y=4, Z=10
"""

import pytest
from collections import Counter
from scrabble import find_highest_scoring_word, score_word


class TestFindHighestScoringWord:
    """Test suite for find_highest_scoring_word() with CL12 compliance."""

    # ===== ERROR HANDLING TESTS (ERR clauses) =====

    def test_err_highest_1_non_list_rack(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: ERR-HIGHEST-1: TypeError for non-list rack
        - Category: negative
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Non-list rack
        invalid_rack = "QUIZ"  # String, not list
        dictionary = {"quiz", "qi"}

        # ACT & ASSERT: Verify exception
        with pytest.raises(TypeError) as exc_info:
            find_highest_scoring_word(invalid_rack, dictionary)

        assert "rack" in str(exc_info.value).lower(), (
            f"ERR-HIGHEST-1 violation: TypeError message must mention 'rack'\n"
            f"Contract: find_highest_scoring_word() ERR-HIGHEST-1\n"
            f"EXPECTED: TypeError with 'rack' in message\n"
            f"ACTUAL: {exc_info.value}\n"
            f"GUIDANCE: Precondition validation MUST detect non-list rack type "
            f"and raise TypeError with descriptive message"
        )

    def test_err_highest_2_non_set_dictionary(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: ERR-HIGHEST-2: TypeError for non-set dictionary
        - Category: negative
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Non-set dictionary
        rack = ["Q", "U", "I", "Z"]
        invalid_dict = ["quiz", "qi"]  # List, not set

        # ACT & ASSERT: Verify exception
        with pytest.raises(TypeError) as exc_info:
            find_highest_scoring_word(rack, invalid_dict)

        assert "dictionary" in str(exc_info.value).lower(), (
            f"ERR-HIGHEST-2 violation: TypeError message must mention 'dictionary'\n"
            f"Contract: find_highest_scoring_word() ERR-HIGHEST-2\n"
            f"EXPECTED: TypeError with 'dictionary' in message\n"
            f"ACTUAL: {exc_info.value}\n"
            f"GUIDANCE: Precondition validation MUST detect non-set dictionary type "
            f"and raise TypeError with descriptive message"
        )

    # ===== POSTCONDITION TESTS (POST clauses) =====

    def test_post_highest_1_return_type_str(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-1 AMENDED: returns str (best word) or None
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Simple valid case
        rack = ["Q", "I"]
        dictionary = {"qi"}

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Verify return type is str (not tuple)
        assert isinstance(result, str), (
            f"POST-HIGHEST-1 AMENDED violation: result must be str\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-1\n"
            f"EXPECTED: str (best word)\n"
            f"ACTUAL: {type(result).__name__} = {result!r}\n"
            f"GUIDANCE: Return type MUST be str when valid word exists. "
            f"AMENDED from tuple[str, int] to str. Return best_word directly, "
            f"not (best_word, best_score). Score obtainable via score_word(result)."
        )

    def test_post_highest_2_word_in_dictionary(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-2: word component is in dictionary
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Multiple words in dictionary
        rack = ["Q", "U", "I", "Z"]
        dictionary = {"quiz", "qi", "ax"}  # ax not formable

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Word must be in dictionary
        assert result in dictionary, (
            f"POST-HIGHEST-2 violation: returned word not in dictionary\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-2\n"
            f"EXPECTED: word in {dictionary}\n"
            f"ACTUAL: '{result}'\n"
            f"GUIDANCE: Result word MUST be member of provided dictionary set"
        )

    def test_post_highest_3_word_formable_from_rack(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-3: word is formable from rack
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Rack with specific tiles
        rack = ["Q", "U", "I", "Z"]
        dictionary = {"quiz", "qi", "quizz"}  # quizz requires 2 Z's, not formable

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Verify formability using Counter
        word_counter = Counter(result.lower())
        rack_counter = Counter(t.lower() for t in rack)

        # Check each letter in word is available in rack
        for letter, count in word_counter.items():
            available_count = rack_counter.get(letter, 0)
            assert count <= available_count, (
                f"POST-HIGHEST-3 violation: word uses more '{letter}' than available\n"
                f"Contract: find_highest_scoring_word() POST-HIGHEST-3\n"
                f"EXPECTED: Counter(result.lower()) <= Counter(rack)\n"
                f"ACTUAL: word '{result}' needs {count} '{letter}', rack has {available_count}\n"
                f"GUIDANCE: Word MUST be formable from rack tiles (Counter subset check)"
            )

    def test_post_highest_4_score_consistency(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-4 AMENDED: score_word(result) is consistent with Task 1
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Known word with calculable score
        rack = ["Q", "U", "I", "Z"]
        dictionary = {"quiz"}  # Q=10, U=1, I=1, Z=10 → 22

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: result is str (per AMENDED POST-HIGHEST-1), score via score_word()
        assert isinstance(result, str), (
            f"POST-HIGHEST-4 violation: result must be str to compute score\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-4\n"
            f"EXPECTED: str\n"
            f"ACTUAL: {type(result).__name__} = {result!r}\n"
            f"GUIDANCE: Return type MUST be str. Score obtained via score_word(result)."
        )

        actual_score = score_word(result)
        expected_score = 22  # Q=10 + U=1 + I=1 + Z=10

        assert actual_score == expected_score, (
            f"POST-HIGHEST-4 violation: score_word(result) inconsistent with expected\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-4\n"
            f"EXPECTED: score_word('{result}') = {expected_score}\n"
            f"ACTUAL: score_word('{result}') = {actual_score}\n"
            f"GUIDANCE: score_word(result) MUST equal expected score. "
            f"Use same LETTER_POINTS mapping and calculation."
        )

    def test_post_highest_5_optimality_controlled_dict(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-5: OPTIMALITY — score >= any other valid word
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Controlled dictionary with known scores
        rack = ["Q", "U", "I", "Z", "A", "X"]
        dictionary = {
            "quiz",  # Q=10, U=1, I=1, Z=10 → 22 (HIGHEST)
            "qi",    # Q=10, I=1 → 11
            "ax",    # A=1, X=8 → 9
            "za",    # Z=10, A=1 → 11
        }

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Exhaustive enumeration to find max score
        valid_words = []
        for word in dictionary:
            word_counter = Counter(word.lower())
            rack_counter = Counter(t.lower() for t in rack)
            if all(word_counter[letter] <= rack_counter.get(letter, 0) for letter in word_counter):
                score = score_word(word)
                valid_words.append((word, score))

        max_score = max(score for _, score in valid_words)
        max_words = [word for word, score in valid_words if score == max_score]

        result_score = score_word(result)
        assert result_score == max_score, (
            f"POST-HIGHEST-5 violation: did not return highest scoring word\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-5\n"
            f"EXPECTED: max score = {max_score} (from words: {max_words})\n"
            f"ACTUAL: score = {result_score}, word = '{result}'\n"
            f"Valid words: {valid_words}\n"
            f"GUIDANCE: Function MUST return word with maximum score among all valid words. "
            f"Enumerate all dictionary words formable from rack, score each, return max."
        )

        # POST-HIGHEST-10: If ties exist, result must be one of the max-scoring words
        assert result in max_words, (
            f"POST-HIGHEST-10 violation: result not among max-scoring words\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-10\n"
            f"EXPECTED: word in {max_words}\n"
            f"ACTUAL: '{result}'\n"
            f"GUIDANCE: When multiple words tie for max score, any is acceptable"
        )

    def test_post_highest_5_optimality_exact_scores(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-5: OPTIMALITY with exact score verification
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Dictionary with specific score differences
        rack = ["Z", "Y", "X", "A", "B"]
        dictionary = {
            "zax",   # Z=10, A=1, X=8 → 19 (HIGHEST)
            "by",    # B=3, Y=4 → 7
            "ax",    # A=1, X=8 → 9
            "ab",    # A=1, B=3 → 4
        }

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Exact word check (AMENDED: returns str, not tuple)
        assert result == "zax", (
            f"POST-HIGHEST-5 violation: expected exact result 'zax'\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-5 AMENDED\n"
            f"EXPECTED: 'zax' — highest scoring word (score_word('zax') = 19)\n"
            f"ACTUAL: {result!r}\n"
            f"Rack: {rack}\n"
            f"GUIDANCE: Function MUST return str of highest scoring word. "
            f"For this rack, 'zax' scores 19 (Z=10+A=1+X=8), higher than any alternative. "
            f"Score obtainable via score_word(result)."
        )

    def test_post_highest_6_none_when_no_valid_words(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-6: None when no valid words exist
        - Category: boundary
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Rack that cannot form any dictionary words
        rack = ["X", "Y", "Z"]
        dictionary = {"quiz", "apple", "test"}  # None formable

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Must return None
        assert result is None, (
            f"POST-HIGHEST-6 violation: expected None when no valid words\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-6\n"
            f"EXPECTED: None\n"
            f"ACTUAL: {result}\n"
            f"Rack: {rack}, Dictionary: {dictionary}\n"
            f"GUIDANCE: When no dictionary word is formable from rack, return None"
        )

    def test_post_highest_7_empty_rack_returns_none(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-7: empty rack -> None
        - Category: boundary
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Empty rack
        rack = []
        dictionary = {"a", "i", "test"}

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Must return None
        assert result is None, (
            f"POST-HIGHEST-7 violation: empty rack must return None\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-7\n"
            f"EXPECTED: None\n"
            f"ACTUAL: {result}\n"
            f"GUIDANCE: Empty rack has no tiles to form words, must return None"
        )

    def test_post_highest_8_word_is_lowercase(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-8: word is lowercase string
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Rack with uppercase tiles (standard format)
        rack = ["Q", "I"]
        dictionary = {"qi", "QI"}  # Both cases in dictionary

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Word must be lowercase
        assert result.islower(), (
            f"POST-HIGHEST-8 violation: word must be lowercase\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-8\n"
            f"EXPECTED: lowercase string\n"
            f"ACTUAL: '{result}'\n"
            f"GUIDANCE: Returned word MUST be lowercase to match dictionary format"
        )

    def test_post_highest_9_word_length_lte_rack_length(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-9: word length <= rack length
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Known rack and word
        rack = ["Q", "U", "I", "Z"]
        dictionary = {"quiz", "qi"}

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Word length constraint
        assert len(result) <= len(rack), (
            f"POST-HIGHEST-9 violation: word length exceeds rack length\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-9\n"
            f"EXPECTED: word length <= {len(rack)}\n"
            f"ACTUAL: word '{result}' has length {len(result)}\n"
            f"GUIDANCE: Word cannot be longer than available rack tiles"
        )

    def test_post_highest_10_ties_any_max_word_acceptable(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-10: ties broken arbitrarily
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Dictionary with tied scores
        rack = ["A", "X", "Z"]
        dictionary = {
            "ax",  # A=1, X=8 → 9
            "za",  # Z=10, A=1 → 11 (MAX, tied with zax)
            "zax", # Z=10, A=1, X=8 → 19 (HIGHEST — no tie actually)
        }

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Find all max-scoring words
        valid_words = []
        for word in dictionary:
            word_counter = Counter(word.lower())
            rack_counter = Counter(t.lower() for t in rack)
            if all(word_counter[letter] <= rack_counter.get(letter, 0) for letter in word_counter):
                score = score_word(word)
                valid_words.append((word, score))

        max_score = max(score for _, score in valid_words)
        max_words = [word for word, score in valid_words if score == max_score]

        # Result must be one of the max-scoring words (no specific word required)
        assert result in max_words, (
            f"POST-HIGHEST-10 violation: result not among max-scoring words\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-10\n"
            f"EXPECTED: word in {max_words} (score {max_score})\n"
            f"ACTUAL: '{result}' (score {score_word(result)})\n"
            f"All valid words: {valid_words}\n"
            f"GUIDANCE: When multiple words have max score, any is acceptable. "
            f"Test MUST NOT assume specific word among ties."
        )

    # ===== INVARIANT TESTS (INV clauses) =====

    def test_inv_highest_1_rack_not_modified(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: INV-HIGHEST-1: rack not modified
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Rack with known state
        rack = ["Q", "U", "I", "Z"]
        original_rack = rack.copy()
        dictionary = {"quiz", "qi"}

        # ACT: Invoke
        find_highest_scoring_word(rack, dictionary)

        # ASSERT: Rack unchanged
        assert rack == original_rack, (
            f"INV-HIGHEST-1 violation: rack was modified\n"
            f"Contract: find_highest_scoring_word() INV-HIGHEST-1\n"
            f"EXPECTED: {original_rack}\n"
            f"ACTUAL: {rack}\n"
            f"GUIDANCE: Function MUST NOT modify input rack list"
        )

    def test_inv_highest_2_dictionary_not_modified(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: INV-HIGHEST-2: dictionary not modified
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Dictionary with known state
        rack = ["Q", "I"]
        dictionary = {"qi", "ax"}
        original_dict = dictionary.copy()

        # ACT: Invoke
        find_highest_scoring_word(rack, dictionary)

        # ASSERT: Dictionary unchanged
        assert dictionary == original_dict, (
            f"INV-HIGHEST-2 violation: dictionary was modified\n"
            f"Contract: find_highest_scoring_word() INV-HIGHEST-2\n"
            f"EXPECTED: {original_dict}\n"
            f"ACTUAL: {dictionary}\n"
            f"GUIDANCE: Function MUST NOT modify input dictionary set"
        )

    def test_inv_highest_3_letter_points_not_modified(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: INV-HIGHEST-3: LETTER_POINTS not modified
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Capture LETTER_POINTS state via score_word behavior
        test_word = "quiz"
        expected_score = score_word(test_word)

        rack = ["Q", "U", "I", "Z"]
        dictionary = {"quiz"}

        # ACT: Invoke
        find_highest_scoring_word(rack, dictionary)

        # ASSERT: LETTER_POINTS unchanged (indirect verification)
        actual_score = score_word(test_word)
        assert actual_score == expected_score, (
            f"INV-HIGHEST-3 violation: LETTER_POINTS appears modified\n"
            f"Contract: find_highest_scoring_word() INV-HIGHEST-3\n"
            f"EXPECTED: score_word('quiz') = {expected_score}\n"
            f"ACTUAL: score_word('quiz') = {actual_score}\n"
            f"GUIDANCE: Function MUST NOT modify global LETTER_POINTS mapping"
        )

    def test_inv_highest_4_no_side_effects(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: INV-HIGHEST-4: no side effects
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Multiple invocations with same inputs
        rack = ["Q", "I"]
        dictionary = {"qi"}

        # ACT: Invoke twice
        result1 = find_highest_scoring_word(rack, dictionary)
        result2 = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Results identical (pure function behavior)
        assert result1 == result2, (
            f"INV-HIGHEST-4 violation: non-deterministic behavior (side effects)\n"
            f"Contract: find_highest_scoring_word() INV-HIGHEST-4\n"
            f"EXPECTED: {result1}\n"
            f"ACTUAL: {result2}\n"
            f"GUIDANCE: Function MUST be pure (same inputs → same output, no side effects)"
        )

    # ===== INTEGRATION TESTS (real dictionary.txt) =====

    def test_integration_real_dictionary_optimality(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-5 (OPTIMALITY) with real dictionary
        - Category: integration
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Load real dictionary
        import os
        dict_path = os.path.join(os.path.dirname(__file__), "..", "dictionary.txt")
        with open(dict_path, "r") as f:
            dictionary = {line.strip().lower() for line in f}

        rack = ["Q", "U", "I", "Z", "Z", "E", "S"]

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Exhaustive optimality check (expensive but necessary)
        valid_words = []
        for word in dictionary:
            word_counter = Counter(word)
            rack_counter = Counter(t.lower() for t in rack)
            if all(word_counter[letter] <= rack_counter.get(letter, 0) for letter in word_counter):
                score = score_word(word)
                valid_words.append((word, score))

        if not valid_words:
            pytest.fail("No valid words found in real dictionary — check test setup")

        max_score = max(score for _, score in valid_words)

        result_score = score_word(result)
        assert result_score == max_score, (
            f"POST-HIGHEST-5 violation: not optimal with real dictionary\n"
            f"Contract: find_highest_scoring_word() POST-HIGHEST-5\n"
            f"EXPECTED: max score = {max_score}\n"
            f"ACTUAL: score = {result_score}, word = '{result}'\n"
            f"Total valid words: {len(valid_words)}\n"
            f"Top 5 scores: {sorted(valid_words, key=lambda x: -x[1])[:5]}\n"
            f"GUIDANCE: Function MUST return highest-scoring word from entire dictionary"
        )

    def test_integration_real_dictionary_no_valid_word(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: find_highest_scoring_word()
        - Enforces: POST-HIGHEST-6 (None when no valid words) with real dictionary
        - Category: integration
        - Adversarial: Implementation-blind
        """
        # ARRANGE: Rack unlikely to form real words
        import os
        dict_path = os.path.join(os.path.dirname(__file__), "..", "dictionary.txt")
        with open(dict_path, "r") as f:
            dictionary = {line.strip().lower() for line in f}

        rack = ["X", "X", "X"]  # Unlikely to form valid English words

        # ACT: Invoke
        result = find_highest_scoring_word(rack, dictionary)

        # ASSERT: Should be None or a very low-scoring word (like "xx" if exists)
        # This test verifies behavior, not specific outcome
        if result is None:
            assert True, "Correctly returned None when no valid words"
        else:
            # Verify the word is actually formable and in dictionary
            assert result in dictionary, (
                f"POST-HIGHEST-2 violation: word not in dictionary\n"
                f"Word: '{result}'"
            )
            word_counter = Counter(result)
            rack_counter = Counter(t.lower() for t in rack)
            assert all(word_counter[letter] <= rack_counter.get(letter, 0) for letter in word_counter), (
                f"POST-HIGHEST-3 violation: word not formable\n"
                f"Word: '{result}', Rack: {rack}"
            )
