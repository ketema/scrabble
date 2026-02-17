"""
Scrabble Word Game Engine — CL12 Behavioral Contracts
=====================================================

Authoritative Source: This file is the SINGULAR contract authority (CL12-C)
for the Scrabble game engine.

Source Requirement: REQ-SCRABBLE-001
Manifest: REQUIREMENT_MANIFEST.md

Contract Authority Chain:
    REQUIREMENT_MANIFEST.md
        -> contracts/scrabble_contract.py (THIS FILE)
            -> tests/test_scrabble.py
                -> scrabble.py

Revision History:
    2026-02-13: Task 1 — Word Scoring contracts (score_word, LETTER_POINTS)
    2026-02-13: Task 2 — Random Tile Drawing contracts (draw_random_tiles)
    2026-02-13: Task 3 — Bag-Based Tile Drawing contracts (create_bag, draw_from_bag)
    2026-02-13: Task 4 — Find Valid Word contracts (load_dictionary, find_valid_word)
"""

# =============================================================================
# DOMAIN CONSTANTS (Contractual — values are part of the specification)
# =============================================================================

# CONST-1: Letter point values per Scrabble rules.
# Source: REQ-SCRABBLE-001 Appendix A
# INV-01: This mapping MUST NOT change at runtime.
LETTER_POINTS = {
    "a": 1, "b": 3, "c": 3, "d": 2, "e": 1, "f": 4, "g": 2, "h": 4,
    "i": 1, "j": 8, "k": 5, "l": 1, "m": 3, "n": 1, "o": 1, "p": 3,
    "q": 10, "r": 1, "s": 1, "t": 1, "u": 1, "v": 4, "w": 4, "x": 8,
    "y": 4, "z": 10,
}

# CONST-1-VERIFY: Exactly 26 keys (a-z), all values are positive integers.
assert len(LETTER_POINTS) == 26, "CONST-1 violation: must have exactly 26 letter mappings"
assert all(isinstance(v, int) and v > 0 for v in LETTER_POINTS.values()), \
    "CONST-1 violation: all point values must be positive integers"


# =============================================================================
# TASK 1: WORD SCORING — score_word()
# =============================================================================

