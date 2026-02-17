"""
AI Challenge Decision Engine — CL12 Behavioral Contracts
=========================================================

Authoritative Source: This file is the SINGULAR contract authority (CL12-C)
for the AI Challenge Decision Engine (phonetic plausibility analysis,
multi-factor challenge evaluation, and AI-initiated challenge flow).

Source Requirement: REQ-SCRABBLE-AI-CHALLENGE-001
Manifest: REQUIREMENT_MANIFEST_AI_CHALLENGE.md

Contract Authority Chain:
    REQUIREMENT_MANIFEST_AI_CHALLENGE.md
        -> contracts/ai_challenge_contract.py (THIS FILE)
            -> tests/test_ai_challenge.py
                -> challenge_engine.py (NEW)
                   + app.py (MODIFIED — play_word AI challenge integration)
                   + templates/index.html (MODIFIED — AI challenge animation)

Dependency: contracts/challenge_contract.py
    This contract AMENDS INV-CH-6 from "Challenge is human-only"
    to "Both players can challenge." All other challenge contracts
    remain unchanged.

Revision History:
    2026-02-15: AI Challenge Decision Engine contracts from /design-by-contract
"""

import math


# ===========================================================================
# ALGORITHM CONSTANTS (from approved deep-thinker design)
# ===========================================================================

CHALLENGE_THRESHOLD = 0.6
INATTENTION_PROBABILITY = 0.03  # 3% chance AI skips challenge
SECOND_GUESS_PROBABILITY = 0.02  # 2% chance AI doubts known word
NOISE_BOUND = 0.08  # uniform(-0.08, +0.08)

# Phonetic plausibility component weights (must sum to 1.0)
WEIGHT_BIGRAM = 0.6
WEIGHT_VOWEL = 0.2
WEIGHT_CLUSTER = 0.2

# Factor adjustment ranges
PHONETIC_ADJ_MAX = 0.3   # (1 - plausibility) * 0.3 (AMENDED from 0.4 to match implementation)
SCORE_ADJ_MAX = 0.15     # min(word_score/25, 1) * 0.15
GAME_ADJ_MAX = 0.15      # clamp(deficit/100, 0, 1) * 0.15
SCORE_NORMALIZER = 25     # word_score divided by this
DEFICIT_NORMALIZER = 100   # score deficit divided by this

# Length adjustments (step function)
LENGTH_ADJ = {
    "short_2": -0.20,   # len <= 2
    "short_3": -0.10,   # len == 3
    "medium":   0.00,   # 4 <= len <= 7
    "long":     0.05,   # len >= 8
}


# ===========================================================================
# CONTRACT: ChallengeDecisionEngine.__init__
# ===========================================================================

def init_contract():
    """
    ChallengeDecisionEngine.__init__(self, dictionary: set[str])

    Initialize the AI challenge decision engine with a dictionary
    and precompute bigram frequency table for phonetic analysis.

    PRE-INIT-1: dictionary is a non-empty set.
        Rationale: Empty dictionary produces degenerate bigram table.

    PRE-INIT-2: dictionary contains lowercase alphabetic strings.
        Rationale: Bigram analysis assumes lowercase letters a-z.

    POST-INIT-1: self.dictionary is the same set object (reference, not copy).
        Rationale: Memory efficiency — dictionary is ~190K words.

    POST-INIT-2: self.bigram_freq is a dict mapping 2-char strings to floats.
        All values are in (0.0, 1.0) and sum to approximately 1.0.
        Rationale: Normalized frequency distribution for phonetic scoring.

    POST-INIT-3: self.bigram_log_min < self.bigram_log_max.
        Both are finite float values (not inf, not nan).
        Rationale: Log bounds needed for normalization in phonetic scoring.

    POST-INIT-4: len(self.bigram_freq) > 0.
        Rationale: Any non-empty dictionary produces at least one bigram.

    SEQ-INIT-1: __init__ MUST call _build_bigram_table()
        DURING construction, AFTER storing dictionary reference.
        Source: REQ-SCRABBLE-AI-CHALLENGE-001, SEQ-AIC-1, IP-AIC-1.

    ERRORS-INIT-1: If dictionary is empty, raises ValueError.
        Rationale: Fail fast rather than produce degenerate engine.
    """
    pass


# ===========================================================================
# CONTRACT: ChallengeDecisionEngine._build_bigram_table
# ===========================================================================

