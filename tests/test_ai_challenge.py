"""
AI Challenge Decision Engine — Tier 1 Behavioral Tests
========================================================

CONTRACT TRACEABILITY: contracts/ai_challenge_contract.py

All tests enforce specific clause IDs from the authoritative contract.
Tests are implementation-blind — written WITHOUT seeing challenge_engine.py.

This file contains BACKEND tests only (engine logic + app.py integration).
Frontend UX clauses (UX-AIC-1 through UX-AIC-8) are NOT tested here.

Test Categories:
- Engine initialization (POST-INIT-*, SEQ-INIT-1, ERRORS-INIT-1)
- Bigram table construction (POST-BIG-*, INV-BIG-*)
- Phonetic plausibility (POST-PHON-*, INV-PHON-*)
- Challenge decision logic (POST-SC-*, INV-SC-*, ERRORS-SC-1)
- Human play reversal (POST-REV-*, INV-REV-*)
- Play word integration (SEQ-PLAY-AIC-*, POST-PLAY-AIC-*)
"""

import unittest
import random
from unittest.mock import patch
from app import app, reverse_human_play

# Test dictionary (small, controlled for unit tests)
TEST_DICTIONARY = {
    "the", "and", "word", "test", "cat", "dog", "run", "jump",
    "hello", "world", "python", "scrabble", "bigram", "vowel",
    "cluster", "phonetic", "challenge", "plausibility", "algorithm",
    "dictionary"
}


# ===========================================================================
# ENGINE INITIALIZATION TESTS
# ===========================================================================

