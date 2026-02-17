"""Scrabble word scoring implementation.

Contract: POST-1, POST-2, POST-3, POST-4, INV-1, INV-2, ERRORS-1, ERRORS-2
"""
import random
from collections import Counter

# LETTER_POINTS constant (from contract)
LETTER_POINTS = {
    'a': 1, 'b': 3, 'c': 3, 'd': 2, 'e': 1, 'f': 4, 'g': 2, 'h': 4,
    'i': 1, 'j': 8, 'k': 5, 'l': 1, 'm': 3, 'n': 1, 'o': 1, 'p': 3,
    'q': 10, 'r': 1, 's': 1, 't': 1, 'u': 1, 'v': 4, 'w': 4, 'x': 8,
    'y': 4, 'z': 10
}

# TILE_DISTRIBUTION constant (standard Scrabble bag composition)
TILE_DISTRIBUTION = {
    'A': 9, 'B': 2, 'C': 2, 'D': 4, 'E': 12, 'F': 2, 'G': 3, 'H': 2,
    'I': 9, 'J': 1, 'K': 1, 'L': 4, 'M': 2, 'N': 6, 'O': 8, 'P': 2,
    'Q': 1, 'R': 6, 'S': 4, 'T': 6, 'U': 4, 'V': 2, 'W': 2, 'X': 1,
    'Y': 2, 'Z': 1
}


def score_word(word: str) -> int:
    """Calculate the Scrabble score for a word.

    Args:
        word: The word to score (case insensitive, alphabetic only)

    Returns:
        Integer score (sum of letter point values)

    Raises:
        TypeError: If word is not a string (ERRORS-2)
        ValueError: If word contains non-alphabetic characters (ERRORS-1)

    Contract Clauses:
        POST-1: Returns sum of letter point values
        POST-2: Empty string returns 0
        POST-3: Case insensitive (normalized to lowercase)
        POST-4: Pure function (deterministic, no side effects)
        INV-1: LETTER_POINTS unchanged
        INV-2: No I/O, no logging
    """
    # ERRORS-2: TypeError if not string
    if not isinstance(word, str):
        raise TypeError("Input must be a string")

    # POST-2: Empty string returns 0
    if not word:
        return 0

    # ERRORS-1: ValueError if non-alphabetic characters
    if not word.isalpha():
        raise ValueError("Word contains non-alphabetic characters")

    # POST-3: Normalize to lowercase for case insensitivity
    normalized_word = word.lower()

    # POST-1: Sum letter point values
    # POST-4: Pure function (no side effects)
    # INV-1: Read-only access to LETTER_POINTS
    total_score = sum(LETTER_POINTS[letter] for letter in normalized_word)

    return total_score


def create_bag() -> dict[str, int]:
    """Create a new Scrabble tile bag with standard distribution.

    Returns:
        Dictionary mapping uppercase letters A-Z to tile counts

    Contract Clauses:
        POST-1: Returns dict[str, int]
        POST-2: Exactly 26 keys (A-Z)
        POST-3: Exact match to TILE_DISTRIBUTION
        POST-4: Total tiles sum to 98
        POST-5: Each call returns NEW dict
        INV-1: TILE_DISTRIBUTION constant unchanged
        INV-2: Deterministic, no side effects
    """
    # POST-5: Return NEW dict (copy of TILE_DISTRIBUTION)
    # POST-1, POST-2, POST-3: All satisfied by copying TILE_DISTRIBUTION
    # INV-1: Read-only access to TILE_DISTRIBUTION
    # INV-2: Pure function, no side effects
    return dict(TILE_DISTRIBUTION)