def build_bigram_table_contract():
    """
    ChallengeDecisionEngine._build_bigram_table(self)

    Internal method: count all consecutive letter pairs across dictionary,
    normalize to relative frequencies, compute log10 bounds.

    PRE-BIG-1: self.dictionary is populated (non-empty set).
        Rationale: Called by __init__ after dictionary stored.

    POST-BIG-1: self.bigram_freq contains entries for every unique
        consecutive letter pair found in dictionary words.
        Each value = count(bigram) / total_bigrams.
        Rationale: Normalized frequency for phonetic scoring.

    POST-BIG-2: For any bigram bg in self.bigram_freq:
        0.0 < self.bigram_freq[bg] < 1.0.
        Rationale: No bigram has zero frequency (it wouldn't be in dict)
        or 100% frequency (impossible with >1 unique bigram).

    POST-BIG-3: self.bigram_log_min == min(log10(f) for f in bigram_freq.values())
        self.bigram_log_max == max(log10(f) for f in bigram_freq.values())
        Rationale: Bounds for linear normalization in phonetic scoring.

    INV-BIG-1: self.dictionary is not modified.
        Rationale: Build is read-only over dictionary.

    INV-BIG-2: Method is idempotent — calling twice produces same result.
        Rationale: No external state dependency.
    """
    pass


# ===========================================================================
# CONTRACT: ChallengeDecisionEngine.compute_phonetic_plausibility
# ===========================================================================

def compute_phonetic_plausibility_contract():
    """
    ChallengeDecisionEngine.compute_phonetic_plausibility(self, word: str) -> float

    Score how "English-sounding" a word is, from 0.0 (gibberish) to 1.0
    (natural English). Uses three weighted components:
    - Bigram frequency average (60%)
    - Vowel ratio penalty (20%)
    - Consonant cluster penalty (20%)

    PRE-PHON-1: word is a non-empty string of lowercase alphabetic characters.
        Rationale: Bigram lookup requires lowercase; non-alpha chars undefined.

    POST-PHON-1: Returns float in range [0.0, 1.0] inclusive.
        Rationale: Normalized score for use in challenge formula.

    POST-PHON-2: For single-character words (len == 1), returns 0.5.
        Rationale: No bigrams possible — neutral default.

    POST-PHON-3: Words with common English bigrams (e.g., "the", "and", "tion")
        score higher than words with rare bigrams (e.g., "zxq", "pgm").
        Specifically: compute_phonetic_plausibility("the") >
        compute_phonetic_plausibility("zxq").
        Rationale: Core purpose of the function.

    POST-PHON-4: Bigram component weight is exactly 0.6 of the total score.
        Vowel ratio component weight is exactly 0.2.
        Consonant cluster component weight is exactly 0.2.
        Rationale: INV-AIC-8 from manifest.

    POST-PHON-5: Vowel ratio scoring (triangle centered at 0.4):
        vowel_score = max(0, (1.0 - abs(vowel_ratio - 0.4) * 2)) * WEIGHT_VOWEL
        AMENDED from piecewise [0.25, 0.55] to triangle function.
        Rationale: Simpler implementation, English words center around 40% vowels.

    POST-PHON-6: Consonant cluster scoring (linear decay for runs > 2):
        cluster_penalty = max(0, max_consonant_run - 2) * 0.1
        consonant_score = max(0.0, WEIGHT_CLUSTER - cluster_penalty)
        AMENDED from discrete step function to linear decay.
        Rationale: Smoother scoring curve, equivalent effect for gameplay.

    INV-PHON-1: Function is pure — no side effects, no state modification.
        Same input always produces same output.
        Rationale: Used inside should_challenge; must be predictable.

    INV-PHON-2: self.bigram_freq is not modified.
        Rationale: Read-only lookup table.

    ERRORS-PHON-1: Empty string raises ValueError.
        Rationale: Fail fast on invalid input.
    """
    pass


# ===========================================================================
# CONTRACT: ChallengeDecisionEngine.should_challenge
# ===========================================================================

