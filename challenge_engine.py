"""AI Challenge Decision Engine — Behavioral contract implementation.

Contract: REQ-SCRABBLE-AI-CHALLENGE-001
"""
import random
from collections import Counter


class ChallengeDecisionEngine:
    """AI engine that decides whether to challenge human words.

    Contract Clauses:
        PRE-ENGINE-1: dictionary must be non-empty set
        POST-ENGINE-1: __init__ builds bigram frequency table
        POST-ENGINE-2: bigram table normalized (frequencies sum to 1.0)
        POST-ENGINE-3: compute_phonetic_plausibility returns 0.0-1.0
        POST-ENGINE-4: should_challenge returns (bool, float, str)
        POST-ENGINE-5: Path A (in dictionary) has ~2% fallthrough to Path B
        POST-ENGINE-6: Path B uses phonetic + score + game + length adjustments
        POST-ENGINE-7: 3% inattention returns (False, 0.0, "not paying attention")
        INV-ENGINE-1: dictionary not modified after __init__
        INV-ENGINE-2: No I/O, no logging
        ERR-ENGINE-1: ValueError if dictionary empty
        ERR-ENGINE-2: ValueError if word empty in compute_phonetic_plausibility
        ERR-ENGINE-3: ValueError if word empty in should_challenge
    """

    # Algorithm constants
    CHALLENGE_THRESHOLD = 0.6
    INATTENTION_PROBABILITY = 0.03
    SECOND_GUESS_PROBABILITY = 0.02
    NOISE_BOUND = 0.08

    # Phonetic weights
    BIGRAM_WEIGHT = 0.6
    VOWEL_WEIGHT = 0.2
    CONSONANT_CLUSTER_WEIGHT = 0.2

    # Adjustment weights
    SCORE_ADJ_WEIGHT = 0.15
    GAME_ADJ_WEIGHT = 0.15

    # Length adjustments
    LENGTH_ADJ = {
        1: -0.20,
        2: -0.20,
        3: -0.10,
        4: 0.0,
        5: 0.0,
        6: 0.0,
        7: 0.0,
    }
    LENGTH_ADJ_8_PLUS = 0.05

    def __init__(self, dictionary: set[str]):
        """Initialize engine with dictionary.

        Contract Clauses:
            PRE-ENGINE-1: dictionary must be non-empty set
            POST-ENGINE-1: Builds bigram frequency table
            POST-ENGINE-2: Bigram table normalized
            ERR-ENGINE-1: ValueError if dictionary empty
        """
        # PRE-ENGINE-1: Validate dictionary non-empty
        if not dictionary:
            raise ValueError("PRE-ENGINE-1 violation: dictionary must be non-empty")

        # INV-ENGINE-1: Store dictionary reference (not modified)
        self.dictionary = dictionary

        # POST-ENGINE-1, POST-ENGINE-2: Build and normalize bigram table
        self._build_bigram_table()

    def _build_bigram_table(self):
        """Build bigram frequency table from dictionary.

        Contract Clauses:
            POST-ENGINE-1: Counts bigrams across all dictionary words
            POST-ENGINE-2: Normalizes frequencies (sum to 1.0)
            POST-BIG-3: Computes log bounds (min/max of log10(frequencies))
        """
        import math

        # POST-ENGINE-1: Count bigrams
        bigram_counts = Counter()
        for word in self.dictionary:
            word_lower = word.lower()
            for i in range(len(word_lower) - 1):
                bigram = word_lower[i:i+2]
                bigram_counts[bigram] += 1

        # POST-ENGINE-2: Normalize to probabilities
        total = sum(bigram_counts.values()) or 1  # Avoid division by zero
        self.bigram_freq = {bg: count / total for bg, count in bigram_counts.items()}

        # POST-BIG-3: Compute log bounds for normalization
        if self.bigram_freq:
            log_values = [math.log10(f) for f in self.bigram_freq.values()]
            self.bigram_log_min = min(log_values)
            self.bigram_log_max = max(log_values)
        else:
            self.bigram_log_min = 0.0
            self.bigram_log_max = 0.0

    def compute_phonetic_plausibility(self, word: str) -> float:
        """Compute phonetic plausibility score for word.

        Contract Clauses:
            POST-ENGINE-3: Returns 0.0-1.0 score
            POST-ENGINE-3.1: Single char → 0.5
            POST-ENGINE-3.2: Bigram avg (60%) + vowel ratio (20%) + consonant cluster (20%)
            ERR-ENGINE-2: ValueError if word empty
        """
        # ERR-ENGINE-2: Validate word non-empty
        if not word:
            raise ValueError("ERR-ENGINE-2 violation: word must be non-empty")

        word_lower = word.lower()

        # POST-ENGINE-3.1: Single char → 0.5
        if len(word_lower) == 1:
            return 0.5

        # POST-ENGINE-3.2: Bigram frequency average (60%)
        bigrams = [word_lower[i:i+2] for i in range(len(word_lower) - 1)]
        bigram_scores = [self.bigram_freq.get(bg, 0.0) for bg in bigrams]
        avg_bigram = sum(bigram_scores) / len(bigram_scores) if bigram_scores else 0.0

        # Normalize bigram score to 0-1 range (assuming max freq ~0.05)
        bigram_component = min(avg_bigram * 20, 1.0) * self.BIGRAM_WEIGHT

        # POST-ENGINE-3.2: Vowel ratio (20%)
        vowels = set('aeiou')
        vowel_count = sum(1 for c in word_lower if c in vowels)
        vowel_ratio = vowel_count / len(word_lower)
        # Ideal vowel ratio is 0.3-0.5 (30-50%)
        vowel_component = (1.0 - abs(vowel_ratio - 0.4) * 2) * self.VOWEL_WEIGHT
        vowel_component = max(0.0, vowel_component)

        # POST-ENGINE-3.2: Consonant cluster penalty (20%)
        # Long consonant clusters (3+) reduce plausibility
        max_consonant_run = 0
        current_run = 0
        for c in word_lower:
            if c not in vowels:
                current_run += 1
                max_consonant_run = max(max_consonant_run, current_run)
            else:
                current_run = 0
        # Penalty for runs > 2
        cluster_penalty = max(0, max_consonant_run - 2) * 0.1
        consonant_component = max(0.0, self.CONSONANT_CLUSTER_WEIGHT - cluster_penalty)

        # POST-ENGINE-3: Combine components, clamp to 0.0-1.0
        score = bigram_component + vowel_component + consonant_component
        return max(0.0, min(1.0, score))

    def should_challenge(self, word: str, word_score: int, ai_score: int, human_score: int, threshold: float = 0.6) -> tuple[bool, float, str]:
        """Decide whether to challenge a word.

        Contract Clauses:
            POST-ENGINE-4: Returns (bool, float, str)
            POST-ENGINE-5: Path A (in dictionary) → ~0.03 score, 2% fallthrough
            POST-ENGINE-6: Path B → 0.5 + phonetic + score + game + length + noise
            POST-ENGINE-7: 3% inattention → (False, 0.0, "not paying attention")
            ERR-ENGINE-3: ValueError if word empty
        """
        # ERR-ENGINE-3: Validate word non-empty
        if not word:
            raise ValueError("ERR-ENGINE-3 violation: word must be non-empty")

        word_lower = word.lower()

        # POST-SC-4: Single letters always accepted
        if len(word_lower) == 1:
            return (False, 0.0, "Single letter words automatically accepted")

        # POST-ENGINE-7: 3% inattention probability
        if random.random() < self.INATTENTION_PROBABILITY:
            return (False, 0.0, "AI was not paying attention")

        # POST-ENGINE-5: Path A — word in dictionary
        if word_lower in self.dictionary:
            # ~98% of time: return low challenge score
            if random.random() < (1.0 - self.SECOND_GUESS_PROBABILITY):
                # Dictionary word → very low challenge probability
                base_score = 0.03
                noise = random.uniform(-self.NOISE_BOUND, self.NOISE_BOUND)
                challenge_score = max(0.0, min(1.0, base_score + noise))
                should_chal = challenge_score >= threshold
                reasoning = "Word found in dictionary (low challenge probability)" if not should_chal else "Word in dictionary but score anomaly triggered challenge"
                return (should_chal, challenge_score, reasoning)
            # 2% fall-through to Path B (second-guess valid words)

        # POST-ENGINE-6: Path B — phonetic analysis
        # Base: 0.5 (neutral)
        base = 0.5

        # Phonetic plausibility adjustment
        phonetic_score = self.compute_phonetic_plausibility(word_lower)
        # Invert: low plausibility → higher challenge score
        phonetic_adj = (1.0 - phonetic_score) * 0.3

        # Score adjustment: high-value words → more scrutiny
        score_adj = min(word_score / 25.0, 1.0) * self.SCORE_ADJ_WEIGHT

        # Game state adjustment: AI behind → more aggressive challenges
        deficit = human_score - ai_score
        game_adj = max(0.0, min(1.0, deficit / 100.0)) * self.GAME_ADJ_WEIGHT

        # Length adjustment
        word_len = len(word_lower)
        if word_len >= 8:
            length_adj = self.LENGTH_ADJ_8_PLUS
        else:
            length_adj = self.LENGTH_ADJ.get(word_len, 0.0)

        # Random noise
        noise = random.uniform(-self.NOISE_BOUND, self.NOISE_BOUND)

        # POST-ENGINE-6: Combine adjustments
        challenge_score = base + phonetic_adj + score_adj + game_adj + length_adj + noise
        challenge_score = max(0.0, min(1.0, challenge_score))

        # POST-ENGINE-4: Decision based on threshold
        should_chal = challenge_score >= threshold

        # POST-ENGINE-4: Reasoning
        if word_lower in self.dictionary:
            reasoning = "Word in dictionary but second-guessed due to game state"
        else:
            reasoning = f"Word not in dictionary — phonetic plausibility {phonetic_score:.2f}"

        return (should_chal, challenge_score, reasoning)
