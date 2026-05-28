"""
alice_encoder.py — Hyperdimensional Circular-Shift Encoder

Encodes text strings into D-dimensional binary hyperdimensional vectors
using circular shift + superposition. Every character's contribution is
"smeared" across all D dimensions, providing holographic redundancy.

Both Alice and Bob share the same codebook (alphabet HVs).
This is NOT secret — it's a public encoding scheme, like agreeing on UTF-8.
"""

import numpy as np

class AliceEncoder:
    def __init__(self, dim=10000, seed=42):
        self.dim = dim
        self.rng = np.random.RandomState(seed)
        # Generate a random bipolar HV for each printable ASCII char
        # This codebook is PUBLIC — both Alice and Bob have it
        self.codebook = {}
        for i in range(32, 127):
            ch = chr(i)
            self.codebook[ch] = self.rng.choice([-1, 1], size=dim).astype(np.float32)

    def encode(self, text):
        """Encode text → binary HV using circular-shift superposition."""
        hv_sum = np.zeros(self.dim, dtype=np.float32)
        for i, ch in enumerate(text):
            if ch in self.codebook:
                shifted = np.roll(self.codebook[ch], i)
                hv_sum += shifted
        # Threshold to binary
        binary = (hv_sum > 0).astype(np.float32)
        return binary

    def decode(self, hv, length):
        """Decode a binary HV back to text using majority-vote per position."""
        bipolar = hv * 2.0 - 1.0  # convert 0/1 → -1/+1
        text = ''
        for i in range(length):
            best_char = '?'
            best_sim = -np.inf
            for ch, ch_hv in self.codebook.items():
                # Un-shift and compute dot product (cosine similarity proxy)
                unshifted = np.roll(bipolar, -i)
                sim = np.dot(unshifted, ch_hv)
                if sim > best_sim:
                    best_sim = sim
                    best_char = ch
            text += best_char
        return text

    def decode_and_reencode(self, noisy_hv, length):
        """
        REAL healing: decode the noisy HV to text, then re-encode that text.
        This is legitimate manifold projection — Bob only uses the shared
        codebook, not Alice's original vector.
        """
        decoded_text = self.decode(noisy_hv, length)
        clean_hv = self.encode(decoded_text)
        return decoded_text, clean_hv