def should_challenge_contract():
    """
    ChallengeDecisionEngine.should_challenge(
        self,
        word: str,
        word_score: int,
        ai_score: int,
        human_score: int,
        threshold: float = CHALLENGE_THRESHOLD
    ) -> tuple[bool, float, str]

    Decide whether the AI should challenge the human's word.
    Two-path gate model:
    - Path A: word IS in dictionary → almost never challenge
    - Path B: word NOT in dictionary → multi-factor evaluation

    PRE-SC-1: word is a non-empty string.
        Rationale: Empty word should not reach this function.

    PRE-SC-2: word_score >= 0.
        Rationale: Scrabble scores are non-negative.

    PRE-SC-3: ai_score >= 0 and human_score >= 0.
        Rationale: Scores start at 0 and increase (except challenge reversals
        which can make human_score negative, but that's handled).
        AMENDMENT: human_score MAY be negative after prior challenge reversals.
        ai_score is always >= 0.

    POST-SC-1: Returns tuple of exactly 3 elements:
        (should_challenge: bool, challenge_score: float, reasoning: str).
        Rationale: Structured return for logging and frontend display.

    POST-SC-2: challenge_score is in [0.0, 1.0] inclusive.
        Rationale: Clamped score for consistent threshold comparison.

    POST-SC-3: should_challenge == (challenge_score >= threshold).
        Rationale: Boolean is derived from score, not independent.
        Exception: "not paying attention" returns (False, 0.0, ...) regardless.

    POST-SC-4: For single-letter words (len <= 1):
        returns (False, 0.0, "Single letter -- always accepted").
        Rationale: All single letters are valid in Scrabble.

    POST-SC-5 (PATH A): If word IS in self.dictionary AND not second-guessing:
        challenge_score < 0.1 (near zero).
        should_challenge == False (with >98% probability).
        Rationale: AI trusts its vocabulary. INV-AIC-2.

    POST-SC-6 (PATH B — phonetic adjustment):
        phonetic_adj = (1.0 - phonetic_plausibility) * 0.3.
        AMENDED from 0.4 to 0.3 to match implementation.
        Range: [0.0, 0.3].
        Rationale: Gibberish gets high suspicion boost.

    POST-SC-7 (PATH B — score adjustment):
        score_adj = min(word_score / 25.0, 1.0) * 0.15.
        Range: [0.0, 0.15].
        Rationale: High-scoring words are more worth challenging.

    POST-SC-8 (PATH B — game pressure adjustment):
        deficit = human_score - ai_score.
        game_adj = max(0.0, min(1.0, deficit / 100.0)) * 0.15.
        Range: [0.0, 0.15].
        When AI is winning (deficit <= 0): game_adj == 0.0.
        Rationale: INV-AIC-5 — losing AI is more aggressive.

    POST-SC-9 (PATH B — length adjustment):
        len <= 2: -0.20
        len == 3: -0.10
        4 <= len <= 7: 0.0
        len >= 8: +0.05
        Rationale: Short unknown words get benefit of doubt.

    POST-SC-10 (PATH B — noise):
        noise is drawn from uniform(-0.08, +0.08).
        Rationale: INV-AIC-10 — human-like unpredictability.

    POST-SC-11 (PATH B — formula):
        challenge_score = clamp(0.5 + phonetic_adj + score_adj
                               + game_adj + length_adj + noise, 0.0, 1.0).
        Rationale: Base 0.5 suspicion + factor adjustments.

    INV-SC-1: self.dictionary is not modified.
        Rationale: Read-only membership check.

    INV-SC-2: game_state is NOT passed to this function.
        Scores passed as individual ints — engine has no access to
        game_state internals.
        Rationale: Separation of concerns — engine is pure logic.

    INV-SC-3 (INATTENTION): With probability INATTENTION_PROBABILITY (0.03),
        function returns (False, 0.0, "AI was not paying attention")
        regardless of all other factors.
        Rationale: INV-AIC-11 — fun mechanic.

    INV-SC-4 (SECOND_GUESS): With probability SECOND_GUESS_PROBABILITY (0.02),
        a word that IS in the dictionary falls through to Path B evaluation.
        Rationale: INV-AIC-12 — rare personality quirk.

    ERRORS-SC-1: Empty string raises ValueError.
        Rationale: Fail fast on invalid input.
    """
    pass


# ===========================================================================
# CONTRACT: reverse_human_play (app.py helper)
# ===========================================================================