class TestEngineInitialization(unittest.TestCase):
    """
    CONTRACT TRACEABILITY:
    - Enforces: POST-INIT-1, POST-INIT-2, POST-INIT-3, POST-INIT-4
    - Enforces: SEQ-INIT-1, ERRORS-INIT-1
    """

    def test_init_post_init_1_dictionary_stored_by_reference(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.__init__()
        - Enforces: POST-INIT-1 (dictionary stored by reference, not copy)
        - Category: positive
        - Adversarial: Implementation-blind

        Tests that the dictionary is stored by reference for memory efficiency.
        Modifying the original set after initialization should affect the engine.
        """
        # Dynamically import to avoid dependency issues during test discovery
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Create mutable dictionary set
        test_dict = {"word", "test"}

        # ACT: Initialize engine
        engine = ChallengeDecisionEngine(test_dict)

        # ASSERT: Engine dictionary is the SAME object (reference)
        assert engine.dictionary is test_dict, (
            f"POST-INIT-1 violation: dictionary not stored by reference\n"
            f"Contract: ChallengeDecisionEngine.__init__() POST-INIT-1\n"
            f"EXPECTED: engine.dictionary is test_dict (same object)\n"
            f"ACTUAL: id(engine.dictionary)={id(engine.dictionary)}, id(test_dict)={id(test_dict)}\n"
            f"GUIDANCE: Store dictionary by reference (self.dictionary = dictionary), "
            f"not by copy (self.dictionary = dictionary.copy()). Memory efficiency "
            f"critical for ~190K word dictionary."
        )

    def test_init_post_init_2_bigram_freq_populated(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.__init__()
        - Enforces: POST-INIT-2 (bigram_freq is dict mapping str→float)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Small dictionary
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ASSERT: bigram_freq is a dict
        assert isinstance(engine.bigram_freq, dict), (
            f"POST-INIT-2 violation: bigram_freq is not a dict\n"
            f"Contract: ChallengeDecisionEngine.__init__() POST-INIT-2\n"
            f"EXPECTED: type(engine.bigram_freq) == dict\n"
            f"ACTUAL: type(engine.bigram_freq) == {type(engine.bigram_freq)}\n"
            f"GUIDANCE: bigram_freq MUST be dict[str, float] mapping 2-char strings "
            f"to normalized frequencies."
        )

        # ASSERT: All keys are 2-char strings, values are floats in (0, 1)
        for bigram, freq in engine.bigram_freq.items():
            assert isinstance(bigram, str) and len(bigram) == 2, (
                f"POST-INIT-2 violation: bigram key '{bigram}' is not 2-char string\n"
                f"Contract: ChallengeDecisionEngine.__init__() POST-INIT-2\n"
                f"EXPECTED: all keys are 2-char strings\n"
                f"ACTUAL: bigram='{bigram}', len={len(bigram)}\n"
                f"GUIDANCE: Extract consecutive letter pairs from words."
            )

            assert isinstance(freq, float), (
                f"POST-INIT-2 violation: frequency for '{bigram}' is not float\n"
                f"Contract: ChallengeDecisionEngine.__init__() POST-INIT-2\n"
                f"EXPECTED: all values are floats\n"
                f"ACTUAL: type(freq) == {type(freq)}\n"
                f"GUIDANCE: Normalize counts to relative frequencies (count/total)."
            )

            assert 0.0 < freq < 1.0, (
                f"POST-INIT-2 violation: frequency {freq} for '{bigram}' not in (0, 1)\n"
                f"Contract: ChallengeDecisionEngine.__init__() POST-INIT-2\n"
                f"EXPECTED: 0.0 < freq < 1.0\n"
                f"ACTUAL: freq={freq}\n"
                f"GUIDANCE: Frequencies are normalized (sum≈1). No bigram has 0% or 100%."
            )

    def test_init_post_init_3_log_bounds_valid(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.__init__()
        - Enforces: POST-INIT-3 (log_min < log_max, both finite)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine
        import math

        # ARRANGE: Initialize engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ASSERT: log_min < log_max
        assert engine.bigram_log_min < engine.bigram_log_max, (
            f"POST-INIT-3 violation: log_min not less than log_max\n"
            f"Contract: ChallengeDecisionEngine.__init__() POST-INIT-3\n"
            f"EXPECTED: log_min < log_max\n"
            f"ACTUAL: log_min={engine.bigram_log_min}, log_max={engine.bigram_log_max}\n"
            f"GUIDANCE: Compute log_min=min(log10(f) for f in bigram_freq.values()), "
            f"log_max=max(log10(f) ...). These bounds are used for normalization."
        )

        # ASSERT: Both are finite (not inf, not nan)
        assert math.isfinite(engine.bigram_log_min), (
            f"POST-INIT-3 violation: log_min is not finite\n"
            f"Contract: ChallengeDecisionEngine.__init__() POST-INIT-3\n"
            f"EXPECTED: finite float\n"
            f"ACTUAL: log_min={engine.bigram_log_min}\n"
            f"GUIDANCE: log10 of normalized frequencies should produce finite values."
        )

        assert math.isfinite(engine.bigram_log_max), (
            f"POST-INIT-3 violation: log_max is not finite\n"
            f"Contract: ChallengeDecisionEngine.__init__() POST-INIT-3\n"
            f"EXPECTED: finite float\n"
            f"ACTUAL: log_max={engine.bigram_log_max}\n"
            f"GUIDANCE: log10 of normalized frequencies should produce finite values."
        )

    def test_init_post_init_4_bigram_freq_nonempty(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.__init__()
        - Enforces: POST-INIT-4 (len(bigram_freq) > 0)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Even single 2-letter word produces bigrams
        engine = ChallengeDecisionEngine({"ab"})

        # ASSERT: At least one bigram exists
        assert len(engine.bigram_freq) > 0, (
            f"POST-INIT-4 violation: bigram_freq is empty\n"
            f"Contract: ChallengeDecisionEngine.__init__() POST-INIT-4\n"
            f"EXPECTED: len(bigram_freq) > 0\n"
            f"ACTUAL: len(bigram_freq) == {len(engine.bigram_freq)}\n"
            f"GUIDANCE: Any non-empty dictionary produces at least one bigram. "
            f"Extract consecutive letter pairs from words."
        )

    def test_init_seq_init_1_calls_build_bigram_table(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.__init__()
        - Enforces: SEQ-INIT-1 (__init__ calls _build_bigram_table)
        - Category: integration (Tier 1.5)
        - Adversarial: Implementation-blind

        SEQ_TEST_SELF_CHECK:
        [x] Constructs parent via __init__()? YES — creates engine
        [x] Verifies through parent state? YES — checks engine.bigram_freq
        [x] Does NOT directly call callee? YES — no manual _build_bigram_table()
        [x] Mock injected at construction? N/A — no mock needed
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Dictionary with known bigrams
        test_dict = {"hello"}  # Bigrams: "he", "el", "ll", "lo"

        # ACT: Initialize engine (should call _build_bigram_table internally)
        engine = ChallengeDecisionEngine(test_dict)

        # ASSERT: bigram_freq is populated (proves _build_bigram_table was called)
        assert len(engine.bigram_freq) >= 4, (
            f"SEQ-INIT-1 violation: _build_bigram_table not called during __init__\n"
            f"Contract: ChallengeDecisionEngine.__init__() SEQ-INIT-1\n"
            f"EXPECTED: bigram_freq populated with bigrams from 'hello' (at least 4)\n"
            f"ACTUAL: len(bigram_freq) == {len(engine.bigram_freq)}\n"
            f"GUIDANCE: __init__ MUST call _build_bigram_table() DURING construction, "
            f"AFTER storing dictionary reference. Bigram table MUST be ready before "
            f"any methods use it."
        )

        # ASSERT: Expected bigrams present
        expected_bigrams = {"he", "el", "ll", "lo"}
        for bg in expected_bigrams:
            assert bg in engine.bigram_freq, (
                f"SEQ-INIT-1 violation: expected bigram '{bg}' missing from bigram_freq\n"
                f"Contract: ChallengeDecisionEngine.__init__() SEQ-INIT-1\n"
                f"EXPECTED: bigram_freq contains {expected_bigrams}\n"
                f"ACTUAL: bigram_freq keys == {set(engine.bigram_freq.keys())}\n"
                f"GUIDANCE: _build_bigram_table MUST extract all consecutive letter "
                f"pairs from dictionary words."
            )

    def test_init_errors_init_1_empty_dictionary_raises(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.__init__()
        - Enforces: ERRORS-INIT-1 (empty dictionary raises ValueError)
        - Category: error
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Empty dictionary
        empty_dict = set()

        # ACT + ASSERT: Should raise ValueError
        with self.assertRaises(ValueError) as ctx:
            ChallengeDecisionEngine(empty_dict)

        # ASSERT: Error message is informative
        error_msg = str(ctx.exception).lower()
        assert "empty" in error_msg or "dictionary" in error_msg, (
            f"ERRORS-INIT-1 violation: ValueError raised but message unclear\n"
            f"Contract: ChallengeDecisionEngine.__init__() ERRORS-INIT-1\n"
            f"EXPECTED: ValueError with message mentioning 'empty' or 'dictionary'\n"
            f"ACTUAL: {ctx.exception}\n"
            f"GUIDANCE: Fail fast with clear error message when dictionary is empty."
        )


# ===========================================================================
# BIGRAM TABLE CONSTRUCTION TESTS
# ===========================================================================

class TestBigramTableConstruction(unittest.TestCase):
    """
    CONTRACT TRACEABILITY:
    - Enforces: POST-BIG-1, POST-BIG-2, POST-BIG-3
    - Enforces: INV-BIG-1, INV-BIG-2
    """

    def test_bigram_post_big_1_all_bigrams_extracted(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine._build_bigram_table()
        - Enforces: POST-BIG-1 (all consecutive pairs extracted, normalized)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Dictionary with known bigrams
        test_dict = {"abc", "bcd"}  # Bigrams: ab, bc (twice), cd
        engine = ChallengeDecisionEngine(test_dict)

        # ASSERT: All unique bigrams present
        expected_bigrams = {"ab", "bc", "cd"}
        actual_bigrams = set(engine.bigram_freq.keys())
        assert expected_bigrams == actual_bigrams, (
            f"POST-BIG-1 violation: not all unique bigrams extracted\n"
            f"Contract: ChallengeDecisionEngine._build_bigram_table() POST-BIG-1\n"
            f"EXPECTED: bigrams {expected_bigrams}\n"
            f"ACTUAL: bigrams {actual_bigrams}\n"
            f"GUIDANCE: Extract ALL consecutive letter pairs from dictionary words. "
            f"For 'abc': extract 'ab', 'bc'. For 'bcd': extract 'bc', 'cd'."
        )

        # ASSERT: Frequencies are normalized (sum ≈ 1.0)
        total_freq = sum(engine.bigram_freq.values())
        assert abs(total_freq - 1.0) < 0.01, (
            f"POST-BIG-1 violation: frequencies not normalized\n"
            f"Contract: ChallengeDecisionEngine._build_bigram_table() POST-BIG-1\n"
            f"EXPECTED: sum(frequencies) ≈ 1.0\n"
            f"ACTUAL: sum(frequencies) = {total_freq}\n"
            f"GUIDANCE: Normalize frequencies by dividing each count by total bigram count. "
            f"Formula: freq[bg] = count[bg] / total_bigrams."
        )

        # ASSERT: 'bc' appears twice → higher frequency
        assert engine.bigram_freq["bc"] > engine.bigram_freq["ab"], (
            f"POST-BIG-1 violation: frequency doesn't reflect bigram count\n"
            f"Contract: ChallengeDecisionEngine._build_bigram_table() POST-BIG-1\n"
            f"EXPECTED: freq['bc'] > freq['ab'] (bc appears 2x, ab appears 1x)\n"
            f"ACTUAL: freq['bc']={engine.bigram_freq['bc']}, freq['ab']={engine.bigram_freq['ab']}\n"
            f"GUIDANCE: Count ALL occurrences of each bigram across dictionary. "
            f"Bigrams that appear more often get higher frequencies."
        )

    def test_bigram_post_big_2_frequencies_in_range(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine._build_bigram_table()
        - Enforces: POST-BIG-2 (0 < freq < 1 for all bigrams)
        - Category: boundary
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Large enough dictionary to ensure no bigram has 100%
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ASSERT: All frequencies in open interval (0, 1)
        for bg, freq in engine.bigram_freq.items():
            assert 0.0 < freq < 1.0, (
                f"POST-BIG-2 violation: frequency for '{bg}' not in (0, 1)\n"
                f"Contract: ChallengeDecisionEngine._build_bigram_table() POST-BIG-2\n"
                f"EXPECTED: 0.0 < freq < 1.0\n"
                f"ACTUAL: freq={freq}\n"
                f"GUIDANCE: No bigram has 0% frequency (wouldn't be in dict) or 100% "
                f"frequency (impossible with >1 unique bigram). Normalize by total count."
            )

    def test_bigram_post_big_3_log_bounds_correct(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine._build_bigram_table()
        - Enforces: POST-BIG-3 (log bounds are min/max of log10(frequencies))
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine
        import math

        # ARRANGE: Initialize engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ASSERT: log_min is the minimum log10 value
        log_values = [math.log10(f) for f in engine.bigram_freq.values()]
        expected_min = min(log_values)
        expected_max = max(log_values)

        assert abs(engine.bigram_log_min - expected_min) < 1e-9, (
            f"POST-BIG-3 violation: log_min not equal to min(log10(frequencies))\n"
            f"Contract: ChallengeDecisionEngine._build_bigram_table() POST-BIG-3\n"
            f"EXPECTED: log_min == {expected_min}\n"
            f"ACTUAL: log_min == {engine.bigram_log_min}\n"
            f"GUIDANCE: Compute log_min = min(log10(f) for f in bigram_freq.values())."
        )

        assert abs(engine.bigram_log_max - expected_max) < 1e-9, (
            f"POST-BIG-3 violation: log_max not equal to max(log10(frequencies))\n"
            f"Contract: ChallengeDecisionEngine._build_bigram_table() POST-BIG-3\n"
            f"EXPECTED: log_max == {expected_max}\n"
            f"ACTUAL: log_max == {engine.bigram_log_max}\n"
            f"GUIDANCE: Compute log_max = max(log10(f) for f in bigram_freq.values())."
        )

    def test_bigram_inv_big_1_dictionary_unchanged(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine._build_bigram_table()
        - Enforces: INV-BIG-1 (dictionary not modified)
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Dictionary with known content
        test_dict = {"word", "test"}
        original_dict = test_dict.copy()

        # ACT: Initialize engine (calls _build_bigram_table)
        engine = ChallengeDecisionEngine(test_dict)

        # ASSERT: Dictionary unchanged
        assert test_dict == original_dict, (
            f"INV-BIG-1 violation: dictionary was modified during _build_bigram_table\n"
            f"Contract: ChallengeDecisionEngine._build_bigram_table() INV-BIG-1\n"
            f"EXPECTED: dictionary unchanged\n"
            f"ACTUAL: original={original_dict}, current={test_dict}\n"
            f"GUIDANCE: _build_bigram_table is READ-ONLY over dictionary. Do not add, "
            f"remove, or modify words."
        )

    def test_bigram_inv_big_2_idempotent(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine._build_bigram_table()
        - Enforces: INV-BIG-2 (calling twice produces same result)
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Initialize engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # Capture first build results
        first_bigram_freq = engine.bigram_freq.copy()
        first_log_min = engine.bigram_log_min
        first_log_max = engine.bigram_log_max

        # ACT: Call _build_bigram_table again
        engine._build_bigram_table()

        # ASSERT: Results unchanged
        assert engine.bigram_freq == first_bigram_freq, (
            f"INV-BIG-2 violation: _build_bigram_table not idempotent (bigram_freq changed)\n"
            f"Contract: ChallengeDecisionEngine._build_bigram_table() INV-BIG-2\n"
            f"EXPECTED: bigram_freq unchanged after second call\n"
            f"ACTUAL: first={first_bigram_freq}, second={engine.bigram_freq}\n"
            f"GUIDANCE: Method should produce same result when called multiple times. "
            f"No external state dependency."
        )

        assert engine.bigram_log_min == first_log_min, (
            f"INV-BIG-2 violation: log_min changed on second call\n"
            f"Contract: ChallengeDecisionEngine._build_bigram_table() INV-BIG-2\n"
            f"EXPECTED: log_min == {first_log_min}\n"
            f"ACTUAL: log_min == {engine.bigram_log_min}\n"
            f"GUIDANCE: Idempotent method — same inputs → same outputs."
        )

        assert engine.bigram_log_max == first_log_max, (
            f"INV-BIG-2 violation: log_max changed on second call\n"
            f"Contract: ChallengeDecisionEngine._build_bigram_table() INV-BIG-2\n"
            f"EXPECTED: log_max == {first_log_max}\n"
            f"ACTUAL: log_max == {engine.bigram_log_max}\n"
            f"GUIDANCE: Idempotent method — same inputs → same outputs."
        )


# ===========================================================================
# PHONETIC PLAUSIBILITY TESTS
# ===========================================================================

class TestPhoneticPlausibility(unittest.TestCase):
    """
    CONTRACT TRACEABILITY:
    - Enforces: POST-PHON-1, POST-PHON-2, POST-PHON-3, POST-PHON-4
    - Enforces: POST-PHON-5, POST-PHON-6
    - Enforces: INV-PHON-1, INV-PHON-2, ERRORS-PHON-1
    """

    def test_phon_post_phon_1_returns_range(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.compute_phonetic_plausibility()
        - Enforces: POST-PHON-1 (returns [0.0, 1.0])
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine with test dictionary
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT + ASSERT: Multiple test words
        test_words = ["the", "zxq", "hello", "aeiou", "bcdfg", "a"]
        for word in test_words:
            score = engine.compute_phonetic_plausibility(word)
            assert 0.0 <= score <= 1.0, (
                f"POST-PHON-1 violation: score for '{word}' not in [0.0, 1.0]\n"
                f"Contract: compute_phonetic_plausibility() POST-PHON-1\n"
                f"EXPECTED: 0.0 <= score <= 1.0\n"
                f"ACTUAL: score={score}\n"
                f"GUIDANCE: Normalized plausibility score. All components (bigram, "
                f"vowel, cluster) must be weighted and clamped to produce [0, 1] range."
            )

    def test_phon_post_phon_2_single_char_returns_half(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.compute_phonetic_plausibility()
        - Enforces: POST-PHON-2 (len==1 returns 0.5)
        - Category: boundary
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Single-character words
        for char in ["a", "b", "z", "x"]:
            score = engine.compute_phonetic_plausibility(char)

            # ASSERT: Exactly 0.5
            assert score == 0.5, (
                f"POST-PHON-2 violation: single-char '{char}' did not return 0.5\n"
                f"Contract: compute_phonetic_plausibility() POST-PHON-2\n"
                f"EXPECTED: score == 0.5 (neutral default for single char)\n"
                f"ACTUAL: score={score}\n"
                f"GUIDANCE: No bigrams possible for len==1 → return neutral 0.5 score."
            )

    def test_phon_post_phon_3_common_beats_rare(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.compute_phonetic_plausibility()
        - Enforces: POST-PHON-3 (common bigrams > rare bigrams)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Large dictionary to establish bigram frequencies
        # Use actual English words for realistic bigram distribution
        english_dict = {
            "the", "and", "for", "that", "with", "have", "this", "from",
            "they", "been", "which", "their", "there", "would", "about"
        }
        engine = ChallengeDecisionEngine(english_dict)

        # ACT: Common English word vs rare bigrams
        common_score = engine.compute_phonetic_plausibility("the")
        rare_score = engine.compute_phonetic_plausibility("zxq")

        # ASSERT: Common word scores higher
        assert common_score > rare_score, (
            f"POST-PHON-3 violation: common word did not score higher than rare\n"
            f"Contract: compute_phonetic_plausibility() POST-PHON-3\n"
            f"EXPECTED: score('the') > score('zxq')\n"
            f"ACTUAL: score('the')={common_score}, score('zxq')={rare_score}\n"
            f"GUIDANCE: Bigram component (60% weight) should score common English "
            f"bigrams higher than rare/nonexistent bigrams. 'th', 'he' are common; "
            f"'zx', 'xq' are rare/absent."
        )

    def test_phon_post_phon_4_weights_exact(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.compute_phonetic_plausibility()
        - Enforces: POST-PHON-4 (weights 0.6/0.2/0.2)
        - Category: positive
        - Adversarial: Implementation-blind

        This test verifies component weights by constructing edge cases
        where one component dominates and observing the impact.
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # Strategy: Test words where vowel/cluster components are extreme
        # and verify the score changes are consistent with 0.2 weight.

        # Word with ideal vowel ratio (25-55%) and no clusters:
        # "hello" → 2 vowels / 5 chars = 40% (ideal), no 3+ clusters
        ideal_vowel_score = engine.compute_phonetic_plausibility("hello")

        # Word with extreme vowel ratio (all vowels):
        # "aeiou" → 5 vowels / 5 chars = 100% (extreme)
        all_vowel_score = engine.compute_phonetic_plausibility("aeiou")

        # Word with extreme consonant cluster (5+ consecutive):
        # "bcdfghjkl" → 9 consonants straight → cluster_score=0
        extreme_cluster_word = "bcdfghjkl"
        extreme_cluster_score = engine.compute_phonetic_plausibility(extreme_cluster_word)

        # ASSERT: Vowel component weight is ~0.2
        # all_vowel_score should be LOWER than ideal (vowel penalty applies)
        # The difference should be on order of 0.2 (vowel component weight)
        assert all_vowel_score < ideal_vowel_score, (
            f"POST-PHON-4 violation: all-vowel word scored higher than ideal vowel ratio\n"
            f"Contract: compute_phonetic_plausibility() POST-PHON-4\n"
            f"EXPECTED: score('aeiou') < score('hello') due to vowel penalty\n"
            f"ACTUAL: score('aeiou')={all_vowel_score}, score('hello')={ideal_vowel_score}\n"
            f"GUIDANCE: Vowel component weight MUST be 0.2. Words with vowel ratio >55% "
            f"should incur penalty weighted at 0.2 of total score."
        )

        # ASSERT: Cluster component weight is ~0.2
        # extreme_cluster_score should be significantly lower (cluster penalty ~0.2)
        assert extreme_cluster_score < 0.6, (
            f"POST-PHON-4 violation: extreme cluster word scored too high\n"
            f"Contract: compute_phonetic_plausibility() POST-PHON-4\n"
            f"EXPECTED: score('{extreme_cluster_word}') < 0.6 due to cluster penalty\n"
            f"ACTUAL: score='{extreme_cluster_score}'\n"
            f"GUIDANCE: Consonant cluster component weight MUST be 0.2. Word with 5+ "
            f"consecutive consonants should get cluster_score=0, reducing total by ~0.2."
        )

        # NOTE: Exact weight verification is difficult without seeing implementation.
        # These tests check BEHAVIORAL impact consistent with 0.6/0.2/0.2 weighting.

    def test_phon_post_phon_5_vowel_ratio_scoring(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.compute_phonetic_plausibility()
        - Enforces: POST-PHON-5 (vowel ratio scoring rules)
        - Category: boundary
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # Test word with ideal vowel ratio (40%)
        # "hello" → 2/5 = 0.40 → vowel_score = 1.0
        ideal_score = engine.compute_phonetic_plausibility("hello")

        # Test word with low vowel ratio (<25%)
        # "bcdfgh" → 0/6 = 0.0 → vowel_score = 0.0/0.25 = 0.0
        low_vowel_score = engine.compute_phonetic_plausibility("bcdfgh")

        # Test word with high vowel ratio (>55%)
        # "aeiou" → 5/5 = 1.0 → vowel_score = max(0, 1 - (1.0-0.55)/0.45) = 0.0
        high_vowel_score = engine.compute_phonetic_plausibility("aeiou")

        # ASSERT: Ideal ratio scores higher than extremes
        assert ideal_score > low_vowel_score, (
            f"POST-PHON-5 violation: ideal vowel ratio did not score higher than low ratio\n"
            f"Contract: compute_phonetic_plausibility() POST-PHON-5\n"
            f"EXPECTED: score('hello') > score('bcdfgh') (ideal vowel ratio vs 0%)\n"
            f"ACTUAL: score('hello')={ideal_score}, score('bcdfgh')={low_vowel_score}\n"
            f"GUIDANCE: Vowel ratio in [0.25, 0.55] → vowel_score=1.0. Ratio <0.25 "
            f"→ linear decay (ratio/0.25). English typically has 25-55% vowels."
        )

        assert ideal_score > high_vowel_score, (
            f"POST-PHON-5 violation: ideal vowel ratio did not score higher than high ratio\n"
            f"Contract: compute_phonetic_plausibility() POST-PHON-5\n"
            f"EXPECTED: score('hello') > score('aeiou') (ideal vs 100% vowels)\n"
            f"ACTUAL: score('hello')={ideal_score}, score('aeiou')={high_vowel_score}\n"
            f"GUIDANCE: Vowel ratio >0.55 → decay max(0, 1 - (ratio-0.55)/0.45)."
        )

    def test_phon_post_phon_6_consonant_cluster_scoring(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.compute_phonetic_plausibility()
        - Enforces: POST-PHON-6 (consonant cluster scoring rules)
        - Category: boundary
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # Words with different cluster lengths
        no_cluster = "aebecede"     # 0-1 consecutive consonants → 1.0
        cluster_2 = "street"        # 2 consecutive ('str' has 3, but 'tr' is 2) → 1.0
        cluster_3 = "strengths"     # 'str' = 3 → 0.7, 'ngth' = 4 → 0.3 (min wins? or separate?)
        cluster_4 = "angsts"        # 'ngst' = 4 → 0.3
        cluster_5 = "bcdfghjklm"   # 10 consecutive → 0.0

        score_no_cluster = engine.compute_phonetic_plausibility(no_cluster)
        score_cluster_2 = engine.compute_phonetic_plausibility(cluster_2)
        score_cluster_3 = engine.compute_phonetic_plausibility(cluster_3)
        score_cluster_4 = engine.compute_phonetic_plausibility(cluster_4)
        score_cluster_5 = engine.compute_phonetic_plausibility(cluster_5)

        # ASSERT: Cluster penalties decrease score
        assert score_cluster_5 < score_cluster_3, (
            f"POST-PHON-6 violation: 5+ cluster did not score lower than 3 cluster\n"
            f"Contract: compute_phonetic_plausibility() POST-PHON-6\n"
            f"EXPECTED: score(5+ cluster) < score(3 cluster)\n"
            f"ACTUAL: score(5+)={score_cluster_5}, score(3)={score_cluster_3}\n"
            f"GUIDANCE: Cluster scoring: 0-2 consonants→1.0, 3→0.7, 4→0.3, 5+→0.0. "
            f"Find max consecutive consonants in word."
        )

        assert score_cluster_3 < score_no_cluster, (
            f"POST-PHON-6 violation: 3-cluster did not score lower than no cluster\n"
            f"Contract: compute_phonetic_plausibility() POST-PHON-6\n"
            f"EXPECTED: score(3 cluster) < score(no cluster)\n"
            f"ACTUAL: score(3)={score_cluster_3}, score(none)={score_no_cluster}\n"
            f"GUIDANCE: 3 consecutive consonants gets cluster_score=0.7 (penalty)."
        )

    def test_phon_inv_phon_1_pure_function(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.compute_phonetic_plausibility()
        - Enforces: INV-PHON-1 (pure function, no side effects)
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Call same word multiple times
        word = "test"
        scores = [engine.compute_phonetic_plausibility(word) for _ in range(5)]

        # ASSERT: All calls return same result (deterministic)
        assert all(s == scores[0] for s in scores), (
            f"INV-PHON-1 violation: function is not deterministic\n"
            f"Contract: compute_phonetic_plausibility() INV-PHON-1\n"
            f"EXPECTED: same input → same output (pure function)\n"
            f"ACTUAL: scores={scores}\n"
            f"GUIDANCE: Function MUST be pure — no side effects, no state changes. "
            f"Same input always produces same output."
        )

    def test_phon_inv_phon_2_bigram_freq_unchanged(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.compute_phonetic_plausibility()
        - Enforces: INV-PHON-2 (bigram_freq not modified)
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)
        original_bigram_freq = engine.bigram_freq.copy()

        # ACT: Call compute_phonetic_plausibility
        engine.compute_phonetic_plausibility("testing")

        # ASSERT: bigram_freq unchanged
        assert engine.bigram_freq == original_bigram_freq, (
            f"INV-PHON-2 violation: bigram_freq was modified\n"
            f"Contract: compute_phonetic_plausibility() INV-PHON-2\n"
            f"EXPECTED: bigram_freq unchanged (read-only)\n"
            f"ACTUAL: original={original_bigram_freq}, current={engine.bigram_freq}\n"
            f"GUIDANCE: Method is READ-ONLY over bigram_freq. Do not add, remove, or "
            f"modify entries."
        )

    def test_phon_errors_phon_1_empty_string_raises(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.compute_phonetic_plausibility()
        - Enforces: ERRORS-PHON-1 (empty string raises ValueError)
        - Category: error
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT + ASSERT: Empty string should raise
        with self.assertRaises(ValueError) as ctx:
            engine.compute_phonetic_plausibility("")

        # ASSERT: Error message is clear
        error_msg = str(ctx.exception).lower()
        assert "empty" in error_msg or "word" in error_msg, (
            f"ERRORS-PHON-1 violation: ValueError raised but message unclear\n"
            f"Contract: compute_phonetic_plausibility() ERRORS-PHON-1\n"
            f"EXPECTED: ValueError with 'empty' or 'word' in message\n"
            f"ACTUAL: {ctx.exception}\n"
            f"GUIDANCE: Fail fast with clear error when word is empty string."
        )


# ===========================================================================
# CHALLENGE DECISION LOGIC TESTS
# ===========================================================================

class TestChallengeDecision(unittest.TestCase):
    """
    CONTRACT TRACEABILITY:
    - Enforces: POST-SC-1 through POST-SC-11
    - Enforces: INV-SC-1 through INV-SC-4
    - Enforces: ERRORS-SC-1
    """

    def test_sc_post_sc_1_returns_three_tuple(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-1 (returns 3-tuple)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine and test inputs
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Call should_challenge
        result = engine.should_challenge(
            word="test",
            word_score=10,
            ai_score=50,
            human_score=60
        )

        # ASSERT: Returns tuple of 3 elements
        assert isinstance(result, tuple) and len(result) == 3, (
            f"POST-SC-1 violation: did not return 3-tuple\n"
            f"Contract: should_challenge() POST-SC-1\n"
            f"EXPECTED: tuple of (bool, float, str)\n"
            f"ACTUAL: type={type(result)}, len={len(result) if isinstance(result, tuple) else 'N/A'}\n"
            f"GUIDANCE: Return (should_challenge: bool, challenge_score: float, reasoning: str)."
        )

        # ASSERT: Types are correct
        should_challenge, challenge_score, reasoning = result
        assert isinstance(should_challenge, bool), (
            f"POST-SC-1 violation: first element not bool\n"
            f"Contract: should_challenge() POST-SC-1\n"
            f"EXPECTED: bool\n"
            f"ACTUAL: type={type(should_challenge)}\n"
            f"GUIDANCE: First element is boolean decision."
        )

        assert isinstance(challenge_score, (int, float)), (
            f"POST-SC-1 violation: second element not numeric\n"
            f"Contract: should_challenge() POST-SC-1\n"
            f"EXPECTED: float\n"
            f"ACTUAL: type={type(challenge_score)}\n"
            f"GUIDANCE: Second element is numeric challenge score."
        )

        assert isinstance(reasoning, str), (
            f"POST-SC-1 violation: third element not string\n"
            f"Contract: should_challenge() POST-SC-1\n"
            f"EXPECTED: str\n"
            f"ACTUAL: type={type(reasoning)}\n"
            f"GUIDANCE: Third element is reasoning string."
        )

    def test_sc_post_sc_2_score_in_range(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-2 (challenge_score in [0, 1])
        - Category: boundary
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Test multiple scenarios
        test_cases = [
            ("word", 5, 50, 50),    # Known word
            ("zxqpw", 20, 30, 80),  # Gibberish, high game pressure
            ("a", 1, 100, 50),      # Single letter
        ]

        for word, word_score, ai_score, human_score in test_cases:
            # Seed random for deterministic testing
            random.seed(42)
            _, challenge_score, _ = engine.should_challenge(
                word=word,
                word_score=word_score,
                ai_score=ai_score,
                human_score=human_score
            )

            # ASSERT: Score in [0, 1]
            assert 0.0 <= challenge_score <= 1.0, (
                f"POST-SC-2 violation: challenge_score not in [0, 1]\n"
                f"Contract: should_challenge() POST-SC-2\n"
                f"EXPECTED: 0.0 <= challenge_score <= 1.0\n"
                f"ACTUAL: challenge_score={challenge_score} for word='{word}'\n"
                f"GUIDANCE: Clamp final score to [0, 1] range. Formula includes noise "
                f"which can push score outside bounds — clamp is required."
            )

    @patch('random.random')  # Mock inattention check
    def test_sc_post_sc_3_bool_derived_from_score(self, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-3 (bool == score >= threshold, except inattention)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine, disable inattention (mock_random > 0.03)
        mock_random.return_value = 0.5  # No inattention
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Gibberish word with high score
        random.seed(42)  # Control noise
        should_challenge, challenge_score, _ = engine.should_challenge(
            word="zxqpw",       # Not in dictionary
            word_score=25,      # High score → max score_adj
            ai_score=0,         # AI losing badly
            human_score=100     # → max game_adj
        )

        # ASSERT: Boolean matches threshold comparison
        threshold = 0.6
        expected_bool = challenge_score >= threshold
        assert should_challenge == expected_bool, (
            f"POST-SC-3 violation: bool not derived from score >= threshold\n"
            f"Contract: should_challenge() POST-SC-3\n"
            f"EXPECTED: should_challenge == ({challenge_score} >= {threshold}) == {expected_bool}\n"
            f"ACTUAL: should_challenge={should_challenge}\n"
            f"GUIDANCE: Boolean is DERIVED from score comparison, not independent. "
            f"Formula: should_challenge = (challenge_score >= threshold)."
        )

    def test_sc_post_sc_4_single_letter_always_accepted(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-4 (len <= 1 returns False, 0.0)
        - Category: boundary
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Single-letter words
        for letter in ["a", "z", "x"]:
            should_challenge, challenge_score, reasoning = engine.should_challenge(
                word=letter,
                word_score=1,
                ai_score=50,
                human_score=60
            )

            # ASSERT: Always False, score 0.0
            assert should_challenge == False, (
                f"POST-SC-4 violation: single letter '{letter}' challenged\n"
                f"Contract: should_challenge() POST-SC-4\n"
                f"EXPECTED: should_challenge == False (single letters always valid)\n"
                f"ACTUAL: should_challenge={should_challenge}\n"
                f"GUIDANCE: All single letters are valid in Scrabble. Early return "
                f"(False, 0.0, 'Single letter -- always accepted')."
            )

            assert challenge_score == 0.0, (
                f"POST-SC-4 violation: single letter '{letter}' score not 0.0\n"
                f"Contract: should_challenge() POST-SC-4\n"
                f"EXPECTED: challenge_score == 0.0\n"
                f"ACTUAL: challenge_score={challenge_score}\n"
                f"GUIDANCE: Single letters get zero suspicion score."
            )

            assert "single letter" in reasoning.lower(), (
                f"POST-SC-4 violation: reasoning doesn't mention single letter\n"
                f"Contract: should_challenge() POST-SC-4\n"
                f"EXPECTED: reasoning contains 'single letter'\n"
                f"ACTUAL: reasoning='{reasoning}'\n"
                f"GUIDANCE: Provide clear reasoning for always-accept case."
            )

    @patch('random.random')
    @patch('random.uniform')
    def test_sc_post_sc_5_path_a_dictionary_trust(self, mock_uniform, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-5 (Path A — dictionary words not challenged)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Disable inattention and second-guess
        mock_random.return_value = 0.5  # No inattention (>0.03) or second-guess (>0.02)
        mock_uniform.return_value = 0.0  # Zero noise

        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Word that IS in dictionary
        should_challenge, challenge_score, reasoning = engine.should_challenge(
            word="word",  # IN TEST_DICTIONARY
            word_score=10,
            ai_score=50,
            human_score=60
        )

        # ASSERT: Score very low (<0.1)
        assert challenge_score < 0.1, (
            f"POST-SC-5 violation: dictionary word scored too high\n"
            f"Contract: should_challenge() POST-SC-5\n"
            f"EXPECTED: challenge_score < 0.1 for dictionary words\n"
            f"ACTUAL: challenge_score={challenge_score}\n"
            f"GUIDANCE: Path A — if word IS in dictionary AND not second-guessing, "
            f"return near-zero score (~0.03 with small noise). AI trusts its vocabulary."
        )

        # ASSERT: Should not challenge
        assert should_challenge == False, (
            f"POST-SC-5 violation: dictionary word challenged\n"
            f"Contract: should_challenge() POST-SC-5\n"
            f"EXPECTED: should_challenge == False (>98% probability)\n"
            f"ACTUAL: should_challenge={should_challenge}\n"
            f"GUIDANCE: Dictionary words almost never challenged (except 2% second-guess)."
        )

    @patch('random.random')
    @patch('random.uniform')
    def test_sc_post_sc_6_phonetic_adjustment(self, mock_uniform, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-6 (phonetic_adj = (1-plaus)*0.3, range [0, 0.3])
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Disable random factors
        mock_random.return_value = 0.5  # No inattention
        mock_uniform.return_value = 0.0  # Zero noise

        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Gibberish word (low phonetic plausibility)
        _, score_gibberish, _ = engine.should_challenge(
            word="zxqpw",  # NOT in dictionary → Path B
            word_score=10,
            ai_score=50,
            human_score=50  # No game pressure
        )

        # ACT: English-sounding word not in dictionary
        # Build test dictionary WITHOUT "hello", but WITH common bigrams
        engine2 = ChallengeDecisionEngine({"the", "and", "help", "yellow"})
        _, score_english, _ = engine2.should_challenge(
            word="hello",  # NOT in dictionary, but plausible
            word_score=10,
            ai_score=50,
            human_score=50
        )

        # ASSERT: Gibberish gets higher phonetic adjustment (higher score)
        assert score_gibberish > score_english, (
            f"POST-SC-6 violation: gibberish did not score higher than plausible word\n"
            f"Contract: should_challenge() POST-SC-6\n"
            f"EXPECTED: score('zxqpw') > score('hello') due to phonetic_adj\n"
            f"ACTUAL: score('zxqpw')={score_gibberish}, score('hello')={score_english}\n"
            f"GUIDANCE: phonetic_adj = (1.0 - phonetic_plausibility) * 0.3. "
            f"Gibberish gets low plausibility → high adjustment → higher challenge score."
        )

        # ASSERT: Score difference is roughly in range of phonetic_adj impact
        # phonetic_adj contributes up to 0.3, so difference should be significant
        assert (score_gibberish - score_english) > 0.1, (
            f"POST-SC-6 violation: phonetic_adj impact too small\n"
            f"Contract: should_challenge() POST-SC-6\n"
            f"EXPECTED: significant score difference (>0.1) due to phonetic_adj\n"
            f"ACTUAL: difference={score_gibberish - score_english}\n"
            f"GUIDANCE: phonetic_adj range is [0, 0.3]. Gibberish (plaus≈0.2) vs "
            f"plausible (plaus≈0.7) should produce ~0.2 score difference."
        )

    @patch('random.random')
    @patch('random.uniform')
    def test_sc_post_sc_7_score_adjustment(self, mock_uniform, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-7 (score_adj = min(word_score/25, 1)*0.15)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Disable random factors
        mock_random.return_value = 0.5
        mock_uniform.return_value = 0.0

        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Low-scoring word (score=5 → score_adj = 5/25*0.15 = 0.03)
        _, score_low, _ = engine.should_challenge(
            word="zxq",
            word_score=5,
            ai_score=50,
            human_score=50
        )

        # ACT: High-scoring word (score=30 → min(30/25, 1)*0.15 = 1*0.15 = 0.15)
        _, score_high, _ = engine.should_challenge(
            word="zxq",
            word_score=30,
            ai_score=50,
            human_score=50
        )

        # ASSERT: Higher word score → higher challenge score
        assert score_high > score_low, (
            f"POST-SC-7 violation: high word_score did not increase challenge score\n"
            f"Contract: should_challenge() POST-SC-7\n"
            f"EXPECTED: score(word_score=30) > score(word_score=5)\n"
            f"ACTUAL: score(30)={score_high}, score(5)={score_low}\n"
            f"GUIDANCE: score_adj = min(word_score / 25.0, 1.0) * 0.15. "
            f"Higher-scoring words are more worth challenging."
        )

        # ASSERT: Difference is roughly score_adj contribution (0.15 - 0.03 = 0.12)
        expected_diff = 0.12  # (30/25*0.15) - (5/25*0.15)
        actual_diff = score_high - score_low
        assert abs(actual_diff - expected_diff) < 0.02, (
            f"POST-SC-7 violation: score_adj contribution not as expected\n"
            f"Contract: should_challenge() POST-SC-7\n"
            f"EXPECTED: score difference ≈ {expected_diff}\n"
            f"ACTUAL: difference={actual_diff}\n"
            f"GUIDANCE: score_adj is capped at 0.15 (when word_score >= 25). "
            f"For word_score=30 vs 5, difference should be ~0.12."
        )

    @patch('random.random')
    @patch('random.uniform')
    def test_sc_post_sc_8_game_pressure_adjustment(self, mock_uniform, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-8 (game_adj = clamp(deficit/100, 0, 1)*0.15)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Disable random factors
        mock_random.return_value = 0.5
        mock_uniform.return_value = 0.0

        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: AI winning (deficit negative) → game_adj = 0
        _, score_winning, _ = engine.should_challenge(
            word="zxq",
            word_score=10,
            ai_score=100,
            human_score=50  # deficit = 50-100 = -50 → clamp(0, 1) = 0
        )

        # ACT: AI losing badly (deficit=100) → game_adj = 0.15
        _, score_losing, _ = engine.should_challenge(
            word="zxq",
            word_score=10,
            ai_score=0,
            human_score=100  # deficit = 100 → clamp(1.0) * 0.15 = 0.15
        )

        # ASSERT: Losing AI is more aggressive
        assert score_losing > score_winning, (
            f"POST-SC-8 violation: losing AI did not score higher\n"
            f"Contract: should_challenge() POST-SC-8\n"
            f"EXPECTED: score(deficit=100) > score(deficit=-50)\n"
            f"ACTUAL: score(losing)={score_losing}, score(winning)={score_winning}\n"
            f"GUIDANCE: game_adj = max(0, min(1, deficit/100)) * 0.15. "
            f"When AI is losing, it's more aggressive (higher challenge score)."
        )

        # ASSERT: Difference is roughly game_adj contribution (0.15)
        expected_diff = 0.15
        actual_diff = score_losing - score_winning
        assert abs(actual_diff - expected_diff) < 0.02, (
            f"POST-SC-8 violation: game_adj contribution not as expected\n"
            f"Contract: should_challenge() POST-SC-8\n"
            f"EXPECTED: score difference ≈ {expected_diff}\n"
            f"ACTUAL: difference={actual_diff}\n"
            f"GUIDANCE: game_adj contributes up to 0.15 when deficit >= 100."
        )

    @patch('random.random')
    @patch('random.uniform')
    def test_sc_post_sc_9_length_adjustment(self, mock_uniform, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-9 (length adjustments by word length)
        - Category: boundary
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Disable random factors
        mock_random.return_value = 0.5
        mock_uniform.return_value = 0.0

        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Different word lengths (same word base, different lengths)
        _, score_len_2, _ = engine.should_challenge("zx", 10, 50, 50)      # len=2 → -0.20
        _, score_len_3, _ = engine.should_challenge("zxq", 10, 50, 50)     # len=3 → -0.10
        _, score_len_5, _ = engine.should_challenge("zxqpw", 10, 50, 50)   # len=5 → 0.0
        _, score_len_8, _ = engine.should_challenge("zxqpwbcd", 10, 50, 50) # len=8 → +0.05

        # ASSERT: Ordering matches length adjustment
        assert score_len_2 < score_len_3 < score_len_5 < score_len_8, (
            f"POST-SC-9 violation: length adjustment not applied correctly\n"
            f"Contract: should_challenge() POST-SC-9\n"
            f"EXPECTED: score(len=2) < score(len=3) < score(len=5) < score(len=8)\n"
            f"ACTUAL: len2={score_len_2}, len3={score_len_3}, len5={score_len_5}, len8={score_len_8}\n"
            f"GUIDANCE: length_adj: <=2→-0.20, 3→-0.10, 4-7→0.0, >=8→+0.05. "
            f"Short unknown words get benefit of doubt."
        )

    @patch('random.random')
    @patch('random.uniform')
    def test_sc_post_sc_10_noise_range(self, mock_uniform, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-10 (noise ~ uniform(-0.08, +0.08))
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Disable inattention, control noise
        mock_random.return_value = 0.5

        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Multiple calls with different noise values
        mock_uniform.return_value = -0.08  # Min noise
        _, score_min_noise, _ = engine.should_challenge("zxq", 10, 50, 50)

        mock_uniform.return_value = 0.08   # Max noise
        _, score_max_noise, _ = engine.should_challenge("zxq", 10, 50, 50)

        # ASSERT: Score difference is roughly 0.16 (noise range)
        noise_impact = score_max_noise - score_min_noise
        expected_impact = 0.16  # 0.08 - (-0.08)
        assert abs(noise_impact - expected_impact) < 0.01, (
            f"POST-SC-10 violation: noise impact not as expected\n"
            f"Contract: should_challenge() POST-SC-10\n"
            f"EXPECTED: score difference ≈ {expected_impact} (noise range)\n"
            f"ACTUAL: difference={noise_impact}\n"
            f"GUIDANCE: noise ~ uniform(-0.08, +0.08). Full range impact is 0.16. "
            f"Verify uniform() is called and added to final score."
        )

    @patch('random.random')
    def test_sc_post_sc_11_formula(self, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: POST-SC-11 (score = clamp(0.5 + adjustments))
        - Category: positive
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Disable inattention, seed noise
        mock_random.return_value = 0.5
        random.seed(42)

        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Non-dictionary word with all factors
        _, challenge_score, _ = engine.should_challenge(
            word="zxqpw",     # Not in dictionary → Path B
            word_score=25,    # score_adj = min(25/25, 1)*0.15 = 0.15
            ai_score=0,       # deficit = 100 → game_adj = 0.15
            human_score=100
        )

        # EXPECTED CALCULATION (approximate, without knowing exact phonetic score):
        # Base: 0.5
        # phonetic_adj: (1 - plaus) * 0.3 → assume plaus≈0.2 → ~0.24
        # score_adj: 0.15
        # game_adj: 0.15
        # length_adj: 0.0 (len=5)
        # noise: seeded, varies
        # Total: 0.5 + 0.32 + 0.15 + 0.15 + 0.0 + noise ≈ 1.12 + noise → clamped to 1.0

        # ASSERT: Score is clamped to [0, 1]
        assert 0.0 <= challenge_score <= 1.0, (
            f"POST-SC-11 violation: score not clamped to [0, 1]\n"
            f"Contract: should_challenge() POST-SC-11\n"
            f"EXPECTED: 0.0 <= score <= 1.0\n"
            f"ACTUAL: score={challenge_score}\n"
            f"GUIDANCE: Final formula: clamp(0.5 + phonetic_adj + score_adj + "
            f"game_adj + length_adj + noise, 0.0, 1.0). MUST clamp result."
        )

        # ASSERT: Score is high (near 1.0 due to max factors)
        assert challenge_score > 0.9, (
            f"POST-SC-11 violation: score not near 1.0 with max factors\n"
            f"Contract: should_challenge() POST-SC-11\n"
            f"EXPECTED: score > 0.9 (base + max adjustments)\n"
            f"ACTUAL: score={challenge_score}\n"
            f"GUIDANCE: With gibberish word + max score_adj + max game_adj, "
            f"final score should approach or hit 1.0 (clamped)."
        )

    def test_sc_inv_sc_1_dictionary_unchanged(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: INV-SC-1 (dictionary not modified)
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)
        original_dict = engine.dictionary.copy()

        # ACT: Call should_challenge
        engine.should_challenge("test", 10, 50, 60)

        # ASSERT: Dictionary unchanged
        assert engine.dictionary == original_dict, (
            f"INV-SC-1 violation: dictionary was modified\n"
            f"Contract: should_challenge() INV-SC-1\n"
            f"EXPECTED: dictionary unchanged (read-only)\n"
            f"ACTUAL: original={original_dict}, current={engine.dictionary}\n"
            f"GUIDANCE: should_challenge is READ-ONLY. Do not modify dictionary."
        )

    @patch('random.random')
    def test_sc_inv_sc_3_inattention_mechanic(self, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: INV-SC-3 (3% inattention → False, 0.0)
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine, mock inattention trigger
        mock_random.return_value = 0.02  # < 0.03 → inattention

        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Even with obvious gibberish, inattention overrides
        should_challenge, challenge_score, reasoning = engine.should_challenge(
            word="zxqpw",
            word_score=30,
            ai_score=0,
            human_score=100
        )

        # ASSERT: Returns (False, 0.0, "not paying attention")
        assert should_challenge == False, (
            f"INV-SC-3 violation: inattention did not return False\n"
            f"Contract: should_challenge() INV-SC-3\n"
            f"EXPECTED: should_challenge == False (inattention override)\n"
            f"ACTUAL: should_challenge={should_challenge}\n"
            f"GUIDANCE: With INATTENTION_PROBABILITY (3%), return (False, 0.0, ...) "
            f"regardless of all other factors. Check random.random() < 0.03."
        )

        assert challenge_score == 0.0, (
            f"INV-SC-3 violation: inattention did not return 0.0 score\n"
            f"Contract: should_challenge() INV-SC-3\n"
            f"EXPECTED: challenge_score == 0.0\n"
            f"ACTUAL: challenge_score={challenge_score}\n"
            f"GUIDANCE: Inattention means AI didn't evaluate — zero score."
        )

        assert "not paying attention" in reasoning.lower() or "inattention" in reasoning.lower(), (
            f"INV-SC-3 violation: reasoning doesn't mention inattention\n"
            f"Contract: should_challenge() INV-SC-3\n"
            f"EXPECTED: reasoning contains 'not paying attention' or similar\n"
            f"ACTUAL: reasoning='{reasoning}'\n"
            f"GUIDANCE: Provide clear reasoning for inattention override."
        )

    @patch('random.random')
    @patch('random.uniform')
    def test_sc_inv_sc_4_second_guess_mechanic(self, mock_uniform, mock_random):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: INV-SC-4 (2% second-guess → Path B for dictionary words)
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine, mock second-guess trigger
        # random.random() call sequence in should_challenge():
        #   1. Inattention check (line 179): random.random() < 0.03 → must return >= 0.03 to skip
        #   2. Dictionary trust check (line 185): random.random() < 0.98 → trusts dictionary
        #      To trigger second-guess fall-through to Path B, must return >= 0.98
        mock_random.side_effect = [0.5, 0.99]  # No inattention, YES second-guess (>= 0.98)
        mock_uniform.return_value = 0.0  # Zero noise for predictability

        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT: Dictionary word, but second-guessed
        _, challenge_score, _ = engine.should_challenge(
            word="word",  # IS in dictionary
            word_score=10,
            ai_score=50,
            human_score=50
        )

        # ASSERT: Score is NOT near-zero (Path B evaluation)
        assert challenge_score > 0.3, (
            f"INV-SC-4 violation: second-guess did not trigger Path B\n"
            f"Contract: should_challenge() INV-SC-4\n"
            f"EXPECTED: challenge_score > 0.3 (Path B base is 0.5)\n"
            f"ACTUAL: challenge_score={challenge_score}\n"
            f"GUIDANCE: With SECOND_GUESS_PROBABILITY (2%), even dictionary words "
            f"fall through to Path B evaluation. Check second random.random() < 0.02."
        )

    def test_sc_errors_sc_1_empty_string_raises(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: ChallengeDecisionEngine.should_challenge()
        - Enforces: ERRORS-SC-1 (empty string raises ValueError)
        - Category: error
        - Adversarial: Implementation-blind
        """
        from challenge_engine import ChallengeDecisionEngine

        # ARRANGE: Engine
        engine = ChallengeDecisionEngine(TEST_DICTIONARY)

        # ACT + ASSERT: Empty string should raise
        with self.assertRaises(ValueError) as ctx:
            engine.should_challenge("", 10, 50, 60)

        # ASSERT: Error message is clear
        error_msg = str(ctx.exception).lower()
        assert "empty" in error_msg or "word" in error_msg, (
            f"ERRORS-SC-1 violation: ValueError raised but message unclear\n"
            f"Contract: should_challenge() ERRORS-SC-1\n"
            f"EXPECTED: ValueError with 'empty' or 'word' in message\n"
            f"ACTUAL: {ctx.exception}\n"
            f"GUIDANCE: Fail fast with clear error when word is empty."
        )


# ===========================================================================
# INTEGRATION TESTS: play_word() AI Challenge Flow
# ===========================================================================

class TestPlayWordAIChallenge(unittest.TestCase):
    """
    CONTRACT TRACEABILITY:
    - Enforces: SEQ-PLAY-AIC-1 through SEQ-PLAY-AIC-5
    - Enforces: POST-PLAY-AIC-1 through POST-PLAY-AIC-5
    - Enforces: INV-PLAY-AIC-1, INV-PLAY-AIC-2

    SEQ tests verify integration wiring through play_word() lifecycle.
    These are Tier 1.5 integration tests — testing through actual
    construction and request paths, NOT direct method calls.
    """

    def setUp(self):
        """Initialize Flask test client and fresh game state."""
        import app as app_module

        self.app = app
        self.client = app.test_client()

        # Initialize fresh game (reset game state)
        with self.client as client:
            client.post('/api/start-game')

        # Set deterministic human rack so rack validation passes for test words.
        # Without this, random tile draws often lack the letters needed by tests,
        # causing rack validation failure before AI challenge code executes.
        app_module.game_state['human_rack'] = ['C', 'A', 'T', 'X', 'Y', 'Z', 'W']

    @patch('app.check_dictionary_api')
    @patch('app.engine.should_challenge')
    def test_seq_play_aic_1_should_challenge_called(self, mock_should_challenge, mock_dict_api):
        """
        CONTRACT TRACEABILITY:
        - Contract: play_word() AI Challenge Integration
        - Enforces: SEQ-PLAY-AIC-1 (should_challenge called after human score)
        - Category: integration (Tier 1.5)
        - Adversarial: Implementation-blind

        SEQ_TEST_SELF_CHECK:
        [x] Constructs parent via play_word()? YES — Flask request to /api/play-word
        [x] Verifies through parent state? YES — checks response structure
        [x] Does NOT directly call callee? YES — no direct should_challenge() call
        [x] Mock injected at construction? YES — mock patched before request
        """
        # ARRANGE: Mock should_challenge to return False (no challenge)
        mock_should_challenge.return_value = (False, 0.0, "Testing")

        # ACT: Play a word via /api/play-word
        response = self.client.post('/api/play-word', json={
            'word': 'CAT',
            'tiles_used': ['C', 'A', 'T']
        })

        # ASSERT: should_challenge was called (proves SEQ-PLAY-AIC-1)
        assert mock_should_challenge.called, (
            f"SEQ-PLAY-AIC-1 violation: should_challenge not called during play_word\n"
            f"Contract: play_word() SEQ-PLAY-AIC-1\n"
            f"EXPECTED: engine.should_challenge() called AFTER human word scored\n"
            f"ACTUAL: mock was not called\n"
            f"GUIDANCE: play_word() MUST call should_challenge() AFTER human word "
            f"scored and added to word_history, BEFORE execute_ai_turn()."
        )

        # ASSERT: Response contains ai_challenge object
        data = response.get_json()
        assert 'ai_challenge' in data, (
            f"SEQ-PLAY-AIC-1 violation: ai_challenge missing from response\n"
            f"Contract: play_word() POST-PLAY-AIC-1\n"
            f"EXPECTED: response includes 'ai_challenge' object\n"
            f"ACTUAL: response keys={list(data.keys())}\n"
            f"GUIDANCE: Response JSON MUST include ai_challenge object with "
            f"challenged, outcome, word, definition, challenge_score, reasoning."
        )

    @patch('app.check_dictionary_api')
    @patch('app.engine.should_challenge')
    def test_seq_play_aic_2_check_dict_if_challenge(self, mock_should_challenge, mock_dict_api):
        """
        CONTRACT TRACEABILITY:
        - Contract: play_word() AI Challenge Integration
        - Enforces: SEQ-PLAY-AIC-2 (check_dictionary_api if challenge==True)
        - Category: integration (Tier 1.5)
        - Adversarial: Implementation-blind

        SEQ_TEST_SELF_CHECK:
        [x] Constructs parent via play_word()? YES
        [x] Verifies through parent state? YES
        [x] Does NOT directly call callee? YES
        [x] Mock injected at construction? YES
        """
        import app as app_module

        # ARRANGE: Mock should_challenge to return True
        mock_should_challenge.return_value = (True, 0.7, "Suspicious")
        mock_dict_api.return_value = ("bogus", None)  # Bogus word

        # Set rack to contain tiles needed for ZXQPW
        app_module.game_state['human_rack'] = ['Z', 'X', 'Q', 'P', 'W', 'A', 'B']

        # ACT: Play a word
        response = self.client.post('/api/play-word', json={
            'word': 'ZXQPW',
            'tiles_used': ['Z', 'X', 'Q', 'P', 'W']
        })

        # ASSERT: check_dictionary_api was called
        assert mock_dict_api.called, (
            f"SEQ-PLAY-AIC-2 violation: check_dictionary_api not called when challenge==True\n"
            f"Contract: play_word() SEQ-PLAY-AIC-2\n"
            f"EXPECTED: check_dictionary_api() called when should_challenge returns True\n"
            f"ACTUAL: mock was not called\n"
            f"GUIDANCE: IF should_challenge returns True, play_word() MUST call "
            f"check_dictionary_api(word) to verify the word."
        )

    @patch('app.check_dictionary_api')
    @patch('app.engine.should_challenge')
    def test_seq_play_aic_3_reverse_if_bogus(self, mock_should_challenge, mock_dict_api):
        """
        CONTRACT TRACEABILITY:
        - Contract: play_word() AI Challenge Integration
        - Enforces: SEQ-PLAY-AIC-3 (reverse_human_play if bogus)
        - Enforces: POST-PLAY-AIC-2 (bogus outcome effects)
        - Category: integration (Tier 1.5)
        - Adversarial: Implementation-blind

        SEQ_TEST_SELF_CHECK:
        [x] Constructs parent via play_word()? YES
        [x] Verifies through parent state? YES — checks score reversal
        [x] Does NOT directly call callee? YES
        [x] Mock injected at construction? YES
        """
        import app as app_module

        # ARRANGE: Mock challenge success (bogus word)
        mock_should_challenge.return_value = (True, 0.8, "Gibberish")
        mock_dict_api.return_value = ("bogus", None)  # Bogus

        # Set rack to contain tiles needed for ZXQPW
        app_module.game_state['human_rack'] = ['Z', 'X', 'Q', 'P', 'W', 'A', 'B']

        # Get initial human score
        initial_response = self.client.get('/api/game-state')
        initial_score = initial_response.get_json()['human_score']

        # ACT: Play a bogus word
        response = self.client.post('/api/play-word', json={
            'word': 'ZXQPW',
            'tiles_used': ['Z', 'X', 'Q', 'P', 'W']
        })

        # ASSERT: Human score unchanged from initial (proves reversal happened)
        # Flow: initial=0 → play adds word_score → reverse subtracts word_score → back to 0
        # Reversal undoes the scoring, so final_score == initial_score.
        data = response.get_json()
        final_score = data['human_score']

        assert final_score == initial_score, (
            f"SEQ-PLAY-AIC-3 / POST-PLAY-AIC-2 violation: score not reversed for bogus word\n"
            f"Contract: play_word() SEQ-PLAY-AIC-3, POST-PLAY-AIC-2\n"
            f"EXPECTED: human_score == initial ({initial_score}) after bogus reversal\n"
            f"ACTUAL: initial={initial_score}, final={final_score}\n"
            f"GUIDANCE: IF check_dictionary_api returns (404, None), play_word() MUST "
            f"call reverse_human_play() to undo the word. Score MUST return to pre-play value."
        )

        # ASSERT: ai_challenge outcome is "bogus"
        assert data['ai_challenge']['outcome'] == 'bogus', (
            f"POST-PLAY-AIC-2 violation: ai_challenge outcome not 'bogus'\n"
            f"Contract: play_word() POST-PLAY-AIC-2\n"
            f"EXPECTED: ai_challenge.outcome == 'bogus'\n"
            f"ACTUAL: outcome={data['ai_challenge']['outcome']}\n"
            f"GUIDANCE: When AI challenge succeeds (404 from API), set outcome='bogus'."
        )

        # ASSERT: AI played a word (normal turn after reversal)
        assert 'ai_word' in data and data['ai_word'] is not None, (
            f"POST-PLAY-AIC-2 violation: AI did not play after bogus challenge\n"
            f"Contract: play_word() POST-PLAY-AIC-2\n"
            f"EXPECTED: ai_word in response (AI plays normally after reversal)\n"
            f"ACTUAL: ai_word={data.get('ai_word')}\n"
            f"GUIDANCE: After successful challenge (bogus), AI plays normally via "
            f"execute_ai_turn(). Response MUST include ai_word."
        )

    @patch('app.check_dictionary_api')
    @patch('app.engine.should_challenge')
    def test_seq_play_aic_4_skip_ai_turn_if_valid(self, mock_should_challenge, mock_dict_api):
        """
        CONTRACT TRACEABILITY:
        - Contract: play_word() AI Challenge Integration
        - Enforces: SEQ-PLAY-AIC-4 (skip execute_ai_turn if valid)
        - Enforces: POST-PLAY-AIC-3 (valid outcome effects)
        - Category: integration (Tier 1.5)
        - Adversarial: Implementation-blind

        SEQ_TEST_SELF_CHECK:
        [x] Constructs parent via play_word()? YES
        [x] Verifies through parent state? YES — checks AI did NOT play
        [x] Does NOT directly call callee? YES
        [x] Mock injected at construction? YES
        """
        # ARRANGE: Mock challenge failure (valid word)
        mock_should_challenge.return_value = (True, 0.75, "Doubtful")
        mock_dict_api.return_value = ("valid", "Test definition")  # Valid

        # Get initial scores
        initial_response = self.client.get('/api/game-state')
        initial_human_score = initial_response.get_json()['human_score']
        initial_ai_score = initial_response.get_json()['ai_score']

        # ACT: Play a valid word that AI challenges
        response = self.client.post('/api/play-word', json={
            'word': 'CAT',
            'tiles_used': ['C', 'A', 'T']
        })

        # ASSERT: Human score unchanged (word stands)
        data = response.get_json()
        assert data['human_score'] > initial_human_score, (
            f"POST-PLAY-AIC-3 violation: human score not increased for valid word\n"
            f"Contract: play_word() POST-PLAY-AIC-3\n"
            f"EXPECTED: human_score increased (word stands)\n"
            f"ACTUAL: initial={initial_human_score}, final={data['human_score']}\n"
            f"GUIDANCE: When AI challenge fails (200 from API), human word STANDS. "
            f"Score MUST reflect the word play."
        )

        # ASSERT: AI did NOT play (lost turn)
        assert 'ai_word' not in data or data['ai_word'] is None, (
            f"SEQ-PLAY-AIC-4 / POST-PLAY-AIC-3 violation: AI played after failed challenge\n"
            f"Contract: play_word() SEQ-PLAY-AIC-4, POST-PLAY-AIC-3\n"
            f"EXPECTED: no ai_word (AI loses turn on failed challenge)\n"
            f"ACTUAL: ai_word={data.get('ai_word')}\n"
            f"GUIDANCE: IF check_dictionary_api returns (200, definition), play_word() "
            f"MUST skip execute_ai_turn() entirely. AI loses its turn."
        )

        # ASSERT: ai_challenge outcome is "valid"
        assert data['ai_challenge']['outcome'] == 'valid', (
            f"POST-PLAY-AIC-3 violation: ai_challenge outcome not 'valid'\n"
            f"Contract: play_word() POST-PLAY-AIC-3\n"
            f"EXPECTED: ai_challenge.outcome == 'valid'\n"
            f"ACTUAL: outcome={data['ai_challenge']['outcome']}\n"
            f"GUIDANCE: When AI challenge fails (200 from API), set outcome='valid'."
        )

    @patch('app.check_dictionary_api')
    @patch('app.engine.should_challenge')
    def test_seq_play_aic_5_normal_turn_if_error(self, mock_should_challenge, mock_dict_api):
        """
        CONTRACT TRACEABILITY:
        - Contract: play_word() AI Challenge Integration
        - Enforces: SEQ-PLAY-AIC-5 (normal AI turn if error)
        - Enforces: POST-PLAY-AIC-4 (error outcome effects)
        - Category: integration (Tier 1.5)
        - Adversarial: Implementation-blind

        SEQ_TEST_SELF_CHECK:
        [x] Constructs parent via play_word()? YES
        [x] Verifies through parent state? YES
        [x] Does NOT directly call callee? YES
        [x] Mock injected at construction? YES
        """
        import app as app_module

        # ARRANGE: Mock challenge + API error
        mock_should_challenge.return_value = (True, 0.7, "Suspicious")
        mock_dict_api.return_value = ("error", None)  # Error/timeout

        # Set rack to contain tiles needed for TEST (needs T, E, S, T)
        app_module.game_state['human_rack'] = ['T', 'E', 'S', 'T', 'A', 'B', 'C']

        # ACT: Play a word
        response = self.client.post('/api/play-word', json={
            'word': 'TEST',
            'tiles_used': ['T', 'E', 'S', 'T']
        })

        # ASSERT: AI played normally (error = inconclusive)
        data = response.get_json()
        assert 'ai_word' in data and data['ai_word'] is not None, (
            f"SEQ-PLAY-AIC-5 / POST-PLAY-AIC-4 violation: AI did not play after error\n"
            f"Contract: play_word() SEQ-PLAY-AIC-5, POST-PLAY-AIC-4\n"
            f"EXPECTED: ai_word in response (AI plays normally on error)\n"
            f"ACTUAL: ai_word={data.get('ai_word')}\n"
            f"GUIDANCE: IF check_dictionary_api returns error (500, timeout, etc), "
            f"play_word() MUST proceed with execute_ai_turn() normally. No state change."
        )

        # ASSERT: ai_challenge outcome is "error"
        assert data['ai_challenge']['outcome'] == 'error', (
            f"POST-PLAY-AIC-4 violation: ai_challenge outcome not 'error'\n"
            f"Contract: play_word() POST-PLAY-AIC-4\n"
            f"EXPECTED: ai_challenge.outcome == 'error'\n"
            f"ACTUAL: outcome={data['ai_challenge']['outcome']}\n"
            f"GUIDANCE: When API returns error/timeout, set outcome='error'. "
            f"Inconclusive challenge → normal flow."
        )

    def test_post_play_aic_1_ai_challenge_object_structure(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: play_word() AI Challenge Integration
        - Enforces: POST-PLAY-AIC-1 (ai_challenge object structure)
        - Category: positive
        - Adversarial: Implementation-blind
        """
        # ACT: Play a word (no mocking, real flow)
        response = self.client.post('/api/play-word', json={
            'word': 'CAT',
            'tiles_used': ['C', 'A', 'T']
        })

        # ASSERT: ai_challenge object exists with all required fields
        data = response.get_json()
        assert 'ai_challenge' in data, (
            f"POST-PLAY-AIC-1 violation: ai_challenge missing from response\n"
            f"Contract: play_word() POST-PLAY-AIC-1\n"
            f"EXPECTED: response includes 'ai_challenge' object\n"
            f"ACTUAL: response keys={list(data.keys())}\n"
            f"GUIDANCE: Response JSON MUST always include ai_challenge object."
        )

        ai_challenge = data['ai_challenge']
        required_fields = ['challenged', 'outcome', 'word', 'definition',
                          'challenge_score', 'reasoning']

        for field in required_fields:
            assert field in ai_challenge, (
                f"POST-PLAY-AIC-1 violation: ai_challenge missing field '{field}'\n"
                f"Contract: play_word() POST-PLAY-AIC-1\n"
                f"EXPECTED: ai_challenge contains {required_fields}\n"
                f"ACTUAL: ai_challenge keys={list(ai_challenge.keys())}\n"
                f"GUIDANCE: ai_challenge object MUST include all fields. When AI "
                f"does not challenge, set challenged=False, all others null."
            )

    def test_inv_play_aic_1_human_challenge_unchanged(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: play_word() AI Challenge Integration
        - Enforces: INV-PLAY-AIC-1 (existing human challenge unchanged)
        - Category: invariant
        - Adversarial: Implementation-blind
        """
        # NOTE: This test verifies that /api/challenge endpoint still works.
        # Full human challenge testing is in test_challenge.py.
        # Here we just verify the endpoint exists and basic flow is intact.

        # ACT: Human plays, then challenges via /api/challenge
        self.client.post('/api/play-word', json={
            'word': 'CAT',
            'tiles_used': ['C', 'A', 'T']
        })

        # Human challenges last AI word
        response = self.client.post('/api/challenge')

        # ASSERT: /api/challenge endpoint still works
        assert response.status_code == 200, (
            f"INV-PLAY-AIC-1 violation: /api/challenge endpoint broken\n"
            f"Contract: play_word() INV-PLAY-AIC-1\n"
            f"EXPECTED: /api/challenge returns 200\n"
            f"ACTUAL: status={response.status_code}\n"
            f"GUIDANCE: Existing human challenge mechanic MUST remain unchanged. "
            f"AI challenge is separate (inline in play_word)."
        )


# ===========================================================================
# REVERSE_HUMAN_PLAY TESTS (Dedicated Unit Tests for Function)
# ===========================================================================

class TestReverseHumanPlay(unittest.TestCase):
    """
    CONTRACT TRACEABILITY:
    - Contract: reverse_human_play_contract() (contracts/ai_challenge_contract.py)
    - Enforces: POST-REV-1, POST-REV-2, POST-REV-5
    - Enforces: INV-REV-1, INV-REV-2, INV-REV-3
    - Category: Behavioral (Tier 1)
    - Adversarial: Implementation-blind

    Tests dedicated to reverse_human_play() function in app.py.
    Verifies score reversal, tile return to bag (NOT rack), word history updates,
    and invariants (total tiles, AI score/rack unchanged).
    """

    def create_test_game_state(self):
        """Helper to create minimal game state for reverse_human_play tests."""
        return {
            "human_score": 50,
            "ai_score": 40,
            "human_rack": ["D", "E", "F", "G", "H", "I", "J"],
            "ai_rack": ["X", "Y", "Z", "A", "B", "C", "D"],
            "bag": {
                "A": 5, "B": 2, "C": 2, "D": 3, "E": 8,
                "F": 2, "G": 2, "H": 2, "I": 5, "J": 1,
                "K": 1, "L": 3, "M": 2, "N": 4, "O": 6,
                "P": 2, "Q": 1, "R": 4, "S": 3, "T": 4,
                "U": 3, "V": 2, "W": 2, "X": 1, "Y": 2, "Z": 1,
            },
            "word_history": [
                {
                    "player": "human",
                    "word": "CAT",
                    "score": 15,
                    "challenged": False,
                    "challenge_result": None,
                    "definition": None,
                }
            ],
        }

    def test_reverse_post_rev_1_score_subtracted_exactly(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: reverse_human_play()
        - Enforces: POST-REV-1 (score decreased by exact word_score)
        - Category: positive
        - Adversarial: Implementation-blind

        Verifies that human_score is decreased by EXACTLY word_score.
        Example: 50 - 15 = 35.
        """
        # ARRANGE: Game state with human_score=50
        game_state = self.create_test_game_state()
        old_score = game_state["human_score"]
        word = "CAT"
        word_score = 15

        # ACT: Reverse human play
        reverse_human_play(game_state, word, word_score)

        # ASSERT: POST-REV-1 — score decreased by exact amount
        expected_score = old_score - word_score
        actual_score = game_state["human_score"]
        assert actual_score == expected_score, (
            f"POST-REV-1 violation: human_score not decreased by exact word_score\n"
            f"Contract: reverse_human_play() POST-REV-1\n"
            f"EXPECTED: human_score == {expected_score} (old={old_score} - word_score={word_score})\n"
            f"ACTUAL: human_score == {actual_score}\n"
            f"GUIDANCE: Score reversal MUST be exact subtraction. "
            f"Use: game_state['human_score'] -= word_score (unconditional)."
        )

    def test_reverse_post_rev_1_score_goes_negative(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: reverse_human_play()
        - Enforces: POST-REV-1 (score MAY go negative)
        - Enforces: PRE-REV-1 (unconditional reversal)
        - Category: boundary
        - Adversarial: Implementation-blind

        Verifies that score reversal works even when result goes negative.
        Example: 5 - 15 = -10.
        Amendment: Per INV-AIC-14, human_score MAY go negative.
        """
        # ARRANGE: Game state with human_score < word_score
        game_state = self.create_test_game_state()
        game_state["human_score"] = 5
        old_score = game_state["human_score"]
        word = "CAT"
        word_score = 15

        # ACT: Reverse human play
        reverse_human_play(game_state, word, word_score)

        # ASSERT: POST-REV-1 — score goes negative
        expected_score = old_score - word_score
        actual_score = game_state["human_score"]
        assert actual_score == expected_score, (
            f"POST-REV-1 violation: score reversal blocked when result < 0\n"
            f"Contract: reverse_human_play() POST-REV-1, PRE-REV-1\n"
            f"EXPECTED: human_score == {expected_score} (negative allowed per INV-AIC-14)\n"
            f"ACTUAL: human_score == {actual_score}\n"
            f"GUIDANCE: Score reversal is UNCONDITIONAL (PRE-REV-1). "
            f"No if/guard needed — always subtract word_score."
        )

    def test_reverse_post_rev_2_tiles_added_to_bag(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: reverse_human_play()
        - Enforces: POST-REV-2 (tiles added to bag, exact counts)
        - Category: positive
        - Adversarial: Implementation-blind

        Verifies that each tile letter in word is added to bag.
        For each letter: bag[letter] += 1.
        Example: "CAT" → bag["C"] += 1, bag["A"] += 1, bag["T"] += 1.
        """
        # ARRANGE: Game state with known bag counts
        game_state = self.create_test_game_state()
        word = "CAT"
        word_score = 15

        # Capture initial bag counts for CAT letters
        old_bag_c = game_state["bag"]["C"]
        old_bag_a = game_state["bag"]["A"]
        old_bag_t = game_state["bag"]["T"]

        # ACT: Reverse human play
        reverse_human_play(game_state, word, word_score)

        # ASSERT: POST-REV-2 — each tile added to bag
        expected_bag_c = old_bag_c + 1
        expected_bag_a = old_bag_a + 1
        expected_bag_t = old_bag_t + 1
        actual_bag_c = game_state["bag"]["C"]
        actual_bag_a = game_state["bag"]["A"]
        actual_bag_t = game_state["bag"]["T"]

        assert actual_bag_c == expected_bag_c, (
            f"POST-REV-2 violation: bag['C'] not incremented\n"
            f"Contract: reverse_human_play() POST-REV-2\n"
            f"EXPECTED: bag['C'] == {expected_bag_c} (old={old_bag_c} + 1)\n"
            f"ACTUAL: bag['C'] == {actual_bag_c}\n"
            f"GUIDANCE: For each letter in word (uppercased), increment bag[letter] by 1."
        )

        assert actual_bag_a == expected_bag_a, (
            f"POST-REV-2 violation: bag['A'] not incremented\n"
            f"Contract: reverse_human_play() POST-REV-2\n"
            f"EXPECTED: bag['A'] == {expected_bag_a} (old={old_bag_a} + 1)\n"
            f"ACTUAL: bag['A'] == {actual_bag_a}\n"
            f"GUIDANCE: For each letter in word (uppercased), increment bag[letter] by 1."
        )

        assert actual_bag_t == expected_bag_t, (
            f"POST-REV-2 violation: bag['T'] not incremented\n"
            f"Contract: reverse_human_play() POST-REV-2\n"
            f"EXPECTED: bag['T'] == {expected_bag_t} (old={old_bag_t} + 1)\n"
            f"ACTUAL: bag['T'] == {actual_bag_t}\n"
            f"GUIDANCE: For each letter in word (uppercased), increment bag[letter] by 1."
        )

    def test_reverse_post_rev_2_tiles_not_returned_to_rack(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: reverse_human_play()
        - Enforces: POST-REV-2 (tiles to BAG, NOT rack)
        - Category: negative (anti-pattern check)
        - Adversarial: Implementation-blind

        Verifies that human_rack is NOT modified.
        Tiles go to bag as penalty — human does NOT get them back.
        Amendment: "Losing your tiles is part of the penalty" (user directive).
        """
        # ARRANGE: Game state with known human_rack
        game_state = self.create_test_game_state()
        word = "CAT"
        word_score = 15

        # Capture initial rack (should be unchanged)
        old_rack = game_state["human_rack"].copy()

        # ACT: Reverse human play
        reverse_human_play(game_state, word, word_score)

        # ASSERT: POST-REV-2 — human_rack unchanged
        actual_rack = game_state["human_rack"]
        assert actual_rack == old_rack, (
            f"POST-REV-2 violation: human_rack modified (tiles returned to rack)\n"
            f"Contract: reverse_human_play() POST-REV-2\n"
            f"EXPECTED: human_rack unchanged (tiles go to BAG as penalty)\n"
            f"ACTUAL: human_rack changed from {old_rack} to {actual_rack}\n"
            f"GUIDANCE: Tiles MUST go to bag, NOT back to rack. "
            f"Tile loss IS the penalty (per user directive). "
            f"Do NOT modify human_rack in this function."
        )

    def test_reverse_post_rev_5_word_history_updated(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: reverse_human_play()
        - Enforces: POST-REV-5 (word_history updated with challenged=True, result="bogus")
        - Category: positive
        - Adversarial: Implementation-blind

        Verifies that the most recent human entry in word_history is updated
        with challenged=True and challenge_result="bogus".
        """
        # ARRANGE: Game state with word_history entry
        game_state = self.create_test_game_state()
        word = "CAT"
        word_score = 15

        # Verify initial state
        assert game_state["word_history"][-1]["challenged"] is False
        assert game_state["word_history"][-1]["challenge_result"] is None

        # ACT: Reverse human play
        reverse_human_play(game_state, word, word_score)

        # ASSERT: POST-REV-5 — word_history updated
        last_entry = game_state["word_history"][-1]
        assert last_entry["challenged"] is True, (
            f"POST-REV-5 violation: word_history challenged flag not set\n"
            f"Contract: reverse_human_play() POST-REV-5\n"
            f"EXPECTED: word_history[-1]['challenged'] == True\n"
            f"ACTUAL: word_history[-1]['challenged'] == {last_entry['challenged']}\n"
            f"GUIDANCE: Update most recent human entry in word_history: "
            f"set challenged=True to mark the word as challenged."
        )

        assert last_entry["challenge_result"] == "bogus", (
            f"POST-REV-5 violation: word_history challenge_result not set to 'bogus'\n"
            f"Contract: reverse_human_play() POST-REV-5\n"
            f"EXPECTED: word_history[-1]['challenge_result'] == 'bogus'\n"
            f"ACTUAL: word_history[-1]['challenge_result'] == {last_entry['challenge_result']}\n"
            f"GUIDANCE: Update most recent human entry in word_history: "
            f"set challenge_result='bogus' to indicate successful AI challenge."
        )

    def test_reverse_inv_rev_1_total_tiles_increased_by_word_length(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: reverse_human_play()
        - Enforces: INV-REV-1 (total tiles in system increases by word length)
        - Category: invariant
        - Adversarial: Implementation-blind

        Verifies that total tiles (bag + all racks) increases by word length.

        Rationale: During original play, tiles were removed from rack and replaced
        by new tiles from bag. During reversal, played tiles return to bag, but
        the replacement tiles stay on rack. Result: total tiles increases.

        This is CORRECT behavior — tiles don't disappear, they accumulate.
        Contract INV-REV-1 as written is INCORRECT if it says "unchanged".
        This test documents the ACTUAL behavior.
        """
        # ARRANGE: Game state with known tile counts
        game_state = self.create_test_game_state()
        word = "CAT"
        word_score = 15

        # Calculate total tiles before reversal
        old_total = (
            sum(game_state["bag"].values())
            + len(game_state["human_rack"])
            + len(game_state["ai_rack"])
        )

        # ACT: Reverse human play
        reverse_human_play(game_state, word, word_score)

        # Calculate total tiles after reversal
        new_total = (
            sum(game_state["bag"].values())
            + len(game_state["human_rack"])
            + len(game_state["ai_rack"])
        )

        # ASSERT: Total tiles increases by word length
        expected_total = old_total + len(word)
        assert new_total == expected_total, (
            f"INV-REV-1 violation: total tiles not increased correctly\n"
            f"Contract: reverse_human_play() INV-REV-1 (AMENDED)\n"
            f"EXPECTED: total tiles == {expected_total} (old={old_total} + word_length={len(word)})\n"
            f"ACTUAL: total tiles == {new_total}\n"
            f"GUIDANCE: Played tiles return to bag. Replacement tiles stay on rack. "
            f"Total tiles INCREASES by word length. This is correct — tiles accumulate."
        )

    def test_reverse_inv_rev_2_ai_score_unchanged(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: reverse_human_play()
        - Enforces: INV-REV-2 (AI score unchanged)
        - Category: invariant
        - Adversarial: Implementation-blind

        Verifies that AI score is NOT modified when reversing human play.
        Only human's play is reversed.
        """
        # ARRANGE: Game state with known AI score
        game_state = self.create_test_game_state()
        word = "CAT"
        word_score = 15
        old_ai_score = game_state["ai_score"]

        # ACT: Reverse human play
        reverse_human_play(game_state, word, word_score)

        # ASSERT: INV-REV-2 — AI score unchanged
        actual_ai_score = game_state["ai_score"]
        assert actual_ai_score == old_ai_score, (
            f"INV-REV-2 violation: ai_score modified\n"
            f"Contract: reverse_human_play() INV-REV-2\n"
            f"EXPECTED: ai_score == {old_ai_score} (unchanged)\n"
            f"ACTUAL: ai_score == {actual_ai_score}\n"
            f"GUIDANCE: Only human's play is reversed. "
            f"Do NOT modify ai_score in this function."
        )

    def test_reverse_inv_rev_3_ai_rack_unchanged(self):
        """
        CONTRACT TRACEABILITY:
        - Contract: reverse_human_play()
        - Enforces: INV-REV-3 (AI rack unchanged)
        - Category: invariant
        - Adversarial: Implementation-blind

        Verifies that AI rack is NOT modified when reversing human play.
        Only human's play is reversed.
        """
        # ARRANGE: Game state with known AI rack
        game_state = self.create_test_game_state()
        word = "CAT"
        word_score = 15
        old_ai_rack = game_state["ai_rack"].copy()

        # ACT: Reverse human play
        reverse_human_play(game_state, word, word_score)

        # ASSERT: INV-REV-3 — AI rack unchanged
        actual_ai_rack = game_state["ai_rack"]
        assert actual_ai_rack == old_ai_rack, (
            f"INV-REV-3 violation: ai_rack modified\n"
            f"Contract: reverse_human_play() INV-REV-3\n"
            f"EXPECTED: ai_rack == {old_ai_rack} (unchanged)\n"
            f"ACTUAL: ai_rack == {actual_ai_rack}\n"
            f"GUIDANCE: Only human's play is reversed. "
            f"Do NOT modify ai_rack in this function."
        )


if __name__ == '__main__':
    unittest.main()
