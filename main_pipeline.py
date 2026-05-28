"""
main_pipeline.py — Real End-to-End QKD Healing Pipeline

TRAINING: On 500+ diverse random strings (NOT the target message)
TESTING:  On unseen strings including "Hello Quantum World"

Shows raw SDR decode accuracy vs Neural Healer accuracy at multiple QBER levels
to prove the neural healer adds genuine value at high QBER.
"""

import numpy as np
import torch
import time

from alice_encoder import AliceEncoder
from quantum_channel import QuantumChannel
from bob_healer import (
    DenoisingAutoencoder,
    generate_training_data,
    train_healer,
    heal_vector,
)

# ═════════════════ CONFIGURATION ═════════════════
DIM = 10000
SEED = 42
NUM_TRAIN_STRINGS = 500
NOISE_VARIANTS = 8
TRAIN_QBER_RANGE = (0.20, 0.50)
EPOCHS = 60
BATCH_SIZE = 64

# Test messages — NONE of these are used during training
TEST_MESSAGES = [
    "Hello Quantum World",
    "QKD is secure",
    "Eve cannot win",
    "Photons carry secrets",
    "Trust the manifold",
]

TEST_QBER_LEVELS = [0.30, 0.35, 0.40, 0.45, 0.48]


def evaluate_message(encoder, channel, model, message, qber):
    """Evaluate a single message at a given QBER. Returns dict of results."""
    clean_hv = encoder.encode(message)
    msg_len = len(message)

    # Attack
    noisy_hv, flipped, actual_qber = channel.transmit(clean_hv)
    num_flipped = len(flipped)

    # Raw SDR decode (no healing)
    raw_decoded = encoder.decode(noisy_hv, msg_len)
    raw_correct = sum(1 for a, b in zip(message, raw_decoded) if a == b)
    raw_accuracy = raw_correct / msg_len * 100

    # Neural Healer
    healed_hv = heal_vector(model, noisy_hv)
    healed_decoded = encoder.decode(healed_hv, msg_len)
    healed_correct = sum(1 for a, b in zip(message, healed_decoded) if a == b)
    healed_accuracy = healed_correct / msg_len * 100

    # Decode → Re-encode (manifold projection via codebook)
    reenc_text, reenc_hv = encoder.decode_and_reencode(noisy_hv, msg_len)
    reenc_correct = sum(1 for a, b in zip(message, reenc_text) if a == b)
    reenc_accuracy = reenc_correct / msg_len * 100

    # Vector-level metrics
    raw_bit_errors = int(np.sum(noisy_hv != clean_hv))
    healed_bit_errors = int(np.sum(healed_hv != clean_hv))
    reenc_bit_errors = int(np.sum(reenc_hv != clean_hv))

    return {
        'message': message,
        'qber': actual_qber,
        'num_flipped': num_flipped,
        'raw_decoded': raw_decoded,
        'raw_accuracy': raw_accuracy,
        'raw_bit_errors': raw_bit_errors,
        'healed_decoded': healed_decoded,
        'healed_accuracy': healed_accuracy,
        'healed_bit_errors': healed_bit_errors,
        'reenc_decoded': reenc_text,
        'reenc_accuracy': reenc_accuracy,
        'reenc_bit_errors': reenc_bit_errors,
    }


