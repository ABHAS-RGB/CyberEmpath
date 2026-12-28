"""Known fixture fingerprints; dataset labels otherwise remain researcher-declared."""
from scoring import demo_csv, sha256

KNOWN_SYNTHETIC = frozenset((sha256(demo_csv()), '1a907441af78c1332f356ea1878250b78699fa0e1d9f6996561829090e136b40'))

def known_synthetic(digest):
    return digest in KNOWN_SYNTHETIC
