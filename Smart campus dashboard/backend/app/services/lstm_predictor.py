"""
LSTM Footfall Prediction Service
Improved version with bug fixes, normalization, safe prediction, and better fallbacks.
"""

import numpy as np
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

# Try to import TensorFlow/Keras safely
try:
    import tensorflow.keras.models
    KERAS_AVAILABLE = True
except Exception:
    KERAS_AVAILABLE = False
    logger.warning("TensorFlow/Keras not available. Using fallback predictor.")


class LSTMPredictor:
    """LSTM-based footfall prediction with fallback support"""

    def __init__(self, model_path: Optional[str] = None, sequence_length: int = 24):
        self.model_path = model_path
        self.model = None
        self.sequence_length = sequence_length
        
        # Optional: normalization state (updated dynamically)
        self.scale_min = None
        self.scale_max = None
        
        self._load_model()

    # ----------------------------------------------------------------------
    # Model Loading
    # ----------------------------------------------------------------------
    def _load_model(self):
        """Load LSTM model if available"""
        if not KERAS_AVAILABLE or not self.model_path:
            logger.warning("⚠ LSTM model not available. Using fallback PCA model.")
            return
        
        try:
            self.model = tensorflow.keras.models.load_model(self.model_path)
            logger.info(f"✅ LSTM model loaded successfully: {self.model_path}")
        except Exception as e:
            logger.error(f"❌ Failed to load LSTM model: {e}")
            self.model = None

    # ----------------------------------------------------------------------
    # Prediction
    # ----------------------------------------------------------------------
    def predict(self, sequence: List[float]) -> int:
        """
        Predict next footfall value.

        Args:
            sequence: Historical footfall sequence
        
        Returns:
            Single future predicted value (>= 0)
        """

        # Basic validation
        if not isinstance(sequence, list) or len(sequence) == 0:
            logger.error("Invalid sequence supplied to predictor")
            return 0

        # If model unavailable → fallback
        if self.model is None:
            return self._simple_predict(sequence)

        try:
            seq = self._prepare_sequence(sequence)

            # Run LSTM
            prediction = self.model.predict(seq, verbose=0)

            # Ensure numeric
            pred_value = float(prediction[0][0])

            # Apply inverse scaling if needed
            pred_value = self._inverse_scale(pred_value)

            # Prevent negative outputs
            return int(max(pred_value, 0))

        except Exception as e:
            logger.error(f"❌ LSTM prediction error: {e}")
            return self._simple_predict(sequence)

    # ----------------------------------------------------------------------
    # Multi-step Prediction
    # ----------------------------------------------------------------------
    def predict_multi_step(self, sequence: List[float], steps: int = 24) -> List[int]:
        """Generate multiple time-steps into the future"""
        if len(sequence) == 0:
            return [0] * steps

        predictions = []
        current_seq = list(sequence[-self.sequence_length:])

        for _ in range(steps):
            next_value = self.predict(current_seq)
            predictions.append(next_value)

            # Sliding window update
            current_seq.append(next_value)
            current_seq = current_seq[-self.sequence_length:]

        return predictions

    # ----------------------------------------------------------------------
    # Fallback Predictor
    # ----------------------------------------------------------------------
    def _simple_predict(self, sequence: List[float]) -> int:
        """Weighted moving average fallback"""
        seq = np.array(sequence)

        # Weighted (recent data more important)
        weights = np.linspace(1, 2, len(seq))
        value = float(np.average(seq, weights=weights))

        return max(int(value), 0)

    # ----------------------------------------------------------------------
    # Utility: Prepare Sequence for LSTM
    # ----------------------------------------------------------------------
    def _prepare_sequence(self, sequence: List[float]) -> np.ndarray:
        """Handle sequence normalization and padding"""

        seq = np.array(sequence[-self.sequence_length:], dtype=float)

        # If sequence is shorter → pad with last value
        if len(seq) < self.sequence_length:
            pad_count = self.sequence_length - len(seq)
            seq = np.pad(seq, (pad_count, 0), mode="edge")

        # Save scaling parameters for inverse transform
        self.scale_min = float(np.min(seq))
        self.scale_max = float(np.max(seq))

        # Avoid division by zero
        if self.scale_max == self.scale_min:
            seq_norm = seq / (self.scale_max + 1)
        else:
            seq_norm = (seq - self.scale_min) / (self.scale_max - self.scale_min)

        return seq_norm.reshape(1, self.sequence_length, 1)

    # ----------------------------------------------------------------------
    # Utility: Inverse Scaling
    # ----------------------------------------------------------------------
    def _inverse_scale(self, value: float) -> float:
        """Reverse normalization"""
        if self.scale_min is None or self.scale_max is None:
            return value  # no scaling applied

        return value * (self.scale_max - self.scale_min) + self.scale_min


# ----------------------------------------------------------------------
# Global Predictor Instance (Singleton)
# ----------------------------------------------------------------------
_predictor: Optional[LSTMPredictor] = None


def get_predictor(model_path: Optional[str] = None) -> LSTMPredictor:
    """Return singleton predictor instance"""
    global _predictor
    if _predictor is None:
        _predictor = LSTMPredictor(model_path)
    return _predictor


# ----------------------------------------------------------------------
# Convenience Function
# ----------------------------------------------------------------------
def predict_footfall_lstm(sequence: List[float], model_path: Optional[str] = None) -> int:
    """Convenience wrapper for footfall prediction"""
    predictor = get_predictor(model_path)
    return predictor.predict(sequence)