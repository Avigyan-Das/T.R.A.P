"""
bob_healer.py — Real Denoising Autoencoder for QKD Healing

This autoencoder is trained on DIVERSE random strings — not a single target.
During inference, it receives ONLY the noisy vector and outputs a denoised vector.
It never sees Alice's original — it learns the statistical structure of valid
circular-shift encoded HVs and pushes noisy inputs toward that manifold.
"""

import torch
import torch.nn as nn
import numpy as np


class DenoisingAutoencoder(nn.Module):
    """
    A bottleneck autoencoder that learns the manifold of valid
    circular-shift encoded hyperdimensional vectors.

    Input:  noisy binary HV (D dimensions)
    Output: denoised HV (D dimensions, sigmoid probabilities)

    The bottleneck forces the network to learn a compressed representation
    of "what valid encodings look like" rather than memorizing specific vectors.
    """

    def __init__(self, dim=10000, hidden1=512, bottleneck=128):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(dim, hidden1),
            nn.BatchNorm1d(hidden1),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden1, bottleneck),
            nn.BatchNorm1d(bottleneck),
            nn.ReLU(),
        )
        self.decoder = nn.Sequential(
            nn.Linear(bottleneck, hidden1),
            nn.BatchNorm1d(hidden1),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden1, dim),
            nn.Sigmoid(),  # Output probabilities for each bit
        )

    def forward(self, x):
        z = self.encoder(x)
        out = self.decoder(z)
        return out


def generate_random_string(min_len=5, max_len=25):
    """Generate a random printable ASCII string."""
    length = np.random.randint(min_len, max_len + 1)
    chars = [chr(np.random.randint(32, 127)) for _ in range(length)]
    return ''.join(chars)


def generate_training_data(encoder, channel_class, num_strings=500,
                           noise_variants=8, qber_range=(0.20, 0.50)):
    """
    Generate training pairs: (noisy_HV, clean_HV) from diverse random strings.

    The target message ("Hello Quantum World") is EXCLUDED from training.
    """
    clean_list = []
    noisy_list = []

    for i in range(num_strings):
        # Generate random text
        text = generate_random_string()

        # Encode to clean HV
        clean_hv = encoder.encode(text)

        # Create multiple noisy variants at different QBER levels
        for _ in range(noise_variants):
            qber = np.random.uniform(*qber_range)
            channel = channel_class(attack_rate=qber)
            noisy_hv, _, _ = channel.transmit(clean_hv)

            clean_list.append(clean_hv.copy())
            noisy_list.append(noisy_hv.copy())

    clean_array = np.array(clean_list, dtype=np.float32)
    noisy_array = np.array(noisy_list, dtype=np.float32)
    return noisy_array, clean_array


def train_healer(model, noisy_data, clean_data, epochs=60, batch_size=64, lr=1e-3):
    """Train the denoising autoencoder."""
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = model.to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = nn.BCELoss()

    dataset = torch.utils.data.TensorDataset(
        torch.tensor(noisy_data),
        torch.tensor(clean_data)
    )
    loader = torch.utils.data.DataLoader(dataset, batch_size=batch_size, shuffle=True)

    model.train()
    loss_history = []

    for epoch in range(epochs):
        epoch_loss = 0.0
        count = 0
        for noisy_batch, clean_batch in loader:
            noisy_batch = noisy_batch.to(device)
            clean_batch = clean_batch.to(device)

            output = model(noisy_batch)
            loss = criterion(output, clean_batch)

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            epoch_loss += loss.item() * noisy_batch.size(0)
            count += noisy_batch.size(0)

        avg_loss = epoch_loss / count
        loss_history.append(avg_loss)
        if (epoch + 1) % 10 == 0:
            print(f"  Epoch {epoch+1}/{epochs} — Loss: {avg_loss:.6f}")

    return loss_history


def heal_vector(model, noisy_hv):
    """
    Use the trained model to denoise a single HV.
    Input: noisy binary HV (numpy array)
    Output: healed binary HV (numpy array)

    The model ONLY sees the noisy vector. It has NO access to the clean original.
    """
    device = next(model.parameters()).device
    model.eval()
    with torch.no_grad():
        x = torch.tensor(noisy_hv, dtype=torch.float32).unsqueeze(0).to(device)
        probs = model(x).cpu().numpy()[0]
        # Threshold probabilities to binary
        healed = (probs > 0.5).astype(np.float32)
    return healed


def save_model(model, path="healer_model.pth"):
    """Save the model weights to a file."""
    torch.save(model.state_dict(), path)
    print(f"    Model saved to {path}")


def load_model(model, path="healer_model.pth"):
    """Load the model weights from a file."""
    import os
    if os.path.exists(path):
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        model.load_state_dict(torch.load(path, map_location=device))
        model.to(device)
        model.eval()
        return True
    return False
