"""
Task 7: Adversarial Tests for find_highest_scoring_word_with_triple()
========================================================================

Contract Authority: contracts/scrabble_contract.py (Task 7 clauses)
Test Writer: BLIND to implementation (adversarial TDD enforcement)
All tests use exact deterministic values per contract specification.

Clause Coverage Target: All PRE-TRIPLE-*, POST-TRIPLE-*, INV-TRIPLE-*, ERR-TRIPLE-* clauses
"""

import os
import unittest
from collections import Counter

from scrabble import find_highest_scoring_word_with_triple, score_word, LETTER_POINTS


class TestFindHighestScoringWordWithTriple(unittest.TestCase):
    """
    CONTRACT TRACEABILITY:
    - Contract: find_highest_scoring_word_with_triple_contract()
    - File: contracts/scrabble_contract.py lines 1078-1291
    - Category: Tier 1 Behavioral Contract
    - Adversarial: Implementation-blind, error messages are full specifications
    """

    # =========================================================================
    # PRECONDITION TESTS (Type Safety)
    # =========================================================================

    def test_err_triple_1_non_list_rack(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: ERR-TRIPLE-1 — TypeError for non-list rack
        - Category: negative (error condition)
        - Adversarial: Implementation-blind
        """
        with self.assertRaises(TypeError) as ctx:
            find_highest_scoring_word_with_triple("QUIZ", {"quiz"})

        self.assertIn(
            "rack",
            str(ctx.exception).lower(),
            (
                "ERR-TRIPLE-1 violation: TypeError for non-list rack\n"
                "Contract: find_highest_scoring_word_with_triple() ERR-TRIPLE-1\n"
                "EXPECTED: TypeError raised when rack is not a list\n"
                "ACTUAL: Exception message does not mention 'rack'\n"
                "GUIDANCE: Error message MUST identify the parameter that violated "
                "the type constraint (rack MUST be a list). Clear error messages help "
                "callers diagnose usage errors quickly."
            ),
        )

    def test_err_triple_2_non_set_dictionary(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: ERR-TRIPLE-2 — TypeError for non-set dictionary
        - Category: negative (error condition)
        - Adversarial: Implementation-blind
        """
        with self.assertRaises(TypeError) as ctx:
            find_highest_scoring_word_with_triple(["Q", "U", "I", "Z"], ["quiz"])

        self.assertIn(
            "dictionary",
            str(ctx.exception).lower(),
            (
                "ERR-TRIPLE-2 violation: TypeError for non-set dictionary\n"
                "Contract: find_highest_scoring_word_with_triple() ERR-TRIPLE-2\n"
                "EXPECTED: TypeError raised when dictionary is not a set\n"
                "ACTUAL: Exception message does not mention 'dictionary'\n"
                "GUIDANCE: Error message MUST identify the parameter that violated "
                "the type constraint (dictionary MUST be a set). This ensures callers "
                "know which argument is incorrect."
            ),
        )

    # =========================================================================
    # POSTCONDITION TESTS (Return Value Structure and Scoring)
    # =========================================================================

    def test_post_triple_1_returns_tuple_when_valid_words_exist(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-1 — returns tuple (str, int) when valid words exist
        - Category: positive (happy path)
        - Adversarial: Implementation-blind
        """
        result = find_highest_scoring_word_with_triple(
            ["Q", "U", "I", "Z"], {"quiz", "qi"}
        )

        self.assertIsInstance(
            result,
            tuple,
            (
                "POST-TRIPLE-1 violation: must return tuple when valid words exist\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-1\n"
                f"EXPECTED: tuple (str, int)\n"
                f"ACTUAL: {type(result).__name__}\n"
                "GUIDANCE: When at least one word is formable from rack and in dictionary, "
                "return value MUST be a tuple containing the word (str) and its tripled "
                "score (int). The tuple structure allows callers to access both components."
            ),
        )

        self.assertEqual(
            len(result),
            2,
            (
                "POST-TRIPLE-1 violation: tuple must have exactly 2 elements\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-1\n"
                f"EXPECTED: len(result) == 2 (word, tripled_score)\n"
                f"ACTUAL: len(result) == {len(result)}\n"
                "GUIDANCE: The return tuple MUST contain exactly two elements: the word "
                "and its tripled score. No additional metadata should be included."
            ),
        )

        self.assertIsInstance(
            result[0],
            str,
            (
                "POST-TRIPLE-1 violation: word component must be string\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-1\n"
                f"EXPECTED: result[0] is str\n"
                f"ACTUAL: result[0] is {type(result[0]).__name__}\n"
                "GUIDANCE: The first tuple element MUST be the word as a string "
                "(matching dictionary format, which is lowercase alphabetic)."
            ),
        )

        self.assertIsInstance(
            result[1],
            int,
            (
                "POST-TRIPLE-1 violation: score component must be int\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-1\n"
                f"EXPECTED: result[1] is int\n"
                f"ACTUAL: result[1] is {type(result[1]).__name__}\n"
                "GUIDANCE: The second tuple element MUST be the tripled score as an "
                "integer. Scores are whole numbers (sum of positive integer letter values)."
            ),
        )

    def test_post_triple_2_word_in_dictionary(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-2 — word component is in dictionary
        - Category: positive (validity constraint)
        - Adversarial: Implementation-blind
        """
        dictionary = {"quiz", "qi", "ax", "za"}
        result = find_highest_scoring_word_with_triple(
            ["Q", "U", "I", "Z"], dictionary
        )

        self.assertIn(
            result[0],
            dictionary,
            (
                "POST-TRIPLE-2 violation: returned word not in dictionary\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-2\n"
                f"EXPECTED: result[0] in dictionary\n"
                f"ACTUAL: result[0] == '{result[0]}', dictionary == {dictionary}\n"
                "GUIDANCE: The returned word MUST be present in the dictionary parameter. "
                "Only real dictionary words are valid — no fabricated words, no words "
                "from other sources. This is the dictionary validity constraint (INV-08)."
            ),
        )

    def test_post_triple_3_word_formable_from_rack(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-3 — word is formable from rack (Counter subset)
        - Category: positive (formability constraint)
        - Adversarial: Implementation-blind
        """
        rack = ["Q", "U", "I", "Z"]
        dictionary = {"quiz", "quizzes", "qi"}  # "quizzes" not formable (needs 2 Z's)
        result = find_highest_scoring_word_with_triple(rack, dictionary)

        rack_counter = Counter(t.lower() for t in rack)
        word_counter = Counter(result[0])

        # Check Counter subset relationship
        for letter, count in word_counter.items():
            self.assertLessEqual(
                count,
                rack_counter[letter],
                (
                    "POST-TRIPLE-3 violation: word uses more of letter than available in rack\n"
                    "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-3\n"
                    f"EXPECTED: Counter('{result[0]}')['{letter}'] <= Counter(rack)['{letter}']\n"
                    f"ACTUAL: word needs {count} '{letter}', rack has {rack_counter[letter]}\n"
                    f"Rack: {rack}\n"
                    f"Word: '{result[0]}'\n"
                    "GUIDANCE: A word is formable from rack if and only if, for every letter L "
                    "in the word, the count of L in the word does NOT exceed the count of L in "
                    "the rack. This is the Counter-subset relationship. Comparison MUST be "
                    "case-insensitive (rack uppercase, word lowercase). Cannot use tiles that "
                    "don't exist (INV-08)."
                ),
            )

    def test_post_triple_4_score_equals_formula(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-4 — score == score_word(word) + 2 * max(LETTER_POINTS[l])
        - Category: positive (scoring formula consistency)
        - Adversarial: Implementation-blind
        """
        # "quiz": Q=10, U=1, I=1, Z=10 → base=22, max_letter=10 → tripled=22+2*10=42
        result = find_highest_scoring_word_with_triple(
            ["Q", "U", "I", "Z"], {"quiz"}
        )

        base_score = score_word(result[0])
        max_letter_value = max(LETTER_POINTS[letter] for letter in result[0])
        expected_tripled_score = base_score + 2 * max_letter_value

        self.assertEqual(
            result[1],
            expected_tripled_score,
            (
                "POST-TRIPLE-4 violation: tripled score does not match formula\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-4\n"
                f"Word: '{result[0]}'\n"
                f"EXPECTED: score_word('{result[0]}') + 2 * max(LETTER_POINTS[l] for l in '{result[0]}')\n"
                f"         = {base_score} + 2 * {max_letter_value} = {expected_tripled_score}\n"
                f"ACTUAL: result[1] == {result[1]}\n"
                "GUIDANCE: The tripled score MUST be computed by the formula:\n"
                "  base_score + 2 * (highest-value letter in word)\n"
                "This formula represents tripling exactly ONE letter (the best one): "
                "when you triple a letter worth V, it adds 2*V to the base score (since "
                "1*V becomes 3*V, adding 2*V). The highest-value letter maximizes the bonus. "
                "MUST use score_word() for base (consistency with Task 1) and LETTER_POINTS "
                "for letter values (consistency with CONST-1)."
            ),
        )

    def test_post_triple_5_optimality_quiz_beats_qi(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-5 — OPTIMALITY: tripled score >= all other valid words
        - Category: positive (optimality proof with controlled dictionary)
        - Adversarial: Implementation-blind
        """
        # "quiz": base=22, tripled=42 (triple Q=10 or Z=10)
        # "qi": base=11, tripled=31 (triple Q=10)
        # Optimal: "quiz" at 42 beats "qi" at 31
        dictionary = {"quiz", "qi"}
        result = find_highest_scoring_word_with_triple(
            ["Q", "U", "I", "Z"], dictionary
        )

        # Compute tripled scores for all valid words
        all_valid = ["quiz", "qi"]  # both formable from rack
        tripled_scores = {}
        for word in all_valid:
            base = score_word(word)
            max_val = max(LETTER_POINTS[l] for l in word)
            tripled_scores[word] = base + 2 * max_val

        max_tripled_score = max(tripled_scores.values())

        self.assertEqual(
            result[1],
            max_tripled_score,
            (
                "POST-TRIPLE-5 violation: returned word does not have maximum tripled score\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-5\n"
                f"EXPECTED: max tripled score across all valid words = {max_tripled_score}\n"
                f"ACTUAL: result[1] == {result[1]}\n"
                f"Word returned: '{result[0]}'\n"
                f"All valid words and tripled scores: {tripled_scores}\n"
                "GUIDANCE: OPTIMALITY requires the returned word to have a tripled score "
                "greater than or equal to EVERY other valid word formable from the rack. "
                "This is a global maximum search, not a local heuristic. For ALL words w "
                "in dictionary that can be formed from rack, the tripled score of the "
                "returned word MUST be >= tripled score of w. This is the core optimization "
                "objective of Task 7."
            ),
        )

    def test_post_triple_5_optimality_zax_beats_za_ax(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-5 — OPTIMALITY with three-word comparison
        - Category: positive (optimality with multiple candidates)
        - Adversarial: Implementation-blind
        """
        # "ax": base=9, tripled=25 (triple X=8)
        # "za": base=11, tripled=31 (triple Z=10)
        # "zax": base=19, tripled=39 (triple Z=10)
        # Optimal: "zax" at 39 beats "za" at 31 beats "ax" at 25
        dictionary = {"ax", "za", "zax"}
        result = find_highest_scoring_word_with_triple(
            ["Z", "A", "X"], dictionary
        )

        self.assertEqual(
            result,
            ("zax", 39),
            (
                "POST-TRIPLE-5 violation: did not return highest tripled-scoring word\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-5\n"
                "EXPECTED: ('zax', 39)\n"
                "  'zax': Z(10)+A(1)+X(8)=19 base, triple Z → 19+2*10=39\n"
                "  'za': Z(10)+A(1)=11 base, triple Z → 11+2*10=31\n"
                "  'ax': A(1)+X(8)=9 base, triple X → 9+2*8=25\n"
                f"ACTUAL: {result}\n"
                "GUIDANCE: OPTIMALITY (POST-TRIPLE-5) requires returning the word with "
                "the maximum tripled score. All three words are formable, but 'zax' at "
                "39 is strictly better than 'za' at 31 and 'ax' at 25. The function MUST "
                "compute tripled scores for ALL valid candidates and return the maximum."
            ),
        )

    def test_post_triple_6_none_when_no_valid_words(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-6 — None when no valid words exist
        - Category: boundary (empty result set)
        - Adversarial: Implementation-blind
        """
        # Rack has ["X", "Y", "Z"], dictionary has {"quiz", "apple"}
        # Neither "quiz" nor "apple" is formable from rack
        result = find_highest_scoring_word_with_triple(
            ["X", "Y", "Z"], {"quiz", "apple"}
        )

        self.assertIsNone(
            result,
            (
                "POST-TRIPLE-6 violation: must return None when no valid words exist\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-6\n"
                "EXPECTED: None (no words in dictionary are formable from rack)\n"
                f"ACTUAL: {result}\n"
                "Rack: ['X', 'Y', 'Z']\n"
                "Dictionary: {'quiz', 'apple'}\n"
                "GUIDANCE: When NO words in the dictionary can be formed from the rack "
                "(Counter subset relationship fails for all words), the function MUST "
                "return None. This is the explicit absence signal — not empty string, "
                "not empty tuple, not exception. None means 'no solution exists.'"
            ),
        )

    def test_post_triple_7_empty_rack_returns_none(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-7 — empty rack -> None
        - Category: boundary (zero tiles)
        - Adversarial: Implementation-blind
        """
        result = find_highest_scoring_word_with_triple([], {"quiz", "a", "the"})

        self.assertIsNone(
            result,
            (
                "POST-TRIPLE-7 violation: empty rack must return None\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-7\n"
                "EXPECTED: None (no tiles means no words can be formed)\n"
                f"ACTUAL: {result}\n"
                "GUIDANCE: When the rack is an empty list, no letters are available, "
                "so no words can be formed (even empty string is not in standard "
                "dictionaries per POST-DICT-2). Function MUST return None. This is "
                "a degenerate case that simplifies caller logic (consistent absence signal)."
            ),
        )

    def test_post_triple_8_word_is_lowercase(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-8 — word is lowercase string
        - Category: positive (format consistency)
        - Adversarial: Implementation-blind
        """
        result = find_highest_scoring_word_with_triple(
            ["Q", "U", "I", "Z"], {"quiz"}
        )

        self.assertTrue(
            result[0].islower(),
            (
                "POST-TRIPLE-8 violation: returned word must be lowercase\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-8\n"
                f"EXPECTED: result[0] is lowercase (matching dictionary format)\n"
                f"ACTUAL: result[0] == '{result[0]}'\n"
                "GUIDANCE: The returned word MUST be a lowercase string to match "
                "dictionary format (per POST-DICT-2, dictionary words are lowercase "
                "alphabetic). Rack tiles are uppercase (convention), but return value "
                "MUST be lowercase for consistency. This simplifies caller usage (no "
                "case normalization needed)."
            ),
        )

        self.assertTrue(
            result[0].isalpha(),
            (
                "POST-TRIPLE-8 violation: returned word must be alphabetic\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-8\n"
                f"EXPECTED: result[0] contains only letters (a-z)\n"
                f"ACTUAL: result[0] == '{result[0]}'\n"
                "GUIDANCE: The returned word MUST contain only alphabetic characters "
                "(a-z), matching dictionary format. No digits, whitespace, or special "
                "characters are allowed in Scrabble words."
            ),
        )

    def test_post_triple_9_word_length_lte_rack_length(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-9 — word length <= rack length
        - Category: positive (length constraint)
        - Adversarial: Implementation-blind
        """
        rack = ["Q", "U", "I", "Z"]
        result = find_highest_scoring_word_with_triple(rack, {"quiz", "qi"})

        self.assertLessEqual(
            len(result[0]),
            len(rack),
            (
                "POST-TRIPLE-9 violation: word length exceeds rack length\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-9\n"
                f"EXPECTED: len(result[0]) <= len(rack) == {len(rack)}\n"
                f"ACTUAL: len('{result[0]}') == {len(result[0])}\n"
                f"Rack: {rack}\n"
                "GUIDANCE: Cannot form a word longer than the number of tiles available. "
                "This is derived from POST-TRIPLE-3 (Counter subset) — if word uses only "
                "rack letters respecting counts, then word length cannot exceed rack length. "
                "Stated explicitly for test traceability."
            ),
        )

    def test_post_triple_10_ties_broken_arbitrarily(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-10 — ties broken arbitrarily
        - Category: positive (high-entropy resolution)
        - Adversarial: Implementation-blind
        """
        # "qi": Q(10)+I(1)=11 base, triple Q → 11+2*10=31
        # "za": Z(10)+A(1)=11 base, triple Z → 11+2*10=31
        # Both tie at tripled score 31. Either is acceptable.
        dictionary = {"qi", "za"}
        result = find_highest_scoring_word_with_triple(
            ["Q", "I", "Z", "A"], dictionary
        )

        self.assertIn(
            result[0],
            {"qi", "za"},
            (
                "POST-TRIPLE-10 violation: must return one of the tied words\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-10\n"
                "EXPECTED: result[0] in {'qi', 'za'} (both tie at tripled score 31)\n"
                f"ACTUAL: result[0] == '{result[0]}'\n"
                "GUIDANCE: When multiple words tie for maximum tripled score, ANY one "
                "of them is a valid return value. Tie-breaking is arbitrary (High-Entropy "
                "Resolution per contract). This is NOT a randomness requirement — returning "
                "the same tied word consistently is acceptable. The contract only requires "
                "that the returned word has the maximum tripled score (POST-TRIPLE-5)."
            ),
        )

        self.assertEqual(
            result[1],
            31,
            (
                "POST-TRIPLE-10 violation: tied words must have correct tripled score\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-10\n"
                "EXPECTED: result[1] == 31 (tripled score for both 'qi' and 'za')\n"
                f"ACTUAL: result[1] == {result[1]}\n"
                "GUIDANCE: Even with arbitrary tie-breaking, the returned score MUST "
                "be correct per POST-TRIPLE-4. Both 'qi' and 'za' have tripled score 31."
            ),
        )

    def test_post_triple_11_tripled_score_gte_base_score(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-11 — tripled score >= base score
        - Category: positive (score sanity check)
        - Adversarial: Implementation-blind
        """
        result = find_highest_scoring_word_with_triple(
            ["Q", "U", "I", "Z"], {"quiz"}
        )

        base_score = score_word(result[0])
        tripled_score = result[1]

        self.assertGreaterEqual(
            tripled_score,
            base_score,
            (
                "POST-TRIPLE-11 violation: tripled score less than base score\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-11\n"
                f"Word: '{result[0]}'\n"
                f"EXPECTED: tripled_score >= score_word('{result[0]}') == {base_score}\n"
                f"ACTUAL: tripled_score == {tripled_score}\n"
                "GUIDANCE: Tripling can only ADD to the score (adds 2 * positive value). "
                "The tripled score MUST be strictly greater than or equal to the base score. "
                "If tripled < base, the triple bonus was not applied or was computed "
                "incorrectly. This is a sanity check that ensures the scoring modification "
                "is beneficial (or at least non-negative)."
            ),
        )

    def test_post_triple_12_single_letter_word_tripled_score(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-12 — single-letter word: tripled score == 3 * LETTER_POINTS
        - Category: boundary (single-letter edge case)
        - Adversarial: Implementation-blind
        """
        # "a": A=1 → base=1, triple A → 1+2*1=3 (or directly 3*1=3)
        result = find_highest_scoring_word_with_triple(["A"], {"a"})

        expected_tripled_score = 3 * LETTER_POINTS["a"]  # 3 * 1 = 3

        self.assertEqual(
            result,
            ("a", expected_tripled_score),
            (
                "POST-TRIPLE-12 violation: single-letter tripled score incorrect\n"
                "Contract: find_highest_scoring_word_with_triple() POST-TRIPLE-12\n"
                f"EXPECTED: ('a', 3 * LETTER_POINTS['a']) == ('a', {expected_tripled_score})\n"
                f"ACTUAL: {result}\n"
                "GUIDANCE: For a single-letter word, tripling that letter means the score "
                "is 3 * LETTER_POINTS[letter]. This is a specialization of POST-TRIPLE-4 "
                "(score_word('a') + 2*max(LETTER_POINTS['a']) = 1 + 2*1 = 3). Single-letter "
                "words are edge cases that exercise the tripling formula at minimum word length."
            ),
        )

    # =========================================================================
    # INVARIANT TESTS (Side Effect Prevention)
    # =========================================================================

    def test_inv_triple_1_rack_not_modified(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: INV-TRIPLE-1 — rack not modified
        - Category: invariant (input preservation)
        - Adversarial: Implementation-blind
        """
        rack = ["Q", "U", "I", "Z"]
        rack_original = rack.copy()

        find_highest_scoring_word_with_triple(rack, {"quiz"})

        self.assertEqual(
            rack,
            rack_original,
            (
                "INV-TRIPLE-1 violation: rack was modified by function call\n"
                "Contract: find_highest_scoring_word_with_triple() INV-TRIPLE-1\n"
                f"EXPECTED: rack unchanged == {rack_original}\n"
                f"ACTUAL: rack after call == {rack}\n"
                "GUIDANCE: The rack parameter is input data and MUST NOT be modified. "
                "This is a read-only operation — word finding is a query, not a mutation. "
                "Callers expect the rack to remain unchanged after the call (same contents, "
                "same order). If the function needs to manipulate rack data, it MUST work "
                "on a copy, not the original."
            ),
        )

    def test_inv_triple_2_dictionary_not_modified(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: INV-TRIPLE-2 — dictionary not modified
        - Category: invariant (input preservation)
        - Adversarial: Implementation-blind
        """
        dictionary = {"quiz", "qi", "ax"}
        dictionary_original = dictionary.copy()

        find_highest_scoring_word_with_triple(["Q", "U", "I", "Z"], dictionary)

        self.assertEqual(
            dictionary,
            dictionary_original,
            (
                "INV-TRIPLE-2 violation: dictionary was modified by function call\n"
                "Contract: find_highest_scoring_word_with_triple() INV-TRIPLE-2\n"
                f"EXPECTED: dictionary unchanged == {dictionary_original}\n"
                f"ACTUAL: dictionary after call == {dictionary}\n"
                "GUIDANCE: The dictionary is an immutable shared resource (INV-07). "
                "It MUST NOT be modified by word finding operations. Dictionaries are "
                "typically loaded once and reused across many calls. Mutating the dictionary "
                "would corrupt the word list for all subsequent operations."
            ),
        )

    def test_inv_triple_3_letter_points_not_modified(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: INV-TRIPLE-3 — LETTER_POINTS not modified
        - Category: invariant (global constant preservation)
        - Adversarial: Implementation-blind
        """
        # Snapshot LETTER_POINTS before call
        letter_points_snapshot = LETTER_POINTS.copy()

        find_highest_scoring_word_with_triple(["Q", "U", "I", "Z"], {"quiz"})

        self.assertEqual(
            LETTER_POINTS,
            letter_points_snapshot,
            (
                "INV-TRIPLE-3 violation: LETTER_POINTS was modified by function call\n"
                "Contract: find_highest_scoring_word_with_triple() INV-TRIPLE-3\n"
                f"EXPECTED: LETTER_POINTS unchanged == {letter_points_snapshot}\n"
                f"ACTUAL: LETTER_POINTS after call == {LETTER_POINTS}\n"
                "GUIDANCE: LETTER_POINTS is a global scoring constant (INV-01, CONST-1). "
                "It MUST NOT be modified at runtime by any function. All scoring operations "
                "MUST read from LETTER_POINTS without mutating it. Modifying LETTER_POINTS "
                "would corrupt scoring rules for the entire program."
            ),
        )

    # =========================================================================
    # INTEGRATION TESTS (Real Dictionary)
    # =========================================================================

    def test_integration_real_dictionary_quiz(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-1 through POST-TRIPLE-11 (integration with real data)
        - Category: integration (real dictionary)
        - Adversarial: Implementation-blind
        """
        # Load real dictionary
        dictionary_path = os.path.join(os.path.dirname(__file__), "..", "dictionary.txt")
        with open(dictionary_path, "r") as f:
            dictionary = {line.strip().lower() for line in f if line.strip()}

        # Rack: Q, U, I, Z
        # "quiz" in dictionary: base=22, tripled=42
        # "qi" in dictionary: base=11, tripled=31
        # Expect "quiz" (higher tripled score)
        rack = ["Q", "U", "I", "Z"]
        result = find_highest_scoring_word_with_triple(rack, dictionary)

        self.assertIsNotNone(
            result,
            "Integration test: 'quiz' should be formable from rack and in dictionary"
        )

        self.assertIn(
            result[0],
            dictionary,
            "Integration test: returned word must be in real dictionary"
        )

        # Verify formability
        rack_counter = Counter(t.lower() for t in rack)
        word_counter = Counter(result[0])
        for letter, count in word_counter.items():
            self.assertLessEqual(
                count,
                rack_counter[letter],
                f"Integration test: word '{result[0]}' not formable from rack {rack}"
            )

        # Verify score formula
        base_score = score_word(result[0])
        max_letter_value = max(LETTER_POINTS[l] for l in result[0])
        expected_tripled_score = base_score + 2 * max_letter_value
        self.assertEqual(
            result[1],
            expected_tripled_score,
            "Integration test: tripled score must match formula"
        )

    def test_integration_real_dictionary_empty_rack(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-7 (integration with real dictionary)
        - Category: integration (boundary case)
        - Adversarial: Implementation-blind
        """
        dictionary_path = os.path.join(os.path.dirname(__file__), "..", "dictionary.txt")
        with open(dictionary_path, "r") as f:
            dictionary = {line.strip().lower() for line in f if line.strip()}

        result = find_highest_scoring_word_with_triple([], dictionary)

        self.assertIsNone(
            result,
            "Integration test: empty rack must return None even with real dictionary"
        )

    def test_integration_real_dictionary_high_value_letters(self):
        """
        CONTRACT TRACEABILITY:
        - Enforces: POST-TRIPLE-5 (OPTIMALITY with high-value letters)
        - Category: integration (scoring optimization)
        - Adversarial: Implementation-blind
        """
        dictionary_path = os.path.join(os.path.dirname(__file__), "..", "dictionary.txt")
        with open(dictionary_path, "r") as f:
            dictionary = {line.strip().lower() for line in f if line.strip()}

        # Rack with high-value letters: Q, U, I, Z, A, X
        # Should favor words with Q or Z (10 points) for tripling
        rack = ["Q", "U", "I", "Z", "A", "X"]
        result = find_highest_scoring_word_with_triple(rack, dictionary)

        self.assertIsNotNone(
            result,
            "Integration test: at least one word should be formable from high-value rack"
        )

        # Verify optimality: compute tripled scores for all formable words
        rack_counter = Counter(t.lower() for t in rack)
        formable_words = [
            word for word in dictionary
            if Counter(word) <= rack_counter
        ]

        self.assertGreater(
            len(formable_words),
            0,
            "Integration test: at least one word should be formable from rack"
        )

        tripled_scores = {
            word: score_word(word) + 2 * max(LETTER_POINTS[l] for l in word)
            for word in formable_words
        }
        max_tripled_score = max(tripled_scores.values())

        self.assertEqual(
            result[1],
            max_tripled_score,
            (
                f"Integration test: OPTIMALITY violation\n"
                f"EXPECTED: max tripled score = {max_tripled_score}\n"
                f"ACTUAL: result[1] = {result[1]}\n"
                f"Word returned: '{result[0]}'\n"
                f"Sample of formable words and tripled scores: "
                f"{dict(sorted(tripled_scores.items(), key=lambda x: x[1], reverse=True)[:5])}"
            )
        )


if __name__ == "__main__":
    unittest.main()