def reverse_human_play_contract():
    """
    reverse_human_play(
        game_state: dict,
        word: str,
        word_score: int
    ) -> None

    Reverse a human word play after successful AI challenge.
    Undoes scoring and returns played tiles to bag. Human LOSES their
    played tiles as penalty (they do NOT return to rack). Human keeps
    any newly-drawn tiles.

    AMENDMENT (2026-02-15): Per user directive, rack restoration is
    explicitly NOT a requirement. "Losing your tiles is part of the penalty.
    They go back in the bag." Removed: POST-REV-3, POST-REV-4, POST-REV-6,
    POST-REV-7, ERRORS-REV-1, PRE-REV-2, PRE-REV-3.

    PRE-REV-1: game_state["human_score"] >= word_score
        OR game_state["human_score"] < word_score (score goes negative).
        AMENDMENT: human_score MAY go negative. INV-AIC-14.
        Rationale: Score reversal is unconditional.

    PRE-REV-4: word appears in the last entry of game_state["word_history"]
        where player == "human".
        Rationale: We're reversing the most recent human play.

    POST-REV-1: game_state["human_score"] == old_human_score - word_score.
        Rationale: Exact score reversal. INV-AIC-14.

    POST-REV-2: All tiles in word (uppercased) are added to game_state["bag"].
        For each letter in word: bag[letter] incremented by 1.
        Rationale: INV-AIC-13 — tiles to BAG as penalty. Human does NOT
        get tiles back on rack.

    POST-REV-5: The most recent human entry in game_state["word_history"]
        is updated: challenged=True, challenge_result="bogus".
        Rationale: Word history reflects the challenge outcome.

    INV-REV-1: Total tiles in system (bag + all racks) INCREASES by len(word).
        Rationale: Played tiles (already consumed from rack during play) are
        added to bag. Human keeps any drawn tiles. Net effect: bag gains
        len(word) tiles. AMENDED 2026-02-15 per actual game mechanics.

    INV-REV-2: AI score unchanged.
        Rationale: Only human's play is reversed.

    INV-REV-3: AI rack unchanged.
        Rationale: Only human's play is reversed.
    """
    pass


# ===========================================================================
# CONTRACT: play_word() AI Challenge Integration (AMENDMENT)
# ===========================================================================

def play_word_ai_challenge_contract():
    """
    play_word() — AMENDED with AI Challenge Decision

    After human word is scored and recorded (existing flow, lines 403-436),
    and BEFORE execute_ai_turn (existing line 440), the AI evaluates
    whether to challenge the human's word.

    SEQ-PLAY-AIC-1: play_word() MUST call engine.should_challenge()
        AFTER human word scored and added to word_history,
        BEFORE execute_ai_turn().
        Source: REQ-SCRABBLE-AI-CHALLENGE-001, SEQ-AIC-2, IP-AIC-2.

    SEQ-PLAY-AIC-2: IF should_challenge returns True,
        play_word() MUST call check_dictionary_api(word).
        Source: SEQ-AIC-3, IP-AIC-3.

    SEQ-PLAY-AIC-3: IF check_dictionary_api returns (404, None) [bogus],
        play_word() MUST call reverse_human_play() BEFORE execute_ai_turn().
        Source: SEQ-AIC-4, IP-AIC-4.

    SEQ-PLAY-AIC-4: IF check_dictionary_api returns (200, definition) [valid],
        play_word() MUST skip execute_ai_turn() entirely.
        Source: SEQ-AIC-6.

    SEQ-PLAY-AIC-5: IF check_dictionary_api returns error/timeout,
        play_word() MUST proceed with execute_ai_turn() normally.
        Source: SEQ-AIC-5 (inconclusive = normal flow).

    POST-PLAY-AIC-1: Response JSON includes "ai_challenge" object:
        {
            "challenged": bool,
            "outcome": "valid" | "bogus" | "error" | null,
            "word": str | null,
            "definition": str | null,
            "challenge_score": float | null,
            "reasoning": str | null,
        }
        When AI did not challenge: challenged=False, all others null.
        Rationale: Frontend needs this for animation. IP-AIC-5.

    POST-PLAY-AIC-2: When AI challenge succeeds (bogus):
        - human_score decreased by word_score
        - word in word_history marked challenged/bogus
        - tiles returned to bag
        - AI plays normally (ai_word in response)
        Rationale: INV-AIC-3, INV-AIC-5, INV-AIC-13.

    POST-PLAY-AIC-3: When AI challenge fails (valid):
        - human word stands (no score change)
        - word in word_history marked challenged/valid with definition
        - AI turn skipped (no ai_word in response)
        - message indicates AI lost its turn
        Rationale: INV-AIC-4.

    POST-PLAY-AIC-4: When AI challenge inconclusive (error):
        - No state change from challenge
        - AI plays normally
        - message indicates inconclusive
        Rationale: INV-AIC-6.

    POST-PLAY-AIC-5: When AI does not challenge:
        - Normal flow: execute_ai_turn as before
        - ai_challenge.challenged == False
        Rationale: Default path unchanged.

    INV-PLAY-AIC-1: Existing human challenge mechanic (/api/challenge)
        is UNCHANGED and continues to work.
        Rationale: Completion Promise #9.

    INV-PLAY-AIC-2: AI challenge does NOT use /api/challenge endpoint.
        It is handled inline within /api/play-word.
        Rationale: Different trigger (automatic vs manual).
    """
    pass