def score_word_contract():
    """
    Contract for: score_word(word: str) -> int

    Computes the Scrabble score for a word by summing the point value
    of each letter.

    Source: REQ-SCRABBLE-001, Task 1
    Manifest Invariants: INV-01, INV-02, INV-09, INV-10

    --- PRECONDITIONS ---

    PRE-SCORE-1: word MUST be a string (type constraint).
        Rationale: Function accepts string input only.

    PRE-SCORE-2: Every character in word MUST be an ASCII alphabetic
        letter (a-z or A-Z). If word is empty string, this is trivially true.
        Rationale: Only letters A-Z have defined point values. Non-alphabetic
        characters have no defined score and indicate caller error.

    --- POSTCONDITIONS ---

    POST-SCORE-1: Return value MUST equal the sum of LETTER_POINTS[c.lower()]
        for each character c in word.
        Rationale: This is the core scoring rule — each letter contributes
        its individual point value, and the word score is the arithmetic sum.

    POST-SCORE-2: If word is the empty string, return value MUST be 0.
        Rationale: Sum of zero elements is 0 (additive identity).

    POST-SCORE-3: Return value MUST be >= 0.
        Rationale: All letter point values are positive; sum of positives >= 0.
        Derivable from POST-SCORE-1 + CONST-1 but stated explicitly for
        test traceability (INV-09).

    --- INVARIANTS ---

    INV-SCORE-1: LETTER_POINTS MUST NOT be modified by score_word.
        Rationale: Scoring rules are game constants (INV-01).

    INV-SCORE-2: score_word MUST be deterministic — identical input word
        MUST always produce identical output score.
        Rationale: Scoring has no randomness or state dependency (INV-02).

    INV-SCORE-3: score_word MUST be case-insensitive — score_word("ABC")
        MUST equal score_word("abc") MUST equal score_word("aBc").
        Rationale: Letter identity is case-independent (INV-10).

    INV-SCORE-4: score_word is a pure function — no side effects, no I/O,
        no mutation of any state.
        Rationale: Scoring is a computation, not an action.

    --- ERRORS ---

    ERR-SCORE-1: MUST raise ValueError if word contains any character that
        is not an ASCII alphabetic letter (a-z, A-Z).
        Rationale: Non-alphabetic characters have no defined point value.
        Silent acceptance would produce incorrect scores. Propagated to caller.

    ERR-SCORE-2: MUST raise TypeError if word is not a string.
        Rationale: Type safety. Propagated to caller.

    --- VERIFICATION EXAMPLES ---

    These are contractual test vectors — exact values, not approximations.

        score_word("GUARDIAN") == 10
        score_word("guardian") == 10
        score_word("GuArDiAn") == 10
        score_word("QUIZ") == 22
        score_word("THE") == 6
        score_word("EXERCISE") == 17
        score_word("CODING") == 10
        score_word("") == 0
        score_word("A") == 1
        score_word("Z") == 10
        score_word("Q") == 10
        score_word("K") == 5
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CLAUSE ID SUMMARY (for CL12-E test traceability)
# =============================================================================
#
# PRE-SCORE-1:  word is a string
# PRE-SCORE-2:  word contains only ASCII alphabetic characters
# POST-SCORE-1: return == sum(LETTER_POINTS[c.lower()] for c in word)
# POST-SCORE-2: score_word("") == 0
# POST-SCORE-3: return >= 0
# INV-SCORE-1:  LETTER_POINTS unchanged after call
# INV-SCORE-2:  deterministic (same input -> same output)
# INV-SCORE-3:  case-insensitive
# INV-SCORE-4:  pure function (no side effects)
# ERR-SCORE-1:  ValueError for non-alphabetic characters
# ERR-SCORE-2:  TypeError for non-string input
# CONST-1:      LETTER_POINTS has exactly 26 entries, all positive int


# =============================================================================
# TASK 2: RANDOM TILE DRAWING — draw_random_tiles()
# =============================================================================

# CONST-2: The English alphabet (A-Z), 26 letters.
# Used as the sampling domain for uniform random tile drawing.
ALPHABET = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
assert len(ALPHABET) == 26, "CONST-2 violation: must have exactly 26 letters"


def draw_random_tiles_contract():
    """
    Contract for: draw_random_tiles(n: int = 7) -> list[str]

    Draws n tiles chosen uniformly at random from the English alphabet (A-Z).
    Each draw is independent — letters CAN repeat. This is NOT weighted by
    tile distribution (see Task 3 draw_from_bag for weighted drawing).

    Source: REQ-SCRABBLE-001, Task 2
    Manifest State Transition: No tiles -> Rack of 7 letter tiles

    --- PRECONDITIONS ---

    PRE-DRAW-1: n MUST be an integer.
        Rationale: Tile count must be a whole number.

    PRE-DRAW-2: n MUST be >= 0.
        Rationale: Cannot draw a negative number of tiles.

    --- POSTCONDITIONS ---

    POST-DRAW-1: Return value MUST be a list of exactly n strings.
        Rationale: Caller requests n tiles and must receive exactly n.

    POST-DRAW-2: Each element in the returned list MUST be a single
        uppercase ASCII letter (A-Z).
        Rationale: Scrabble tiles are uppercase letters. Each tile is
        exactly one character from the 26-letter English alphabet.

    POST-DRAW-3: Each element MUST be drawn from a uniform distribution
        over the 26 letters A-Z. Over a large sample, each letter should
        appear with approximately equal frequency (1/26 ~ 3.85%).
        Rationale: Task 2 specifies "chosen randomly from the English
        alphabet" — uniform random, not weighted by tile distribution.
        NOTE: This is a statistical property, not exact per-call.
        Testing uses chi-squared goodness-of-fit over many draws.

    POST-DRAW-4: If n == 0, return value MUST be an empty list [].
        Rationale: Drawing zero tiles yields no tiles.

    --- INVARIANTS ---

    INV-DRAW-1: draw_random_tiles is stateless — it does not modify
        any external state. No bag, no counter, no side effects.
        Rationale: Uniform random drawing has no memory between calls.

    INV-DRAW-2: Each call is independent — the output of one call
        MUST NOT influence the output of subsequent calls.
        Rationale: No shared state between invocations.

    INV-DRAW-3: The default value of n MUST be 7.
        Rationale: Standard Scrabble rack size is 7 tiles.

    --- ERRORS ---

    ERR-DRAW-1: MUST raise TypeError if n is not an integer.
        Rationale: Type safety. Float, string, etc. are invalid.
        Propagated to caller.

    ERR-DRAW-2: MUST raise ValueError if n < 0.
        Rationale: Negative tile count is nonsensical.
        Propagated to caller.

    --- VERIFICATION EXAMPLES ---

    These are behavioral properties, not exact values (randomness).

        len(draw_random_tiles()) == 7          # default n=7
        len(draw_random_tiles(7)) == 7
        len(draw_random_tiles(1)) == 1
        len(draw_random_tiles(0)) == 0
        all(c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" for c in draw_random_tiles())
        all(len(c) == 1 for c in draw_random_tiles())

    Statistical (over 10,000 draws):
        chi_squared(observed_frequencies, expected=1/26) < critical_value
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CLAUSE ID SUMMARY — TASK 2 (for CL12-E test traceability)
# =============================================================================
#
# PRE-DRAW-1:   n is an integer
# PRE-DRAW-2:   n >= 0
# POST-DRAW-1:  len(result) == n
# POST-DRAW-2:  each element is single uppercase letter A-Z
# POST-DRAW-3:  uniform distribution over 26 letters (statistical)
# POST-DRAW-4:  draw_random_tiles(0) == []
# INV-DRAW-1:   stateless, no side effects
# INV-DRAW-2:   calls are independent
# INV-DRAW-3:   default n == 7
# ERR-DRAW-1:   TypeError for non-integer n
# ERR-DRAW-2:   ValueError for n < 0
# CONST-2:      ALPHABET has exactly 26 uppercase letters A-Z


# =============================================================================
# TASK 3: BAG-BASED TILE DRAWING — create_bag(), draw_from_bag()
# =============================================================================

# CONST-3: Tile distribution per Scrabble rules (98 tiles total).
# Source: REQ-SCRABBLE-001 Appendix A
# INV-03: This mapping MUST NOT change at runtime.
TILE_DISTRIBUTION = {
    "A": 9, "B": 2, "C": 2, "D": 4, "E": 12, "F": 2, "G": 3, "H": 2,
    "I": 9, "J": 1, "K": 1, "L": 4, "M": 2, "N": 6, "O": 8, "P": 2,
    "Q": 1, "R": 6, "S": 4, "T": 6, "U": 4, "V": 2, "W": 2, "X": 1,
    "Y": 2, "Z": 1,
}

# CONST-3-VERIFY: Exactly 26 keys (A-Z), all values are positive integers, sum == 98.
assert len(TILE_DISTRIBUTION) == 26, \
    "CONST-3 violation: must have exactly 26 letter mappings"
assert all(isinstance(v, int) and v > 0 for v in TILE_DISTRIBUTION.values()), \
    "CONST-3 violation: all tile counts must be positive integers"
assert sum(TILE_DISTRIBUTION.values()) == 98, \
    "CONST-3 violation: total tile count must be exactly 98"


def create_bag_contract():
    """
    Contract for: create_bag() -> dict[str, int]

    Creates a fresh tile bag containing the standard Scrabble tile
    distribution. Returns a NEW dictionary each call — no shared state.

    Source: REQ-SCRABBLE-001, Task 3
    Manifest Invariants: INV-03, INV-05

    --- PRECONDITIONS ---

    (No preconditions — create_bag takes no parameters.)

    --- POSTCONDITIONS ---

    POST-BAG-1: Return value MUST be a dict mapping single uppercase
        letters (A-Z) to positive integer counts.
        Rationale: Bag is a letter→count mapping representing available tiles.

    POST-BAG-2: Return value MUST have exactly 26 keys, one for each
        letter A-Z.
        Rationale: Every letter in the English alphabet has a defined
        tile count in Scrabble.

    POST-BAG-3: Return value MUST be dict-equal to TILE_DISTRIBUTION.
        That is: result == TILE_DISTRIBUTION (exact key-value equality).
        Specifically:
            E=12, A=9, I=9, O=8, N=6, R=6, T=6, D=4, L=4, S=4, U=4,
            G=3, B=2, C=2, F=2, H=2, M=2, P=2, V=2, W=2, Y=2,
            J=1, K=1, Q=1, X=1, Z=1
        Rationale: Contract-specified distribution from game rules.
        Combined with POST-BAG-2 (26 keys), prevents superset bags.

    POST-BAG-4: sum(result.values()) MUST equal 98.
        Rationale: Total tile count per game rules.
        Derivable from POST-BAG-3 but stated explicitly for test
        traceability.

    POST-BAG-5: Return value MUST be a NEW dict object each call —
        create_bag() is create_bag() MUST be true but
        create_bag() is not create_bag() (different objects).
        Rationale: Callers mutate the returned bag (draw_from_bag).
        Shared references would corrupt game state across sessions.

    --- INVARIANTS ---

    INV-BAG-1: TILE_DISTRIBUTION constant MUST NOT be modified by
        create_bag.
        Rationale: Distribution is a game constant (INV-03).

    INV-BAG-2: create_bag is a pure function — deterministic, no side
        effects, no I/O.
        Rationale: Bag creation is instantiation, not an action.

    --- ERRORS ---

    (No error conditions — create_bag always succeeds.)

    --- VERIFICATION EXAMPLES ---

    These are exact contractual values:

        bag = create_bag()
        bag["E"] == 12
        bag["A"] == 9
        bag["Z"] == 1
        sum(bag.values()) == 98
        len(bag) == 26
        create_bag() is not create_bag()  # new object each call
    """
    pass  # Contract specification only — no implementation


def draw_from_bag_contract():
    """
    Contract for: draw_from_bag(bag: dict[str, int], n: int = 7) -> list[str]

    Draws n tiles at random from the bag. Each tile is selected with
    probability proportional to its current count in the bag. Drawing
    is WITHOUT replacement — each drawn tile reduces the bag count by 1.

    This function MUTATES the bag parameter (intentional side effect).

    Source: REQ-SCRABBLE-001, Task 3
    Manifest Invariants: INV-04, INV-05
    Manifest State Transition: Full bag (98) -> Draw 7 -> Bag (91)

    --- PRECONDITIONS ---

    PRE-BAGDRAW-1: bag MUST be a dict mapping single uppercase letters
        (A-Z) to non-negative integer counts.
        Rationale: Type safety. Bag is a letter→count mapping.

    PRE-BAGDRAW-2: n MUST be an integer.
        Rationale: Tile count must be a whole number.

    PRE-BAGDRAW-3: n MUST be >= 0.
        Rationale: Cannot draw a negative number of tiles.

    --- POSTCONDITIONS ---

    POST-BAGDRAW-1: Return value MUST be a list of strings.
        Each element is a single uppercase letter (A-Z).
        Rationale: Tiles are uppercase letters.

    POST-BAGDRAW-2: len(result) MUST equal min(n, total_tiles_in_bag).
        If bag has enough tiles: len(result) == n.
        If bag has fewer than n tiles: len(result) == sum(bag.values())
        before the draw (all remaining tiles drawn).
        Rationale: Cannot draw more tiles than exist. Partial draw
        when bag is nearly empty.

    POST-BAGDRAW-3: After the call, for each letter L:
        bag[L] MUST equal (original bag[L]) minus (count of L in result).
        Additionally: all(v >= 0 for v in bag.values()) MUST be true.
        Rationale: Drawing removes tiles from bag (INV-04). No tile
        duplication, no tile loss. Non-negativity prevents overdraw.

    POST-BAGDRAW-4: After the call, sum(bag.values()) MUST equal
        (original sum) minus len(result).
        Rationale: Conservation of tiles — total bag count decreases
        by exactly the number of tiles drawn.

    POST-BAGDRAW-5: If n == 0, return value MUST be [] and bag MUST
        be unchanged.
        Rationale: Drawing zero tiles is a no-op.

    POST-BAGDRAW-6: If bag is empty (all counts 0), return value MUST
        be [] regardless of n.
        Rationale: Cannot draw from an empty bag.

    POST-BAGDRAW-7: Each tile in result MUST have had a count > 0 in
        the bag at the moment it was drawn. A tile with count 0 MUST
        NOT appear in the result.
        Rationale: Cannot draw tiles that don't exist (INV-05).

    POST-BAGDRAW-8: Over many draws from fresh bags, the frequency of
        each letter MUST approximate its proportion in TILE_DISTRIBUTION.
        Letters with higher counts MUST appear more frequently.
        Rationale: Drawing is weighted by current counts — not uniform.
        NOTE: Statistical property, not exact per-call.
        Testing: chi-squared goodness-of-fit (df=25, alpha=0.01,
        critical=44.31) over 1000+ fresh-bag first-draw samples.
        Expected frequency per letter = TILE_DISTRIBUTION[L] / 98.

    --- INVARIANTS ---

    INV-BAGDRAW-1: TILE_DISTRIBUTION constant MUST NOT be modified.
        Rationale: Game constant (INV-03).

    INV-BAGDRAW-2: bag MUST be mutated in-place (not replaced with a
        new dict). The caller's reference to bag MUST reflect the
        changes after the call.
        Rationale: Bag is shared game state. In-place mutation ensures
        the caller sees the updated bag without re-assignment.

    INV-BAGDRAW-3: No bag key MUST be removed — only counts decremented.
        After draw, bag MUST still have all original keys (counts may
        be 0).
        Rationale: Bag structure is preserved; only quantities change.

    INV-BAGDRAW-4: The default value of n MUST be 7.
        Rationale: Standard Scrabble rack size.

    --- ERRORS ---

    ERR-BAGDRAW-1: MUST raise TypeError if bag is not a dict.
        Rationale: Type safety. Propagated to caller.

    ERR-BAGDRAW-2: MUST raise TypeError if n is not an integer.
        Rationale: Type safety. Propagated to caller.

    ERR-BAGDRAW-3: MUST raise ValueError if n < 0.
        Rationale: Negative tile count is nonsensical. Propagated to caller.

    --- VERIFICATION EXAMPLES ---

    Structural properties (exact):

        bag = create_bag()  # fresh bag, 98 tiles
        tiles = draw_from_bag(bag, 7)
        len(tiles) == 7
        sum(bag.values()) == 91  # 98 - 7

        # Draw all remaining
        remaining = draw_from_bag(bag, 91)
        len(remaining) == 91
        sum(bag.values()) == 0

        # Draw from empty bag
        empty_draw = draw_from_bag(bag, 7)
        len(empty_draw) == 0

        # Partial draw
        bag2 = {"A": 2, "B": 1}  # only 3 tiles
        tiles2 = draw_from_bag(bag2, 7)
        len(tiles2) == 3  # only 3 available
        sum(bag2.values()) == 0

    Statistical (over many fresh-bag draws):
        frequency("E") > frequency("Z")  # E=12 vs Z=1
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CLAUSE ID SUMMARY — TASK 3 (for CL12-E test traceability)
# =============================================================================
#
# --- create_bag() ---
# POST-BAG-1:      returns dict of uppercase letter -> positive int count
# POST-BAG-2:      exactly 26 keys (A-Z)
# POST-BAG-3:      result == TILE_DISTRIBUTION (exact dict equality)
# POST-BAG-4:      sum(values) == 98
# POST-BAG-5:      returns NEW dict each call (no shared reference)
# INV-BAG-1:       TILE_DISTRIBUTION unchanged after call
# INV-BAG-2:       pure function (deterministic, no side effects)
#
# --- draw_from_bag() ---
# PRE-BAGDRAW-1:   bag is dict of uppercase letter -> non-negative int
# PRE-BAGDRAW-2:   n is an integer
# PRE-BAGDRAW-3:   n >= 0
# POST-BAGDRAW-1:  each element is single uppercase letter A-Z
# POST-BAGDRAW-2:  len(result) == min(n, total_tiles_in_bag)
# POST-BAGDRAW-3:  bag[L] decremented by count of L in result; all values >= 0
# POST-BAGDRAW-4:  sum(bag) decreases by exactly len(result)
# POST-BAGDRAW-5:  n=0 -> [] and bag unchanged
# POST-BAGDRAW-6:  empty bag -> [] regardless of n
# POST-BAGDRAW-7:  no tile drawn with count 0
# POST-BAGDRAW-8:  frequency proportional to distribution (statistical)
# INV-BAGDRAW-1:   TILE_DISTRIBUTION unchanged
# INV-BAGDRAW-2:   bag mutated in-place (same object reference)
# INV-BAGDRAW-3:   no bag keys removed, only counts decremented
# INV-BAGDRAW-4:   default n == 7
# ERR-BAGDRAW-1:   TypeError for non-dict bag
# ERR-BAGDRAW-2:   TypeError for non-integer n
# ERR-BAGDRAW-3:   ValueError for n < 0
# CONST-3:         TILE_DISTRIBUTION has 26 entries, all positive int, sum=98


# =============================================================================
# TASK 4: FIND VALID WORD — load_dictionary(), find_valid_word()
# =============================================================================

def load_dictionary_contract():
    """
    Contract for: load_dictionary(path: str) -> set[str]

    Reads a dictionary file and returns a set of valid words for
    lookup. Each line in the file is one word. The returned set
    enables O(1) membership testing for word validation.

    Source: REQ-SCRABBLE-001, Task 4
    Manifest Invariants: INV-07

    --- PRECONDITIONS ---

    PRE-DICT-1: path MUST be a string.
        Rationale: File path must be a string type.

    PRE-DICT-2: path MUST refer to an existing, readable file.
        Rationale: Cannot load from a nonexistent or inaccessible file.

    --- POSTCONDITIONS ---

    POST-DICT-1: Return value MUST be a set of strings.
        Rationale: Set provides O(1) membership testing for word lookup.

    POST-DICT-2: Each element in the returned set MUST be a non-empty
        string containing only lowercase ASCII letters (a-z).
        Formally: each element matches ^[a-z]+$ (regex).
        Rationale: Dictionary words are lowercase alphabetic. Empty
        lines and whitespace are stripped during loading.

    POST-DICT-3: The returned set MUST contain every line from the file
        that, after stripping leading/trailing whitespace, is non-empty.
        Lines containing only whitespace are excluded. No valid words
        from the file are lost.
        Rationale: Complete dictionary is required for accurate word
        finding. Missing words would produce false negatives.

    POST-DICT-4: For dictionary.txt specifically, the returned set
        MUST contain exactly 178,691 words.
        Rationale: Known dictionary size serves as integrity check.
        NOTE: This is a VERIFICATION EXAMPLE for test traceability,
        not a general postcondition. The general contract is POST-DICT-3
        (no data loss). This value validates the specific test file.

    --- INVARIANTS ---

    INV-DICT-1: The file at path MUST NOT be modified by load_dictionary.
        Rationale: Read-only file access.

    INV-DICT-2: load_dictionary is deterministic — same file produces
        same set.
        Rationale: Dictionary content is static (INV-07).

    --- ERRORS ---

    ERR-DICT-1: MUST raise TypeError if path is not a string.
        Rationale: Type safety. Propagated to caller.

    ERR-DICT-2: MUST raise FileNotFoundError if path does not exist.
        Rationale: Cannot read nonexistent file. Propagated to caller.

    --- VERIFICATION EXAMPLES ---

    Exact values for dictionary.txt:

        words = load_dictionary("dictionary.txt")
        isinstance(words, set) == True
        len(words) == 178691
        "guardian" in words == True
        "quiz" in words == True
        "zzz" in words == True
        "" not in words  # no empty strings
        all(w.islower() and w.isalpha() for w in words)
    """
    pass  # Contract specification only — no implementation


def find_valid_word_contract():
    """
    Contract for: find_valid_word(rack: list[str], dictionary: set[str]) -> str | None

    Finds all words in dictionary that can be formed using only the
    letters available in rack (respecting letter quantity), then returns
    one chosen uniformly at random. Returns None if no valid words exist.

    A word is "formable from rack" if and only if, for every letter L
    in the word, count(L in word) <= count(L in rack). This is a
    Counter-subset relationship: Counter(word) <= Counter(rack).

    Source: REQ-SCRABBLE-001, Task 4
    Manifest Invariants: INV-08, INV-10
    High-Entropy Resolution: Random among all valid words (Decided By: User)

    --- PRECONDITIONS ---

    PRE-FIND-1: rack MUST be a list of strings.
        Rationale: Rack is a list of tile letters.

    PRE-FIND-2: Each element in rack MUST be a single uppercase ASCII
        letter (A-Z).
        Rationale: Tiles are uppercase single characters.

    PRE-FIND-3: dictionary MUST be a set of strings.
        Rationale: Dictionary is a set for O(1) lookup.

    --- POSTCONDITIONS ---

    POST-FIND-1: If valid words exist, return value MUST be a string
        that is present in dictionary.
        Rationale: Returned word must be a real dictionary word (INV-08).

    POST-FIND-2: If valid words exist, return value MUST be formable
        from rack letters only. Formally:
            Counter(result.lower()) <= Counter(t.lower() for t in rack)
        That is, for every letter L in the word, the count of L in the
        word MUST NOT exceed the count of L in the rack.
        Rationale: Word must use only available tiles (INV-08).
        The comparison MUST be case-insensitive (INV-10): rack is
        uppercase, dictionary is lowercase, normalization required.
        Example: rack=["A","A","B"] can form "aa","ab","ba" but NOT "aab"
        wait — "aab" IS formable (2 A's + 1 B), but NOT "aaa" (only 2 A's).

    POST-FIND-3: If no valid words can be formed from rack, return
        value MUST be None.
        Rationale: Explicit absence signal (not empty string, not
        exception).

    POST-FIND-4: The returned word MUST be selected from the complete
        set of ALL valid words formable from rack. The selection MUST
        be random — over many calls with the same rack and dictionary,
        all valid words MUST appear with approximately equal frequency.
        Rationale: User decision — random selection for variety.
        NOTE: Statistical property, not exact per-call. Testing uses
        repeated calls and verifies multiple distinct words appear.

    POST-FIND-5: If rack is an empty list, return value MUST be None.
        Rationale: No tiles means no words can be formed.

    POST-FIND-6: Return value (when not None) MUST be a lowercase
        string (matching dictionary format).
        Rationale: Dictionary words are lowercase. Return format
        matches dictionary format for consistency.

    POST-FIND-7: Return value (when not None) MUST have length <= len(rack).
        Rationale: Cannot form a word longer than the number of tiles
        available. Derived from POST-FIND-2 (Counter subset) but stated
        explicitly for test traceability.

    --- INVARIANTS ---

    INV-FIND-1: rack MUST NOT be modified by find_valid_word.
        Rationale: Rack is input data, not consumed by word finding.

    INV-FIND-2: dictionary MUST NOT be modified by find_valid_word.
        Rationale: Dictionary is immutable shared resource (INV-07).

    INV-FIND-3: find_valid_word has no side effects beyond its return
        value — no I/O, no global state mutation.
        Rationale: Word finding is a computation.

    --- ERRORS ---

    ERR-FIND-1: MUST raise TypeError if rack is not a list.
        Rationale: Type safety. Propagated to caller.

    ERR-FIND-2: MUST raise TypeError if dictionary is not a set.
        Rationale: Type safety. Propagated to caller.

    --- VERIFICATION EXAMPLES ---

    Behavioral properties (with real dictionary):

        words = load_dictionary("dictionary.txt")

        # Known valid combinations
        result = find_valid_word(["G","U","A","R","D","I","N"], words)
        result is not None  # "guardian" is formable and in dictionary
        result in words
        # Counter(result) <= Counter("guardian")

        # Single letter
        result = find_valid_word(["A"], words)
        # "a" is in dictionary.txt, so result should be "a" or None
        # depending on dictionary content

        # Empty rack
        result = find_valid_word([], words)
        result is None

        # Impossible rack (all Z's - no 7-Z words exist)
        result = find_valid_word(["Z","Z","Z","Z","Z","Z","Z"], words)
        # result may be "zzz" if in dictionary, or None

        # Determinism of set of valid words (not which one returned)
        # Over 100 calls, multiple different valid words should appear
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CLAUSE ID SUMMARY — TASK 4 (for CL12-E test traceability)
# =============================================================================
#
# --- load_dictionary() ---
# PRE-DICT-1:      path is a string
# PRE-DICT-2:      path refers to existing readable file
# POST-DICT-1:     returns set of strings
# POST-DICT-2:     each element is non-empty lowercase alphabetic
# POST-DICT-3:     all non-empty lines from file are present
# POST-DICT-4:     dictionary.txt has exactly 178,691 words (verification)
# INV-DICT-1:      file not modified
# INV-DICT-2:      deterministic (same file -> same set)
# ERR-DICT-1:      TypeError for non-string path
# ERR-DICT-2:      FileNotFoundError for nonexistent path
#
# --- find_valid_word() ---
# PRE-FIND-1:      rack is a list of strings
# PRE-FIND-2:      each rack element is single uppercase A-Z
# PRE-FIND-3:      dictionary is a set of strings
# POST-FIND-1:     result (when not None) is in dictionary
# POST-FIND-2:     result is formable from rack (Counter subset, case-insensitive)
# POST-FIND-3:     None when no valid words exist
# POST-FIND-4:     random selection among ALL valid words (statistical)
# POST-FIND-5:     empty rack -> None
# POST-FIND-6:     result is lowercase string (matches dictionary format)
# POST-FIND-7:     result length <= rack length
# INV-FIND-1:      rack not modified
# INV-FIND-2:      dictionary not modified
# INV-FIND-3:      no side effects
# ERR-FIND-1:      TypeError for non-list rack
# ERR-FIND-2:      TypeError for non-set dictionary


# =============================================================================
# TASK 5: FIND LONGEST VALID WORD — find_longest_word()
# =============================================================================

def find_longest_word_contract():
    """
    Contract for: find_longest_word(rack: list[str], dictionary: set[str]) -> str | None

    Finds all words in dictionary that can be formed using only the
    letters available in rack (respecting letter quantity), then returns
    the LONGEST word by character count. If multiple words tie for
    longest, any one is acceptable (arbitrary tie-breaking).

    Returns None if no valid words exist.

    Source: REQ-SCRABBLE-001, Task 5
    Manifest Invariants: INV-08, INV-10, INV-12
    High-Entropy Resolution: Ties broken arbitrarily (Decided By: Default)

    --- PRECONDITIONS ---

    PRE-LONGEST-1: rack MUST be a list of strings.
        Rationale: Rack is a list of tile letters.

    PRE-LONGEST-2: Each element in rack MUST be a single uppercase ASCII
        letter (A-Z).
        Rationale: Tiles are uppercase single characters.

    PRE-LONGEST-3: dictionary MUST be a set of strings.
        Rationale: Dictionary is a set for O(1) lookup.

    --- POSTCONDITIONS ---

    POST-LONGEST-1: If valid words exist, return value MUST be a string
        that is present in dictionary.
        Rationale: Returned word must be a real dictionary word (INV-08).

    POST-LONGEST-2: If valid words exist, return value MUST be formable
        from rack letters only. Formally:
            Counter(result.lower()) <= Counter(t.lower() for t in rack)
        That is, for every letter L in the word, the count of L in the
        word MUST NOT exceed the count of L in the rack.
        Rationale: Word must use only available tiles (INV-08).
        Case-insensitive comparison (INV-10).

    POST-LONGEST-3: If no valid words can be formed from rack, return
        value MUST be None.
        Rationale: Explicit absence signal.

    POST-LONGEST-4: OPTIMALITY — The returned word MUST have length
        greater than or equal to every other valid word formable from rack.
        Formally: for ALL words w in dictionary where
        Counter(w) <= Counter(rack), len(result) >= len(w).
        Rationale: INV-12 — find_longest MUST return a word such that
        no longer valid word exists from same rack.
        This is the KEY differentiator from find_valid_word (Task 4).

    POST-LONGEST-5: If rack is an empty list, return value MUST be None.
        Rationale: No tiles means no words can be formed.

    POST-LONGEST-6: Return value (when not None) MUST be a lowercase
        string (matching dictionary format).
        Rationale: Dictionary words are lowercase. Return format
        matches dictionary format for consistency.

    POST-LONGEST-7: Return value (when not None) MUST have length
        <= len(rack).
        Rationale: Cannot form a word longer than the number of tiles
        available. Derived from POST-LONGEST-2 (Counter subset).

    POST-LONGEST-8: If multiple words tie for maximum length, ANY one
        of them is a valid return value.
        Rationale: Tie-breaking is arbitrary (High-Entropy Resolution).
        This is NOT a randomness requirement — returning the same
        tied word consistently is acceptable.

    --- INVARIANTS ---

    INV-LONGEST-1: rack MUST NOT be modified by find_longest_word.
        Rationale: Rack is input data, not consumed by word finding.

    INV-LONGEST-2: dictionary MUST NOT be modified by find_longest_word.
        Rationale: Dictionary is immutable shared resource (INV-07).

    INV-LONGEST-3: find_longest_word has no side effects beyond its
        return value — no I/O, no global state mutation.
        Rationale: Word finding is a computation.

    --- ERRORS ---

    ERR-LONGEST-1: MUST raise TypeError if rack is not a list.
        Rationale: Type safety. Propagated to caller.

    ERR-LONGEST-2: MUST raise TypeError if dictionary is not a set.
        Rationale: Type safety. Propagated to caller.

    --- VERIFICATION EXAMPLES ---

    Behavioral properties (with real dictionary):

        words = load_dictionary("dictionary.txt")

        # Known: "guardian" (8 letters) is formable from rack
        result = find_longest_word(["G","U","A","R","D","I","A","N"], words)
        result is not None
        len(result) >= len("guardian")  # 8 or equal
        # Actually: "guardian" IS the longest at 8 letters (uses all tiles)
        # But contract only guarantees optimality, not specific word

        # Empty rack
        result = find_longest_word([], words)
        result is None

        # Single letter
        result = find_longest_word(["A"], words)
        # "a" is in dictionary, so result == "a" (1 letter, the longest possible)

        # Optimality proof: for any returned word, no longer formable word exists
        rack = ["T","E","S","T","I","N","G"]
        result = find_longest_word(rack, words)
        all_valid = [w for w in words if Counter(w) <= Counter(t.lower() for t in rack)]
        max_len = max(len(w) for w in all_valid)
        len(result) == max_len  # OPTIMALITY (POST-LONGEST-4)
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CLAUSE ID SUMMARY — TASK 5 (for CL12-E test traceability)
# =============================================================================
#
# --- find_longest_word() ---
# PRE-LONGEST-1:    rack is a list of strings
# PRE-LONGEST-2:    each rack element is single uppercase A-Z
# PRE-LONGEST-3:    dictionary is a set of strings
# POST-LONGEST-1:   result (when not None) is in dictionary
# POST-LONGEST-2:   result is formable from rack (Counter subset, case-insensitive)
# POST-LONGEST-3:   None when no valid words exist
# POST-LONGEST-4:   OPTIMALITY — len(result) >= len(any other valid word)
# POST-LONGEST-5:   empty rack -> None
# POST-LONGEST-6:   result is lowercase string (matches dictionary format)
# POST-LONGEST-7:   result length <= rack length
# POST-LONGEST-8:   ties broken arbitrarily (any max-length word acceptable)
# INV-LONGEST-1:    rack not modified
# INV-LONGEST-2:    dictionary not modified
# INV-LONGEST-3:    no side effects
# ERR-LONGEST-1:    TypeError for non-list rack
# ERR-LONGEST-2:    TypeError for non-set dictionary


# =============================================================================
# TASK 6: FIND HIGHEST SCORING WORD — find_highest_scoring_word()
# =============================================================================

def find_highest_scoring_word_contract():
    """
    Contract for: find_highest_scoring_word(rack: list[str], dictionary: set[str]) -> str | None

    AMENDED (REQ-SCRABBLE-TRANSPARENCY-001, POST-DIFF-2):
    Return type changed from tuple[str, int] to str.
    Score computed internally for ranking; only word string returned.
    Rationale: All strategies mapped by VALID_DIFFICULTIES must return str
    for single scoring path via score_word() (INV-GT-1, DM-8).

    Finds all words in dictionary that can be formed using only the
    letters available in rack (respecting letter quantity), then returns
    the HIGHEST SCORING word. If multiple words tie for highest score,
    any one is acceptable (arbitrary tie-breaking).

    Returns None if no valid words exist.

    Source: REQ-SCRABBLE-001, Task 6; AMENDED by REQ-SCRABBLE-TRANSPARENCY-001
    Manifest Invariants: INV-08, INV-10, INV-13
    High-Entropy Resolution: Ties broken arbitrarily (Decided By: Default)
    Dependency: Uses score_word() from Task 1 for scoring (internal ranking)

    --- PRECONDITIONS ---

    PRE-HIGHEST-1: rack MUST be a list of strings.
        Rationale: Rack is a list of tile letters.

    PRE-HIGHEST-2: Each element in rack MUST be a single uppercase ASCII
        letter (A-Z).
        Rationale: Tiles are uppercase single characters.

    PRE-HIGHEST-3: dictionary MUST be a set of strings.
        Rationale: Dictionary is a set for O(1) lookup.

    --- POSTCONDITIONS ---

    POST-HIGHEST-1: If valid words exist, return value MUST be a str
        (the highest-scoring word). AMENDED: was tuple (str, int),
        now str only. Score obtained via score_word(result).
        Rationale: Single scoring path (POST-DIFF-2, INV-GT-1).

    POST-HIGHEST-2: The returned word MUST be present in dictionary.
        Rationale: Returned word must be a real dictionary word (INV-08).

    POST-HIGHEST-3: The returned word MUST be formable from rack letters
        only. Formally:
            Counter(result.lower()) <= Counter(t.lower() for t in rack)
        Rationale: Word must use only available tiles (INV-08).
        Case-insensitive comparison (INV-10).

    POST-HIGHEST-4: score_word(result) MUST equal the maximum score
        achievable from any valid word formable from rack.
        AMENDED: was result[1] == score_word(result[0]), now implicit
        via optimality (POST-HIGHEST-5).
        Rationale: Score must be consistent with the scoring function
        from Task 1. No separate scoring logic.

    POST-HIGHEST-5: OPTIMALITY — The returned word MUST have a score
        greater than or equal to the score of every other valid word
        formable from rack. Formally: for ALL words w in dictionary
        where Counter(w) <= Counter(rack),
        score_word(result[0]) >= score_word(w).
        Rationale: INV-13 — find_highest MUST return a word such that
        no higher-scoring valid word exists from same rack.
        This is the KEY differentiator from find_longest_word (Task 5).

    POST-HIGHEST-6: If no valid words can be formed from rack, return
        value MUST be None.
        Rationale: Explicit absence signal.

    POST-HIGHEST-7: If rack is an empty list, return value MUST be None.
        Rationale: No tiles means no words can be formed.

    POST-HIGHEST-8: The word component (when not None) MUST be a
        lowercase string (matching dictionary format).
        Rationale: Consistency with dictionary format.

    POST-HIGHEST-9: The word component (when not None) MUST have length
        <= len(rack).
        Rationale: Cannot form a word longer than available tiles.

    POST-HIGHEST-10: If multiple words tie for maximum score, ANY one
        of them is a valid return value.
        Rationale: Tie-breaking is arbitrary (High-Entropy Resolution).

    --- INVARIANTS ---

    INV-HIGHEST-1: rack MUST NOT be modified by find_highest_scoring_word.
        Rationale: Rack is input data.

    INV-HIGHEST-2: dictionary MUST NOT be modified.
        Rationale: Dictionary is immutable shared resource (INV-07).

    INV-HIGHEST-3: LETTER_POINTS MUST NOT be modified.
        Rationale: Scoring constant (INV-01).

    INV-HIGHEST-4: find_highest_scoring_word has no side effects beyond
        its return value — no I/O, no global state mutation.
        Rationale: Word finding is a computation.

    --- ERRORS ---

    ERR-HIGHEST-1: MUST raise TypeError if rack is not a list.
        Rationale: Type safety. Propagated to caller.

    ERR-HIGHEST-2: MUST raise TypeError if dictionary is not a set.
        Rationale: Type safety. Propagated to caller.

    --- VERIFICATION EXAMPLES ---

    Behavioral properties (with real dictionary):

        words = load_dictionary("dictionary.txt")

        # Known: "guardian" scores 10, but shorter high-value words
        # like "qua" (Q=10, U=1, A=1 = 12) might score higher
        result = find_highest_scoring_word(["G","U","A","R","D","I","A","N"], words)
        result is not None
        isinstance(result, tuple)
        len(result) == 2
        result[0] in words
        result[1] == score_word(result[0])
        # result[1] >= score_word(w) for all valid w from rack

        # Empty rack
        result = find_highest_scoring_word([], words)
        result is None

        # Controlled example: rack = [Q,U,I,Z]
        # "quiz" = Q(10)+U(1)+I(1)+Z(10) = 22
        result = find_highest_scoring_word(["Q","U","I","Z"], words)
        result[1] >= 22  # "quiz" scores 22; might be highest

        # Optimality proof: for any returned word, no higher-scoring formable word exists
        rack = ["T","E","S","T","I","N","G"]
        result = find_highest_scoring_word(rack, words)
        all_valid = [w for w in words if Counter(w) <= Counter(t.lower() for t in rack)]
        max_score = max(score_word(w) for w in all_valid)
        result[1] == max_score  # OPTIMALITY (POST-HIGHEST-5)
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CLAUSE ID SUMMARY — TASK 6 (for CL12-E test traceability)
# =============================================================================
#
# --- find_highest_scoring_word() ---
# PRE-HIGHEST-1:    rack is a list of strings
# PRE-HIGHEST-2:    each rack element is single uppercase A-Z
# PRE-HIGHEST-3:    dictionary is a set of strings
# POST-HIGHEST-1:   returns tuple (str, int) — word and score
# POST-HIGHEST-2:   word component is in dictionary
# POST-HIGHEST-3:   word is formable from rack (Counter subset, case-insensitive)
# POST-HIGHEST-4:   score component == score_word(word)
# POST-HIGHEST-5:   OPTIMALITY — score >= score of any other valid word
# POST-HIGHEST-6:   None when no valid words exist
# POST-HIGHEST-7:   empty rack -> None
# POST-HIGHEST-8:   word is lowercase string (matches dictionary format)
# POST-HIGHEST-9:   word length <= rack length
# POST-HIGHEST-10:  ties broken arbitrarily (any max-score word acceptable)
# INV-HIGHEST-1:    rack not modified
# INV-HIGHEST-2:    dictionary not modified
# INV-HIGHEST-3:    LETTER_POINTS not modified
# INV-HIGHEST-4:    no side effects
# ERR-HIGHEST-1:    TypeError for non-list rack
# ERR-HIGHEST-2:    TypeError for non-set dictionary


# =============================================================================
# TASK 7: FIND HIGHEST SCORING WORD WITH TRIPLE LETTER
# — find_highest_scoring_word_with_triple()
# =============================================================================

def find_highest_scoring_word_with_triple_contract():
    """
    Contract for: find_highest_scoring_word_with_triple(
        rack: list[str], dictionary: set[str]
    ) -> tuple[str, int] | None

    Finds all words in dictionary that can be formed using only the
    letters available in rack (respecting letter quantity), then for
    each valid word, computes the BEST score achievable by tripling
    exactly ONE letter's point value. Returns the word with the
    maximum such tripled score, along with that score.

    Tripling means: ONE letter in the word has its LETTER_POINTS value
    multiplied by 3 instead of 1. All other letters score normally.
    The tripled letter is chosen to MAXIMIZE the total word score.

    Scoring formula:
        tripled_score(word) = score_word(word) + 2 * max(LETTER_POINTS[l] for l in word)

    Equivalently: base_score + 2 * (highest-value letter in word).
    This is because tripling letter l adds 2 * LETTER_POINTS[l] to base.
    Optimal strategy always triples the highest-value letter.

    Returns None if no valid words exist.

    Source: REQ-SCRABBLE-001, Task 7
    Manifest Invariants: INV-08, INV-10, INV-13
    High-Entropy Resolution: Ties broken arbitrarily (Decided By: Default)
    Dependencies: score_word() from Task 1, LETTER_POINTS constant

    --- PRECONDITIONS ---

    PRE-TRIPLE-1: rack MUST be a list of strings.
        Rationale: Rack is a list of tile letters.

    PRE-TRIPLE-2: Each element in rack MUST be a single uppercase ASCII
        letter (A-Z).
        Rationale: Tiles are uppercase single characters.
        Note: Not enforced at runtime (convention, same as Tasks 4-6).

    PRE-TRIPLE-3: dictionary MUST be a set of strings.
        Rationale: Dictionary is a set for O(1) lookup.

    --- POSTCONDITIONS ---

    POST-TRIPLE-1: If valid words exist, return value MUST be a tuple
        of (str, int) where the string is the word and the int is its
        tripled score.
        Rationale: Caller needs both the word and its tripled score.

    POST-TRIPLE-2: The word component (result[0]) MUST be present in
        dictionary.
        Rationale: Returned word must be a real dictionary word (INV-08).

    POST-TRIPLE-3: The word component MUST be formable from rack letters
        only. Formally:
            Counter(result[0].lower()) <= Counter(t.lower() for t in rack)
        Rationale: Word must use only available tiles (INV-08).
        Case-insensitive comparison (INV-10).

    POST-TRIPLE-4: The score component (result[1]) MUST equal the
        tripled score formula:
            score_word(result[0]) + 2 * max(LETTER_POINTS[l] for l in result[0])
        Rationale: Score MUST be computed by tripling the highest-value
        letter in the word. This ensures consistency with score_word()
        for the base and LETTER_POINTS for the triple bonus.
        This is the SCORE CONSISTENCY clause for Task 7.

    POST-TRIPLE-5: OPTIMALITY — The returned word MUST have a tripled
        score greater than or equal to the tripled score of every other
        valid word formable from rack. Formally: for ALL words w in
        dictionary where Counter(w) <= Counter(rack):
            result[1] >= score_word(w) + 2 * max(LETTER_POINTS[l] for l in w)
        Rationale: The function MUST find the globally optimal word
        under the triple-letter scoring scheme.
        This is the KEY differentiator from find_highest_scoring_word
        (Task 6), which uses base scoring only.

    POST-TRIPLE-6: If no valid words can be formed from rack, return
        value MUST be None.
        Rationale: Explicit absence signal.

    POST-TRIPLE-7: If rack is an empty list, return value MUST be None.
        Rationale: No tiles means no words can be formed.

    POST-TRIPLE-8: The word component (when not None) MUST be a
        lowercase string (matching dictionary format).
        Rationale: Consistency with dictionary format.

    POST-TRIPLE-9: The word component (when not None) MUST have length
        <= len(rack).
        Rationale: Cannot form a word longer than available tiles.

    POST-TRIPLE-10: If multiple words tie for maximum tripled score,
        ANY one of them is a valid return value.
        Rationale: Tie-breaking is arbitrary (High-Entropy Resolution).

    POST-TRIPLE-11: The tripled score MUST be strictly greater than
        or equal to the base score of the same word. Formally:
            result[1] >= score_word(result[0])
        Rationale: Tripling can only ADD to the score (2 * positive value).
        Ensures the triple bonus was actually applied.

    POST-TRIPLE-12: For a single-letter word (len == 1), the tripled
        score MUST equal 3 * LETTER_POINTS[letter].
        Rationale: If the word has only one letter, that letter is
        tripled: 1 * value + 2 * value = 3 * value.
        Note: This is a specialization of POST-TRIPLE-4 for readability.
        The general formula score_word(word) + 2 * max(LETTER_POINTS[l])
        produces the same result (e.g., "a": 1 + 2*1 = 3 = 3*1).

    --- INVARIANTS ---

    INV-TRIPLE-1: rack MUST NOT be modified.
        Rationale: Rack is input data.

    INV-TRIPLE-2: dictionary MUST NOT be modified.
        Rationale: Dictionary is immutable shared resource (INV-07).

    INV-TRIPLE-3: LETTER_POINTS MUST NOT be modified.
        Rationale: Scoring constant (INV-01).

    INV-TRIPLE-4: No side effects beyond return value — no I/O,
        no global state mutation.
        Rationale: Word finding is a computation.

    --- ERRORS ---

    ERR-TRIPLE-1: MUST raise TypeError if rack is not a list.
        Rationale: Type safety. Propagated to caller.

    ERR-TRIPLE-2: MUST raise TypeError if dictionary is not a set.
        Rationale: Type safety. Propagated to caller.

    --- VERIFICATION EXAMPLES ---

    Behavioral properties (with controlled dictionaries):

        # "quiz" = Q(10)+U(1)+I(1)+Z(10) = 22 base
        # Triple Q or Z: 22 + 2*10 = 42
        result = find_highest_scoring_word_with_triple(
            ["Q","U","I","Z"], {"quiz", "qi"}
        )
        result == ("quiz", 42)  # POST-TRIPLE-4, POST-TRIPLE-5

        # "ax" = A(1)+X(8) = 9 base, triple X: 9 + 2*8 = 25
        # "za" = Z(10)+A(1) = 11 base, triple Z: 11 + 2*10 = 31
        # "zax" = Z(10)+A(1)+X(8) = 19 base, triple Z: 19 + 2*10 = 39
        result = find_highest_scoring_word_with_triple(
            ["Z","A","X"], {"ax", "za", "zax"}
        )
        result == ("zax", 39)  # POST-TRIPLE-5: zax at 39 beats za at 31

        # Empty rack
        result = find_highest_scoring_word_with_triple([], {"quiz"})
        result is None  # POST-TRIPLE-7

        # No valid words
        result = find_highest_scoring_word_with_triple(
            ["X","Y","Z"], {"quiz", "apple"}
        )
        result is None  # POST-TRIPLE-6

        # Triple changes winner vs base scoring:
        # "ax" base=9, tripled=25 (triple X=8 → +16)
        # "za" base=11, tripled=31 (triple Z=10 → +20)
        # Under base scoring "za" wins (11>9). Under tripled, "za" still wins (31>25).
        # But consider:
        # "qi" base=11 (Q=10, I=1), tripled=31 (triple Q → +20)
        # "ax" base=9 (A=1, X=8), tripled=25 (triple X → +16)
        # Under base: "qi" wins (11>9). Under tripled: "qi" still wins (31>25).
        # Now consider words where triple CHANGES the winner:
        # "eh" base=5 (E=1, H=4), tripled=13 (triple H → +8)
        # "de" base=3 (D=2, E=1), tripled=7 (triple D → +4)
        # "fa" base=5 (F=4, A=1), tripled=13 (triple F → +8)
        # Under base: "eh" and "fa" tie at 5. Under tripled: same tie at 13.

        # Duplicate letters: tripling applies to ONE instance only
        # "aa" (if in dictionary): A(1)+A(1) = 2 base, triple one A: 2 + 2*1 = 4
        # Formula: score_word("aa") + 2 * max(LETTER_POINTS["a"]) = 2 + 2*1 = 4
        # NOT 3+3=6 (that would be tripling ALL letters)
        # The formula max(LETTER_POINTS[l] for l in word) naturally handles
        # duplicates correctly because max over repeated values equals the value.
    """
    pass  # Contract specification only — no implementation


# =============================================================================
# CLAUSE ID SUMMARY — TASK 7 (for CL12-E test traceability)
# =============================================================================
#
# --- find_highest_scoring_word_with_triple() ---
# PRE-TRIPLE-1:     rack is a list of strings
# PRE-TRIPLE-2:     each rack element is single uppercase A-Z (convention)
# PRE-TRIPLE-3:     dictionary is a set of strings
# POST-TRIPLE-1:    returns tuple (str, int) — word and tripled score
# POST-TRIPLE-2:    word component is in dictionary
# POST-TRIPLE-3:    word is formable from rack (Counter subset, case-insensitive)
# POST-TRIPLE-4:    score == score_word(word) + 2 * max(LETTER_POINTS[l] for l in word)
# POST-TRIPLE-5:    OPTIMALITY — tripled score >= tripled score of any other valid word
# POST-TRIPLE-6:    None when no valid words exist
# POST-TRIPLE-7:    empty rack -> None
# POST-TRIPLE-8:    word is lowercase string (matches dictionary format)
# POST-TRIPLE-9:    word length <= rack length
# POST-TRIPLE-10:   ties broken arbitrarily (any max-tripled-score word acceptable)
# POST-TRIPLE-11:   tripled score >= base score (triple bonus is non-negative)
# POST-TRIPLE-12:   single-letter word: tripled score == 3 * LETTER_POINTS[letter]
# INV-TRIPLE-1:     rack not modified
# INV-TRIPLE-2:     dictionary not modified
# INV-TRIPLE-3:     LETTER_POINTS not modified
# INV-TRIPLE-4:     no side effects
# ERR-TRIPLE-1:     TypeError for non-list rack
# ERR-TRIPLE-2:     TypeError for non-set dictionary
