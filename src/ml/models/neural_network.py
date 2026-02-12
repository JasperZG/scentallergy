"""Neural Network model for allergen prediction."""

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

from src.ml.models.base import BaseAllergenModel


class AllergenPredictorNetwork(nn.Module):
    """
    Multi-label neural network for allergen prediction.

    Architecture:
    - Input layer
    - Multiple hidden layers with BatchNorm, ReLU, Dropout
    - Output layer with Sigmoid (26 outputs for 26 allergens)
    """

    def __init__(
        self,
        input_size: int,
        hidden_sizes: List[int] = [512, 256, 128],
        dropout: float = 0.3,
        num_allergens: int = 26,
    ):
        """
        Initialize neural network.

        Args:
            input_size: Number of input features
            hidden_sizes: Sizes of hidden layers
            dropout: Dropout probability
            num_allergens: Number of output classes (26)
        """
        super().__init__()

        self.input_size = input_size
        self.hidden_sizes = hidden_sizes
        self.dropout = dropout
        self.num_allergens = num_allergens

        layers = []
        prev_size = input_size

        for hidden_size in hidden_sizes:
            layers.extend([
                nn.Linear(prev_size, hidden_size),
                nn.BatchNorm1d(hidden_size),
                nn.ReLU(),
                nn.Dropout(dropout),
            ])
            prev_size = hidden_size

        layers.extend([
            nn.Linear(prev_size, num_allergens),
            nn.Sigmoid(),
        ])

        self.network = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass."""
        return self.network(x)


class NeuralNetworkAllergenModel(BaseAllergenModel):
    """
    Neural Network model for allergen prediction.

    Uses PyTorch with BCE loss for multi-label classification.
    """

    def __init__(
        self,
        hidden_sizes: List[int] = [512, 256, 128],
        dropout: float = 0.3,
        learning_rate: float = 0.001,
        epochs: int = 100,
        batch_size: int = 32,
        patience: int = 15,
        device: Optional[str] = None,
    ):
        """
        Initialize Neural Network model.

        Args:
            hidden_sizes: Sizes of hidden layers
            dropout: Dropout probability
            learning_rate: Adam learning rate
            epochs: Maximum training epochs
            batch_size: Training batch size
            patience: Early stopping patience
            device: 'cuda', 'cpu', or None for auto-detect
        """
        super().__init__("neural_network")

        self.hidden_sizes = hidden_sizes
        self.dropout = dropout
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.batch_size = batch_size
        self.patience = patience

        # Set device
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        self.model: Optional[AllergenPredictorNetwork] = None
        self.training_history: List[Dict[str, float]] = []

    def fit(
        self,
        X_train: pd.DataFrame,
        Y_train: np.ndarray,
        X_val: Optional[pd.DataFrame] = None,
        Y_val: Optional[np.ndarray] = None,
        class_weights: Optional[Dict[int, Dict[int, float]]] = None,
    ) -> "NeuralNetworkAllergenModel":
        """
        Fit the neural network.

        Args:
            X_train: Training features
            Y_train: Training labels (n_samples, 26)
            X_val: Validation features (for early stopping)
            Y_val: Validation labels
            class_weights: Not used (BCELoss used instead)
        """
        self._feature_names = list(X_train.columns)
        input_size = X_train.shape[1]

        # Create model
        self.model = AllergenPredictorNetwork(
            input_size=input_size,
            hidden_sizes=self.hidden_sizes,
            dropout=self.dropout,
            num_allergens=self.n_allergens,
        ).to(self.device)

        # Convert to tensors
        X_train_t = torch.FloatTensor(X_train.values).to(self.device)
        Y_train_t = torch.FloatTensor(Y_train).to(self.device)

        # Create data loader
        train_dataset = TensorDataset(X_train_t, Y_train_t)
        train_loader = DataLoader(
            train_dataset, batch_size=self.batch_size, shuffle=True
        )

        # Validation data
        if X_val is not None and Y_val is not None:
            X_val_t = torch.FloatTensor(X_val.values).to(self.device)
            Y_val_t = torch.FloatTensor(Y_val).to(self.device)
        else:
            X_val_t = None
            Y_val_t = None

        # Loss and optimizer
        criterion = nn.BCELoss()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=self.learning_rate)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, mode="min", patience=5, factor=0.5
        )

        # Training loop
        best_val_loss = float("inf")
        patience_counter = 0
        best_state = None

        for epoch in range(self.epochs):
            # Training
            self.model.train()
            train_loss = 0.0

            for batch_X, batch_Y in train_loader:
                optimizer.zero_grad()
                outputs = self.model(batch_X)
                loss = criterion(outputs, batch_Y)
                loss.backward()
                optimizer.step()
                train_loss += loss.item()

            train_loss /= len(train_loader)

            # Validation
            val_loss = None
            if X_val_t is not None:
                self.model.eval()
                with torch.no_grad():
                    val_outputs = self.model(X_val_t)
                    val_loss = criterion(val_outputs, Y_val_t).item()

                scheduler.step(val_loss)

                # Early stopping
                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    best_state = self.model.state_dict().copy()
                    patience_counter = 0
                else:
                    patience_counter += 1

                if patience_counter >= self.patience:
                    break

            # Record history
            self.training_history.append({
                "epoch": epoch + 1,
                "train_loss": train_loss,
                "val_loss": val_loss,
            })

        # Load best state
        if best_state is not None:
            self.model.load_state_dict(best_state)

        self.model.eval()
        self._is_fitted = True
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict probabilities for all allergens.

        Args:
            X: Features

        Returns:
            Probabilities (n_samples, 26)
        """
        if not self._is_fitted or self.model is None:
            raise RuntimeError("Model must be fitted before prediction")

        self.model.eval()
        X_t = torch.FloatTensor(X.values).to(self.device)

        with torch.no_grad():
            proba = self.model(X_t).cpu().numpy()

        return proba

    def get_feature_importance(self) -> Dict[str, Dict[str, float]]:
        """
        Get feature importance using input gradient analysis.

        Note: Neural network feature importance is approximate.
        For better explanations, use SHAP (see explainer.py).

        Returns:
            Dictionary mapping allergen_name -> {feature_name: importance}
        """
        if not self._is_fitted or self.model is None:
            raise RuntimeError("Model must be fitted first")

        # Get first layer weights as approximation
        first_layer = None
        for layer in self.model.network:
            if isinstance(layer, nn.Linear):
                first_layer = layer
                break

        if first_layer is None:
            return {}

        # Weight magnitude as importance
        weights = first_layer.weight.detach().cpu().numpy()  # (hidden_size, input_size)

        # Aggregate across hidden units
        importance_values = np.abs(weights).mean(axis=0)  # (input_size,)

        importance = {}
        for j, allergen_name in enumerate(self.ALLERGEN_NAMES):
            feature_importance = dict(
                zip(self._feature_names, importance_values)
            )
            importance[allergen_name] = feature_importance

        return importance

    def get_model(self) -> Optional[AllergenPredictorNetwork]:
        """Get the underlying PyTorch model."""
        return self.model

    def set_model(self, model: AllergenPredictorNetwork) -> None:
        """Set the underlying PyTorch model (for loading)."""
        self.model = model.to(self.device)
        self.model.eval()
        self._is_fitted = True

    def get_model_config(self) -> Dict[str, Any]:
        """Get model configuration for reconstruction."""
        return {
            "input_size": self.model.input_size if self.model else 0,
            "hidden_sizes": self.hidden_sizes,
            "dropout": self.dropout,
            "num_allergens": self.n_allergens,
        }
