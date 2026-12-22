import torch
from torch import nn

class WindowAutoencoder(nn.Module):
    """Dense autoencoder over a (window x n_features) telemetry window."""
    def __init__(self, window: int = 32, n_features: int = 4, hidden: int = 64, bottleneck: int = 16):
        super().__init__()
        self.window, self.n_features = window, n_features
        d = window * n_features
        self.encoder = nn.Sequential(
            nn.Linear(d, hidden), nn.ReLU(),
            nn.Linear(hidden, bottleneck),
        )
        self.decoder = nn.Sequential(
            nn.Linear(bottleneck, hidden), nn.ReLU(),
            nn.Linear(hidden, d),
        )
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        z = self.encoder(x.flatten(1))
        return self.decoder(z).view(-1, self.window, self.n_features)