def main():
    import sys, io, os

    # Write all output to file AND stdout
    results_path = os.path.join(os.path.dirname(__file__), 'results_real.txt')
    log_file = open(results_path, 'w', encoding='utf-8')
    class Tee:
        def __init__(self, *streams):
            self.streams = streams
        def write(self, data):
            for s in self.streams:
                s.write(data)
                s.flush()
        def flush(self):
            for s in self.streams:
                s.flush()
    sys.stdout = Tee(sys.__stdout__, log_file)

    np.random.seed(SEED)
    torch.manual_seed(SEED)

    print("=" * 72)
    print("  REAL QKD HEALING PIPELINE — No Cheating, No Data Leaks")
    print("=" * 72)

    # ── Initialize ──
    print("\n[1] Initializing encoder (shared codebook, D={})...".format(DIM))
    encoder = AliceEncoder(dim=DIM, seed=SEED)

    # ── Neural Healer Setup ──
    model = DenoisingAutoencoder(dim=DIM, hidden1=512, bottleneck=128)
    model_path = os.path.join(os.path.dirname(__file__), 'healer_model.pth')
    
    print(f"\n[2] Checking for existing Neural Healer model...")
    from bob_healer import load_model, save_model
    if load_model(model, model_path):
        print(f"    SUCCESS: Loaded pre-trained model from {model_path}")
        print(f"    Skipping training phase.")
    else:
        print(f"    No saved model found. Initiating training...")

        # ── Generate Training Data ──
        print(f"\n[3] Generating training data from {NUM_TRAIN_STRINGS} RANDOM strings...")
        print(f"    (Target messages are EXCLUDED from training)")
        print(f"    QBER range: {TRAIN_QBER_RANGE[0]*100:.0f}%–{TRAIN_QBER_RANGE[1]*100:.0f}%")
        
        t0 = time.time()
        noisy_data, clean_data = generate_training_data(
            encoder, QuantumChannel,
            num_strings=NUM_TRAIN_STRINGS,
            noise_variants=NOISE_VARIANTS,
            qber_range=TRAIN_QBER_RANGE,
        )
        t1 = time.time()
        print(f"    Generated {len(noisy_data)} training pairs in {t1-t0:.1f}s")

        # ── Train ──
        print(f"\n[4] Training Denoising Autoencoder ({EPOCHS} epochs)...")
        total_params = sum(p.numel() for p in model.parameters())
        print(f"    Model parameters: {total_params:,}")
        print(f"    Architecture: {DIM}→512→128→512→{DIM}")

        t0 = time.time()
        loss_history = train_healer(model, noisy_data, clean_data,
                                     epochs=EPOCHS, batch_size=BATCH_SIZE)
        t1 = time.time()
        print(f"    Training completed in {t1-t0:.1f}s")
        print(f"    Final loss: {loss_history[-1]:.6f}")
        
        # Save for next time
        save_model(model, model_path)

    # ── Evaluate ──
    print("\n" + "=" * 72)
    print("  EVALUATION ON UNSEEN MESSAGES")
    print("=" * 72)

    for qber in TEST_QBER_LEVELS:
        print(f"\n{'─' * 72}")
        print(f"  QBER = {qber*100:.0f}%")
        print(f"{'─' * 72}")

        for msg in TEST_MESSAGES:
            channel = QuantumChannel(attack_rate=qber)
            result = evaluate_message(encoder, channel, model, msg, qber)

            raw_marker = "✓" if result['raw_accuracy'] == 100 else "✗"
            heal_marker = "✓" if result['healed_accuracy'] == 100 else "✗"
            reenc_marker = "✓" if result['reenc_accuracy'] == 100 else "✗"

            print(f"\n  Message: \"{msg}\"")
            print(f"    Bits flipped: {result['num_flipped']:,} / {DIM:,}")
            print(f"    Raw decode:     [{raw_marker}] \"{result['raw_decoded']}\"  "
                  f"({result['raw_accuracy']:.1f}% chars, "
                  f"{result['raw_bit_errors']:,} bit errors)")
            print(f"    Neural healer:  [{heal_marker}] \"{result['healed_decoded']}\"  "
                  f"({result['healed_accuracy']:.1f}% chars, "
                  f"{result['healed_bit_errors']:,} bit errors)")
            print(f"    Re-encode heal: [{reenc_marker}] \"{result['reenc_decoded']}\"  "
                  f"({result['reenc_accuracy']:.1f}% chars, "
                  f"{result['reenc_bit_errors']:,} bit errors)")

    # ── Summary ──
    print("\n" + "=" * 72)
    print("  SUMMARY — Neural Healer vs Raw Decode")
    print("=" * 72)
    print(f"\n  {'QBER':<8} {'Raw Chars':<14} {'Healed Chars':<16} {'Re-enc Chars':<16} "
          f"{'Raw Bits↓':<12} {'Healed Bits↓':<14}")

    for qber in TEST_QBER_LEVELS:
        raw_accs = []
        heal_accs = []
        reenc_accs = []
        raw_bits = []
        heal_bits = []

        for msg in TEST_MESSAGES:
            channel = QuantumChannel(attack_rate=qber)
            r = evaluate_message(encoder, channel, model, msg, qber)
            raw_accs.append(r['raw_accuracy'])
            heal_accs.append(r['healed_accuracy'])
            reenc_accs.append(r['reenc_accuracy'])
            raw_bits.append(r['raw_bit_errors'])
            heal_bits.append(r['healed_bit_errors'])

        print(f"  {qber*100:5.0f}%   {np.mean(raw_accs):10.1f}%   "
              f"{np.mean(heal_accs):12.1f}%   {np.mean(reenc_accs):12.1f}%   "
              f"{int(np.mean(raw_bits)):10,}   {int(np.mean(heal_bits)):12,}")

    print("\n  Key:")
    print("  - 'Raw Chars' = SDR majority-vote decode on noisy vector (no healing)")
    print("  - 'Healed Chars' = Decode after Neural Autoencoder denoises the vector")
    print("  - 'Re-enc Chars' = Decode noisy → re-encode (codebook manifold projection)")
    print("  - 'Bits↓' = remaining bit errors vs Alice's original vector")
    print()


if __name__ == '__main__':
    main()