# ===========================================================================
# CONTRACT: Frontend AI Challenge Animation (UX)
# ===========================================================================

def frontend_ai_challenge_contract():
    """
    Frontend AI Challenge Animation — UX Behavioral Contract

    UX-AIC-1: When response contains ai_challenge.challenged == True,
        frontend MUST show a "thinking" animation (1-2 seconds) before
        revealing the challenge result.
        Rationale: INV-AIC-15 — makes AI feel like it's deliberating.

    UX-AIC-2: When AI challenge outcome == "valid" (AI failed):
        - Show message: "AI challenged '{word}' — it's valid! AI loses its turn."
        - Show definition (if available)
        - Mark word in history with "Valid" badge (green)
        - Do NOT show AI word play animation (AI lost turn)
        - Re-enable human controls immediately
        Rationale: INV-AIC-4 — failed challenge = lost turn.

    UX-AIC-3: When AI challenge outcome == "bogus" (AI succeeded):
        - Show message: "AI challenged '{word}' — bogus! {score} points reversed."
        - Mark word in history with "Bogus" badge + strikethrough
        - Update displayed scores
        - Show AI word play animation (AI plays normally after)
        Rationale: INV-AIC-5 — successful challenge + normal AI turn.

    UX-AIC-4: When AI challenge outcome == "error" (inconclusive):
        - Show brief message: "AI challenge inconclusive"
        - Proceed with AI word play animation normally
        Rationale: INV-AIC-6 — no state change.

    UX-AIC-5: When ai_challenge.challenged == False (AI didn't challenge):
        - No challenge animation
        - Proceed directly to AI word play animation
        Rationale: Normal flow, no UX change.

    UX-AIC-6: During AI challenge animation, ALL controls MUST be disabled.
        Rationale: Prevent human interaction during AI evaluation.

    UX-AIC-7: Challenge animation duration: 1500ms thinking + 500ms result.
        Rationale: Long enough to feel deliberate, short enough not to annoy.

    UX-AIC-8: AI challenge result uses textContent (not innerHTML) for
        all server-provided strings (word, definition).
        Rationale: XSS prevention (from AI Panel finding on prior task).
    """
    pass


# ===========================================================================
# CONTRACT AMENDMENT: challenge_contract.py INV-CH-6
# ===========================================================================

def inv_ch_6_amendment():
    """
    AMENDMENT to contracts/challenge_contract.py INV-CH-6

    BEFORE (original):
        INV-CH-6: Challenge is human-only. AI MUST NEVER challenge.
            Rationale: REQ Zone 3 resolution ("AI is never wrong").

    AFTER (amended):
        INV-CH-6: Both players can challenge.
            - Human challenges via /api/challenge (existing, unchanged).
            - AI challenges inline during /api/play-word (new).
            Rationale: REQ-SCRABBLE-AI-CHALLENGE-001 — game balance
            requires AI to challenge human bluffs.

    CASCADING CHANGES:
        PRE-CH-2: "It MUST be the human player's turn" — UNCHANGED.
            The /api/challenge endpoint is still human-only.
            AI challenge uses a different path (inline in play_word).

        UX-CH-5: "Challenge button MUST be DISABLED during AI turn" — UNCHANGED.
            Human challenge button behavior is not affected by AI challenges.

    Rationale: INV-AIC-16 from REQUIREMENT_MANIFEST_AI_CHALLENGE.md.
    """
    pass


