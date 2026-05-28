"""
quantum_channel.py — Quantum Channel with Intercept-Resend Attack Simulation

Simulates Eve intercepting photons on the quantum channel,
measuring them (collapsing their states), and resending.
This causes random bit flips proportional to the attack rate.
"""

import numpy as np

class QuantumChannel:
    def __init__(self, attack_rate=0.35):
        """
        attack_rate: fraction of qubits Eve intercepts (0.0 – 1.0).
        Each intercepted qubit has a 50% chance of being measured in the wrong basis,
        resulting in a random re-preparation → effectively a bit flip rate of ~attack_rate/2
        on the raw key. For simplicity, we model the net QBER directly.
        """
        self.attack_rate = attack_rate

    def transmit(self, hv):
        """
        Simulate transmission through the quantum channel with Eve's attack.
        Returns: (noisy_hv, flipped_indices, actual_qber)
        """
        dim = len(hv)
        noisy = hv.copy()

        # Number of bits to flip
        num_flips = int(dim * self.attack_rate)

        # Randomly select which bits get flipped
        all_indices = np.arange(dim)
        np.random.shuffle(all_indices)
        flip_indices = set(all_indices[:num_flips].tolist())

        for idx in flip_indices:
            noisy[idx] = 1.0 - noisy[idx]

        actual_qber = len(flip_indices) / dim
        return noisy, flip_indices, actual_qber