def draw_from_bag(bag: dict[str, int], n: int = 7) -> list[str]:
    """Draw n tiles from bag using weighted random selection without replacement.

    Args:
        bag: Dictionary mapping uppercase letters to available counts
        n: Number of tiles to draw (default 7)

    Returns:
        List of uppercase letters drawn from bag

    Raises:
        TypeError: If bag is not dict or n is not integer
        ValueError: If n is negative

    Contract Clauses:
        PRE-1: bag must be dict[str, int]
        PRE-2: n must be integer
        PRE-3: n must be non-negative
        POST-1: Returns list of uppercase letters
        POST-2: List length = min(n, available_tiles)
        POST-3: Bag counts decremented (mutation)
        POST-4: All bag values >= 0 after draw
        POST-5: Conservation: drawn_tiles + remaining = original_total
        POST-6: Empty bag returns []
        POST-7: No tiles drawn with zero count
        POST-8: Weighted distribution by current counts
        INV-1: TILE_DISTRIBUTION constant unchanged
        INV-2: In-place mutation (same dict object)
        INV-3: Keys preserved (no key removal)
    """
    # PRE-1: ERRORS-1 - TypeError if bag not dict
    if not isinstance(bag, dict):
        raise TypeError("bag must be a dictionary")

    # PRE-2: ERRORS-2 - TypeError if n not integer
    if not isinstance(n, int):
        raise TypeError("n must be an integer")

    # PRE-3: ERRORS-3 - ValueError if n negative
    if n < 0:
        raise ValueError("n cannot be negative")

    # POST-5, POST-6: Handle edge cases
    if n == 0:
        return []

    # Calculate available tiles
    available_tiles = sum(bag.values())
    if available_tiles == 0:
        return []

    # POST-2: Draw min(n, available_tiles)
    draw_count = min(n, available_tiles)
    drawn_tiles = []

    # POST-8: Weighted distribution by current counts
    # POST-3, POST-4: Decrement bag counts (mutation)
    # INV-2: In-place mutation (modify bag directly)
    # INV-3: Keys preserved (only decrement counts)
    for _ in range(draw_count):
        # Build weighted population (only tiles with count > 0)
        population = []
        for letter, count in bag.items():
            if count > 0:  # POST-7: No tiles drawn with zero count
                population.extend([letter] * count)

        # Draw one tile
        if population:
            tile = random.choice(population)
            drawn_tiles.append(tile)
            bag[tile] -= 1  # POST-3: Decrement count

    # POST-1: Returns list of uppercase letters
    # POST-4: All bag values >= 0 (enforced by only drawing when count > 0)
    return drawn_tiles


def draw_random_tiles(n: int = 7) -> list[str]:
    """Draw n random tiles from English alphabet A-Z.

    Args:
        n: Number of tiles to draw (default 7)

    Returns:
        List of n uppercase letters, each chosen uniformly at random

    Raises:
        TypeError: If n is not an integer (ERR-DRAW-1)
        ValueError: If n < 0 (ERR-DRAW-2)

    Contract Clauses:
        PRE-DRAW-1: n must be an integer
        PRE-DRAW-2: n must be >= 0
        POST-DRAW-1: len(result) == n
        POST-DRAW-2: Each element is single uppercase letter A-Z
        POST-DRAW-3: Uniform distribution over 26 letters
        POST-DRAW-4: draw_random_tiles(0) returns []
        INV-DRAW-1: Stateless, no side effects
        INV-DRAW-2: Calls are independent
        INV-DRAW-3: Default n == 7
    """
    # PRE-DRAW-1: ERR-DRAW-1 - TypeError if not integer
    if not isinstance(n, int):
        raise TypeError("n must be an integer")

    # PRE-DRAW-2: ERR-DRAW-2 - ValueError if n < 0
    if n < 0:
        raise ValueError("n cannot be negative")

    # POST-DRAW-4: Special case for n=0
    if n == 0:
        return []

    # POST-DRAW-1, POST-DRAW-2, POST-DRAW-3:
    # Draw n letters uniformly at random from A-Z
    # INV-DRAW-1: Stateless (no instance variables)
    # INV-DRAW-2: Independent draws (random.choice is independent)
    # INV-DRAW-3: Default parameter n=7 (signature)
    alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    tiles = [random.choice(alphabet) for _ in range(n)]

    return tiles


def load_dictionary(path: str) -> set[str]:
    """Load dictionary words from file.

    Args:
        path: Path to dictionary file (one word per line)

    Returns:
        Set of lowercase alphabetic words

    Raises:
        TypeError: If path is not a string (ERR-DICT-1)
        FileNotFoundError: If path does not exist (ERR-DICT-2)

    Contract Clauses:
        PRE-DICT-1: path must be string
        PRE-DICT-2: path must exist
        POST-DICT-1: returns set of strings
        POST-DICT-2: each element is non-empty lowercase alphabetic (^[a-z]+$)
        POST-DICT-3: all non-empty lines from file present (strip whitespace, skip empty)
        POST-DICT-4: dictionary.txt = exactly 178,691 words
        INV-DICT-1: file not modified
        INV-DICT-2: deterministic
    """
    # PRE-DICT-1: ERR-DICT-1 - TypeError if path not string
    if not isinstance(path, str):
        raise TypeError("path must be a string")

    # PRE-DICT-2: ERR-DICT-2 - FileNotFoundError if path does not exist
    # INV-DICT-1: Read-only access to file
    with open(path, 'r') as f:
        # POST-DICT-3: All non-empty lines from file (strip whitespace, skip empty)
        # POST-DICT-2: Each element is non-empty lowercase alphabetic
        # POST-DICT-1: Returns set of strings
        # INV-DICT-2: Deterministic (file order doesn't matter for set)
        words = {
            line.strip().lower()
            for line in f
            if line.strip() and line.strip().isalpha()
        }

    return words