# ===========================================================================
# CLAUSE ID INDEX
# ===========================================================================
#
# ChallengeDecisionEngine.__init__:
# PRE-INIT-1:     dictionary non-empty
# PRE-INIT-2:     dictionary lowercase alphabetic
# POST-INIT-1:    dictionary stored by reference
# POST-INIT-2:    bigram_freq populated
# POST-INIT-3:    log bounds valid
# POST-INIT-4:    bigram_freq non-empty
# SEQ-INIT-1:     __init__ calls _build_bigram_table
# ERRORS-INIT-1:  empty dictionary raises ValueError
#
# _build_bigram_table:
# PRE-BIG-1:      dictionary populated
# POST-BIG-1:     bigram frequencies normalized
# POST-BIG-2:     frequencies in (0, 1)
# POST-BIG-3:     log bounds correct
# INV-BIG-1:      dictionary not modified
# INV-BIG-2:      idempotent
#
# compute_phonetic_plausibility:
# PRE-PHON-1:     word non-empty lowercase alpha
# POST-PHON-1:    returns [0.0, 1.0]
# POST-PHON-2:    single char returns 0.5
# POST-PHON-3:    common bigrams > rare bigrams
# POST-PHON-4:    weights 0.6/0.2/0.2
# POST-PHON-5:    vowel ratio scoring
# POST-PHON-6:    consonant cluster scoring
# INV-PHON-1:     pure function
# INV-PHON-2:     bigram_freq not modified
# ERRORS-PHON-1:  empty string raises ValueError
#
# should_challenge:
# PRE-SC-1:       word non-empty
# PRE-SC-2:       word_score >= 0
# PRE-SC-3:       score constraints
# POST-SC-1:      returns 3-tuple
# POST-SC-2:      challenge_score in [0, 1]
# POST-SC-3:      bool derived from score >= threshold
# POST-SC-4:      single letter always False
# POST-SC-5:      Path A — dictionary words not challenged
# POST-SC-6:      phonetic adjustment range
# POST-SC-7:      score adjustment range
# POST-SC-8:      game pressure adjustment
# POST-SC-9:      length adjustment
# POST-SC-10:     noise range
# POST-SC-11:     formula
# INV-SC-1:       dictionary not modified
# INV-SC-2:       no game_state access
# INV-SC-3:       inattention mechanic
# INV-SC-4:       second-guess mechanic
# ERRORS-SC-1:    empty string raises ValueError
#
# reverse_human_play (AMENDED 2026-02-15 — rack restoration removed per user):
# PRE-REV-1:      score reversal unconditional
# PRE-REV-2:      REMOVED (word_tiles param eliminated)
# PRE-REV-3:      REMOVED (drawn_tiles param eliminated)
# PRE-REV-4:      word in word_history
# POST-REV-1:     score decreased
# POST-REV-2:     played tiles to bag (penalty — NOT returned to rack)
# POST-REV-3:     REMOVED (drawn tiles stay with human)
# POST-REV-4:     REMOVED (no rack restoration — tile loss IS the penalty)
# POST-REV-5:     word_history updated
# POST-REV-6:     REMOVED (tiles_played not decremented)
# POST-REV-7:     REMOVED (last_word handled by execute_ai_turn)
# INV-REV-1:      total tiles increases by word length (AMENDED)
# INV-REV-2:      AI score unchanged
# INV-REV-3:      AI rack unchanged
# ERRORS-REV-1:   REMOVED (no rack operations)
#
# play_word() amendment:
# SEQ-PLAY-AIC-1: should_challenge after score, before AI turn
# SEQ-PLAY-AIC-2: check_dictionary_api if challenge
# SEQ-PLAY-AIC-3: reverse_human_play if bogus
# SEQ-PLAY-AIC-4: skip AI turn if valid
# SEQ-PLAY-AIC-5: normal AI turn if error
# POST-PLAY-AIC-1: ai_challenge in response
# POST-PLAY-AIC-2: bogus outcome effects
# POST-PLAY-AIC-3: valid outcome effects
# POST-PLAY-AIC-4: error outcome effects
# POST-PLAY-AIC-5: no-challenge default
# INV-PLAY-AIC-1: existing human challenge unchanged
# INV-PLAY-AIC-2: AI challenge is inline, not via /api/challenge
#
# Frontend UX:
# UX-AIC-1:       thinking animation on challenge
# UX-AIC-2:       valid outcome UX
# UX-AIC-3:       bogus outcome UX
# UX-AIC-4:       error outcome UX
# UX-AIC-5:       no-challenge UX
# UX-AIC-6:       controls disabled during animation
# UX-AIC-7:       animation timing
# UX-AIC-8:       XSS-safe textContent
#
# Amendment:
# INV-CH-6:       Updated from "human-only" to "both players"
