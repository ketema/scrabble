"""Seed dictionary.txt with 5-8% bogus words across the scoring spectrum.

Contract: seed_bogus_words_contract() in contracts/challenge_contract.py

One-time script — idempotent (checks for marker before seeding).

Contract Clauses:
    PRE-SEED-1: dictionary_path exists
    PRE-SEED-2: Not already seeded (idempotent)
    POST-SEED-1: Original words preserved + bogus added
    POST-SEED-2: Bogus count = 5-8% of original
    POST-SEED-3: Score distribution (low/medium/high, each >= 20%)
    POST-SEED-4: Bogus words derived via edit distance 1-3 (deterministic)
    POST-SEED-5: Bogus words sorted/interleaved alphabetically
    POST-SEED-6: Returns statistics dict
    INV-SEED-1: Original words not modified
    INV-SEED-2: No duplicate words
    INV-SEED-3: Only lowercase a-z characters
    INV-SEED-4: Word length 2-15 characters
    ERR-SEED-1: FileNotFoundError if path missing
"""
import os
import random
import string

# Scrabble letter point values
LETTER_POINTS = {
    'a': 1, 'b': 3, 'c': 3, 'd': 2, 'e': 1, 'f': 4, 'g': 2, 'h': 4,
    'i': 1, 'j': 8, 'k': 5, 'l': 1, 'm': 3, 'n': 1, 'o': 1, 'p': 3,
    'q': 10, 'r': 1, 's': 1, 't': 1, 'u': 1, 'v': 4, 'w': 4, 'x': 8,
    'y': 4, 'z': 10
}

# Scoring tiers for POST-SEED-3
LOW_SCORE_MAX = 8       # 1-8 points
MID_SCORE_MAX = 16      # 9-16 points
# HIGH = 17+             # 17+ points

SEED_MARKER = "# BOGUS_SEED_V1"


def score_word(word):
    """Calculate Scrabble score for a word."""
    return sum(LETTER_POINTS.get(c, 0) for c in word.lower())


def classify_score(score):
    """Classify a word score into low/mid/high tier."""
    if score <= LOW_SCORE_MAX:
        return "low"
    elif score <= MID_SCORE_MAX:
        return "mid"
    else:
        return "high"


def generate_bogus_word(real_word, rng, existing_words):
    """Generate a bogus word via edit distance 1-3 from a real word.

    POST-SEED-4: Deterministic edit distance 1-3.
    INV-SEED-3: Only lowercase a-z characters.
    INV-SEED-4: Word length 2-15 characters.
    """
    letters = string.ascii_lowercase
    word = list(real_word)
    # Apply 1-3 random edits
    num_edits = rng.randint(1, 3)

    for _ in range(num_edits):
        if len(word) < 2:
            break
        edit_type = rng.choice(["substitute", "insert", "delete"])

        if edit_type == "substitute" and len(word) >= 2:
            pos = rng.randint(0, len(word) - 1)
            # Choose a different letter
            new_letter = rng.choice([c for c in letters if c != word[pos]])
            word[pos] = new_letter

        elif edit_type == "insert" and len(word) < 15:
            pos = rng.randint(0, len(word))
            word.insert(pos, rng.choice(letters))

        elif edit_type == "delete" and len(word) > 2:
            pos = rng.randint(0, len(word) - 1)
            word.pop(pos)

    result = ''.join(word)

    # INV-SEED-3: Only lowercase a-z
    if not result.isalpha() or not result.islower():
        return None

    # INV-SEED-4: Length 2-15
    if len(result) < 2 or len(result) > 15:
        return None

    # INV-SEED-2: No duplicate with existing words
    if result in existing_words:
        return None

    return result