def find_valid_word(rack: list[str], dictionary: set[str]) -> str | None:
    """Find a random valid word formable from rack tiles.

    Args:
        rack: List of letter tiles (case insensitive)
        dictionary: Set of valid words

    Returns:
        Random valid word from dictionary formable from rack, or None if no valid words

    Raises:
        TypeError: If rack is not a list (ERR-FIND-1)
        TypeError: If dictionary is not a set (ERR-FIND-2)

    Contract Clauses:
        PRE-FIND-1: rack must be list
        PRE-FIND-3: dictionary must be set
        POST-FIND-1: result (when not None) is in dictionary
        POST-FIND-2: result is formable from rack — Counter(result.lower()) <= Counter(t.lower() for t in rack)
        POST-FIND-3: None when no valid words exist
        POST-FIND-4: random selection among ALL valid words
        POST-FIND-5: empty rack → None
        POST-FIND-6: result is lowercase string
        POST-FIND-7: result length <= rack length
        INV-FIND-1: rack not modified
        INV-FIND-2: dictionary not modified
        INV-FIND-3: no side effects
    """
    # PRE-FIND-1: ERR-FIND-1 - TypeError if rack not list
    if not isinstance(rack, list):
        raise TypeError("rack must be a list")

    # PRE-FIND-3: ERR-FIND-2 - TypeError if dictionary not set
    if not isinstance(dictionary, set):
        raise TypeError("dictionary must be a set")

    # POST-FIND-5: empty rack → None
    if not rack:
        return None

    # INV-FIND-1: rack not modified (read-only access)
    # POST-FIND-2: Build Counter for subset checking
    rack_counter = Counter(t.lower() for t in rack)

    # POST-FIND-4: Find ALL valid words, then randomly select
    # POST-FIND-1: Check if word is in dictionary
    # POST-FIND-2: Check if word is formable from rack
    # POST-FIND-7: result length <= rack length (implicit in Counter check)
    # INV-FIND-2: dictionary not modified (read-only access)
    valid_words = [
        word for word in dictionary
        if Counter(word) <= rack_counter  # POST-FIND-2: formable from rack
    ]

    # POST-FIND-3: None when no valid words exist
    if not valid_words:
        return None

    # POST-FIND-4: Random selection among ALL valid words
    # POST-FIND-6: result is lowercase string (dictionary contains lowercase)
    # INV-FIND-3: no side effects (random.choice is pure)
    return random.choice(valid_words)


