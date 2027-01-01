"""Shared PyTorch neural network architectures matching CareerLens_AI.ipynb."""

import torch
import torch.nn as nn
from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence


class ResumeANN(nn.Module):
    """Multi-layer perceptron for TF-IDF resume classification."""

    def __init__(
        self,
        input_dim: int,
        hidden1: int,
        hidden2: int,
        num_classes: int,
        dropout: float = 0.35,
    ) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden1),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden1, hidden2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden2, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class SequenceClassifier(nn.Module):
    """Packed RNN / LSTM / BiLSTM classifier with masked mean pooling."""

    def __init__(
        self,
        vocab_size: int,
        embed_dim: int,
        hidden_dim: int,
        num_classes: int,
        rnn_type: str = "bilstm",
        pretrained_emb=None,
        dropout: float = 0.35,
    ) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        if pretrained_emb is not None:
            self.embedding.weight.data.copy_(torch.tensor(pretrained_emb))
        bidir = rnn_type == "bilstm"
        if rnn_type == "rnn":
            self.rnn = nn.RNN(embed_dim, hidden_dim, batch_first=True, nonlinearity="tanh")
        else:
            self.rnn = nn.LSTM(
                embed_dim,
                hidden_dim,
                batch_first=True,
                bidirectional=bidir,
                num_layers=1,
            )
        out_dim = hidden_dim * (2 if bidir else 1)
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(out_dim, num_classes)

    def forward(self, x: torch.Tensor, lengths: torch.Tensor | None = None) -> torch.Tensor:
        if lengths is None:
            lengths = (x != 0).sum(dim=1).clamp(min=1)
        emb = self.dropout(self.embedding(x))
        packed = pack_padded_sequence(emb, lengths.cpu(), batch_first=True, enforce_sorted=False)
        packed_out, _ = self.rnn(packed)
        out, _ = pad_packed_sequence(packed_out, batch_first=True, total_length=x.size(1))
        mask = (x != 0).unsqueeze(-1).float()
        pooled = (out * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-6)
        return self.fc(self.dropout(pooled))