def seed_dictionary(dictionary_path, target_pct=0.065, seed=42):
    """Seed dictionary.txt with bogus words.

    Args:
        dictionary_path: Path to dictionary.txt
        target_pct: Target bogus percentage (default 6.5% — middle of 5-8%)
        seed: Random seed for reproducibility (POST-SEED-4 deterministic)

    Returns:
        Statistics dict (POST-SEED-6)
    """
    # PRE-SEED-1: File must exist
    if not os.path.exists(dictionary_path):
        raise FileNotFoundError(f"Dictionary not found: {dictionary_path}")

    # Read original dictionary
    with open(dictionary_path, 'r') as f:
        lines = f.readlines()

    # PRE-SEED-2: Check if already seeded (idempotent)
    if lines and lines[0].strip().startswith(SEED_MARKER):
        print(f"Dictionary already seeded (marker found). Skipping.")
        return {"already_seeded": True}

    # Parse original words
    original_words = set()
    for line in lines:
        word = line.strip().lower()
        if word and word.isalpha():
            original_words.add(word)

    original_count = len(original_words)
    target_bogus = int(original_count * target_pct)

    print(f"Original dictionary: {original_count} words")
    print(f"Target bogus count: {target_bogus} ({target_pct*100:.1f}%)")

    # POST-SEED-4: Deterministic seeding via fixed random seed
    rng = random.Random(seed)

    # Convert to list for random sampling
    word_list = sorted(original_words)

    # Generate bogus words spread across scoring spectrum
    bogus_words = set()
    tier_counts = {"low": 0, "mid": 0, "high": 0}
    tier_targets = {
        "low": int(target_bogus * 0.33),
        "mid": int(target_bogus * 0.34),
        "high": int(target_bogus * 0.33),
    }

    attempts = 0
    max_attempts = target_bogus * 20  # Safety limit

    while len(bogus_words) < target_bogus and attempts < max_attempts:
        attempts += 1

        # Pick a random real word as base
        base_word = rng.choice(word_list)

        # Generate bogus variant
        bogus = generate_bogus_word(base_word, rng, original_words)
        if bogus is None or bogus in bogus_words:
            continue

        # Check scoring tier — POST-SEED-3
        bogus_score = score_word(bogus)
        tier = classify_score(bogus_score)

        # Only add if tier not yet full (spread across spectrum)
        if tier_counts[tier] < tier_targets[tier]:
            bogus_words.add(bogus)
            tier_counts[tier] += 1
        elif all(tier_counts[t] >= tier_targets[t] for t in tier_targets):
            # All tiers full — just add to any
            bogus_words.add(bogus)
            # Still track the tier
            tier_counts[tier] += 1

    # POST-SEED-1: Original words preserved + bogus added
    # POST-SEED-5: Sorted alphabetically
    all_words = sorted(original_words | bogus_words)

    # INV-SEED-2: Verify no duplicates
    assert len(all_words) == len(original_words) + len(bogus_words), \
        "Duplicate words detected!"

    # Write seeded dictionary
    with open(dictionary_path, 'w') as f:
        # Marker for idempotency (PRE-SEED-2)
        f.write(f"{SEED_MARKER}\n")
        for word in all_words:
            f.write(f"{word}\n")

    # POST-SEED-2: Verify percentage
    actual_pct = len(bogus_words) / original_count * 100

    # POST-SEED-3: Verify tier distribution
    total_bogus = len(bogus_words)
    tier_pcts = {t: (c / total_bogus * 100 if total_bogus > 0 else 0)
                 for t, c in tier_counts.items()}

    # POST-SEED-6: Return statistics
    stats = {
        "original_count": original_count,
        "bogus_count": len(bogus_words),
        "total_count": len(all_words),
        "bogus_pct": actual_pct,
        "tier_counts": dict(tier_counts),
        "tier_pcts": tier_pcts,
        "attempts": attempts,
        "seed": seed,
    }

    print(f"\nSeeding complete:")
    print(f"  Bogus words added: {stats['bogus_count']}")
    print(f"  Bogus percentage: {stats['bogus_pct']:.2f}%")
    print(f"  Total dictionary size: {stats['total_count']}")
    print(f"  Tier distribution:")
    for tier, count in tier_counts.items():
        print(f"    {tier}: {count} ({tier_pcts[tier]:.1f}%)")
    print(f"  Generation attempts: {stats['attempts']}")

    return stats


if __name__ == "__main__":
    dict_path = os.path.join(os.path.dirname(__file__), 'dictionary.txt')
    stats = seed_dictionary(dict_path)
    print(f"\nStats: {stats}")