def find_longest_word(rack: list[str], dictionary: set[str]) -> str | None:
    """Find the longest valid word formable from rack tiles.

    Args:
        rack: List of letter tiles (case insensitive)
        dictionary: Set of valid words

    Returns:
        Longest valid word from dictionary formable from rack, or None if no valid words

    Raises:
        TypeError: If rack is not a list (ERR-LONGEST-1)
        TypeError: If dictionary is not a set (ERR-LONGEST-2)

    Contract Clauses:
        PRE-LONGEST-1: rack must be list
        PRE-LONGEST-3: dictionary must be set
        POST-LONGEST-1: result (when not None) is in dictionary
        POST-LONGEST-2: result is formable from rack — Counter(result.lower()) <= Counter(t.lower() for t in rack)
        POST-LONGEST-3: None when no valid words exist
        POST-LONGEST-4: OPTIMALITY — len(result) >= len(any other valid word from rack)
        POST-LONGEST-5: empty rack → None
        POST-LONGEST-6: result is lowercase string
        POST-LONGEST-7: result length <= rack length
        POST-LONGEST-8: ties broken arbitrarily
        INV-LONGEST-1: rack not modified
        INV-LONGEST-2: dictionary not modified
        INV-LONGEST-3: no side effects
    """
    # PRE-LONGEST-1: ERR-LONGEST-1 - TypeError if rack not list
    if not isinstance(rack, list):
        raise TypeError("rack must be a list")

    # PRE-LONGEST-3: ERR-LONGEST-2 - TypeError if dictionary not set
    if not isinstance(dictionary, set):
        raise TypeError("dictionary must be a set")

    # POST-LONGEST-5: empty rack → None
    if not rack:
        return None

    # INV-LONGEST-1: rack not modified (read-only access)
    # POST-LONGEST-2: Build Counter for subset checking
    rack_counter = Counter(t.lower() for t in rack)

    # POST-LONGEST-4: Find ALL valid words, then select longest
    # POST-LONGEST-1: Check if word is in dictionary
    # POST-LONGEST-2: Check if word is formable from rack
    # POST-LONGEST-7: result length <= rack length (implicit in Counter check)
    # INV-LONGEST-2: dictionary not modified (read-only access)
    valid_words = [
        word for word in dictionary
        if Counter(word) <= rack_counter  # POST-LONGEST-2: formable from rack
    ]

    # POST-LONGEST-3: None when no valid words exist
    if not valid_words:
        return None

    # POST-LONGEST-4: Select word with maximum length (OPTIMALITY)
    # POST-LONGEST-8: ties broken arbitrarily (max returns first occurrence)
    # POST-LONGEST-6: result is lowercase string (dictionary contains lowercase)
    # INV-LONGEST-3: no side effects (max is pure)
    return max(valid_words, key=len)


def find_highest_scoring_word(rack, dictionary):
    """
    Find the highest-scoring valid word formable from rack tiles.

    Args:
        rack: List of uppercase letters (tiles)
        dictionary: Set of valid lowercase words

    Returns:
        str (highest-scoring word), or None if no valid words

    Contract clauses:
        PRE-HIGHEST-1: rack must be list
        PRE-HIGHEST-3: dictionary must be set
        POST-HIGHEST-1: returns str — highest-scoring word
        POST-HIGHEST-2: word component is in dictionary
        POST-HIGHEST-3: word is formable from rack
        POST-HIGHEST-4: score component == score_word(result[0])
        POST-HIGHEST-5: OPTIMALITY — score >= any other valid word
        POST-HIGHEST-6: None when no valid words exist
        POST-HIGHEST-7: empty rack → None
        POST-HIGHEST-8: word is lowercase string
        POST-HIGHEST-9: word length <= rack length
        POST-HIGHEST-10: ties broken arbitrarily
        INV-HIGHEST-1: rack not modified
        INV-HIGHEST-2: dictionary not modified
        INV-HIGHEST-3: LETTER_POINTS not modified
        INV-HIGHEST-4: no side effects
        ERR-HIGHEST-1: TypeError for non-list rack
        ERR-HIGHEST-2: TypeError for non-set dictionary
    """
    # ERR-HIGHEST-1: TypeError for non-list rack
    if not isinstance(rack, list):
        raise TypeError("rack must be a list")

    # ERR-HIGHEST-2: TypeError for non-set dictionary
    if not isinstance(dictionary, set):
        raise TypeError("dictionary must be a set")

    # POST-HIGHEST-7: empty rack → None
    if not rack:
        return None

    # INV-HIGHEST-1: Create counter without modifying rack (read-only access)
    # POST-HIGHEST-3: Build Counter for subset checking
    rack_counter = Counter(t.lower() for t in rack)

    # POST-HIGHEST-2, POST-HIGHEST-3: Iterate dictionary, check formability
    # POST-HIGHEST-5: Track best score for OPTIMALITY
    # POST-HIGHEST-8: dictionary contains lowercase strings
    # POST-HIGHEST-9: word length <= rack length (implicit in Counter check)
    # INV-HIGHEST-2: dictionary not modified (read-only iteration)
    best_word = None
    best_score = -1

    for word in dictionary:
        if Counter(word) <= rack_counter:  # POST-HIGHEST-3: formable from rack
            # POST-HIGHEST-4: Use score_word() for consistency
            current_score = score_word(word)
            if current_score > best_score:
                best_score = current_score
                best_word = word

    # POST-HIGHEST-6: None when no valid words exist
    if best_word is None:
        return None

    # POST-HIGHEST-1: return word string
    # POST-HIGHEST-5: OPTIMALITY — best_score >= all other valid word scores
    # POST-HIGHEST-10: ties broken arbitrarily (first max encountered)
    # INV-HIGHEST-3: score_word doesn't modify LETTER_POINTS
    # INV-HIGHEST-4: no side effects (score_word is pure)
    return best_word


def find_highest_scoring_word_with_triple(rack, dictionary):
    """
    Find the highest-scoring valid word where exactly ONE letter's score is tripled.

    Args:
        rack: List of uppercase letters (tiles)
        dictionary: Set of valid lowercase words

    Returns:
        Tuple (word, tripled_score) for highest-tripled-scoring word, or None if no valid words

    Scoring formula:
        tripled_score(word) = score_word(word) + 2 * max(LETTER_POINTS[l] for l in word)

    Contract clauses:
        PRE-TRIPLE-1: rack must be list
        PRE-TRIPLE-3: dictionary must be set
        POST-TRIPLE-1: returns tuple (str, int) — word and tripled score
        POST-TRIPLE-2: word in dictionary
        POST-TRIPLE-3: word formable from rack (Counter subset)
        POST-TRIPLE-4: score == score_word(word) + 2 * max(LETTER_POINTS[l] for l in word)
        POST-TRIPLE-5: OPTIMALITY — tripled score >= any other valid word's tripled score
        POST-TRIPLE-6: None when no valid words
        POST-TRIPLE-7: empty rack -> None
        POST-TRIPLE-8: word is lowercase
        POST-TRIPLE-9: word length <= rack length
        POST-TRIPLE-10: ties broken arbitrarily
        POST-TRIPLE-11: tripled score >= base score
        POST-TRIPLE-12: single-letter word: score == 3 * LETTER_POINTS[letter]
        INV-TRIPLE-1: rack not modified
        INV-TRIPLE-2: dictionary not modified
        INV-TRIPLE-3: LETTER_POINTS not modified
        INV-TRIPLE-4: no side effects
        ERR-TRIPLE-1: TypeError for non-list rack
        ERR-TRIPLE-2: TypeError for non-set dictionary
    """
    # ERR-TRIPLE-1: TypeError for non-list rack
    if not isinstance(rack, list):
        raise TypeError("rack must be a list")

    # ERR-TRIPLE-2: TypeError for non-set dictionary
    if not isinstance(dictionary, set):
        raise TypeError("dictionary must be a set")

    # POST-TRIPLE-7: empty rack -> None
    if not rack:
        return None

    # INV-TRIPLE-1: Create counter without modifying rack (read-only access)
    # POST-TRIPLE-3: Build Counter for subset checking
    rack_counter = Counter(t.lower() for t in rack)

    # POST-TRIPLE-2, POST-TRIPLE-3: Iterate dictionary, check formability
    # POST-TRIPLE-5: Track best tripled score for OPTIMALITY
    # POST-TRIPLE-8: dictionary contains lowercase strings
    # POST-TRIPLE-9: word length <= rack length (implicit in Counter check)
    # INV-TRIPLE-2: dictionary not modified (read-only iteration)
    best_word = None
    best_tripled_score = -1

    for word in dictionary:
        if Counter(word) <= rack_counter:  # POST-TRIPLE-3: formable from rack
            # POST-TRIPLE-4: tripled_score = base_score + 2 * max_letter_value
            base_score = score_word(word)
            max_letter_value = max(LETTER_POINTS[letter] for letter in word)
            tripled_score = base_score + 2 * max_letter_value

            # POST-TRIPLE-5: OPTIMALITY — track highest tripled score
            if tripled_score > best_tripled_score:
                best_tripled_score = tripled_score
                best_word = word

    # POST-TRIPLE-6: None when no valid words exist
    if best_word is None:
        return None

    # POST-TRIPLE-1: return tuple (str, int)
    # POST-TRIPLE-5: OPTIMALITY — best_tripled_score >= all other valid word scores
    # POST-TRIPLE-10: ties broken arbitrarily (first max encountered)
    # POST-TRIPLE-11: tripled_score >= base_score (2 * max_letter_value always >= 0)
    # POST-TRIPLE-12: single-letter word: base_score + 2*letter = 3*letter (satisfied)
    # INV-TRIPLE-3: score_word and LETTER_POINTS read-only access
    # INV-TRIPLE-4: no side effects (score_word is pure)
    return (best_word, best_tripled_score)
