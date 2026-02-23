"""
Isolation Forest Leak Detection Service
Anomaly detection for water leakage identification
"""

import numpy as np
from typing import List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

# Try to import scikit-learn, handle if not available
try:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("Scikit-learn not installed. Using simple detection.")


class IsolationForestDetector:
    """Isolation Forest-based anomaly detection for leak detection"""
    
    def __init__(self, contamination: float = 0.1, n_estimators: int = 100):
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.model = None
        self.scaler = StandardScaler()
        self._init_model()
    
    def _init_model(self):
        """Initialize Isolation Forest model"""
        if SKLEARN_AVAILABLE:
            try:
                self.model = IsolationForest(
                    contamination=self.contamination,
                    n_estimators=self.n_estimators,
                    random_state=42
                )
                logger.info(f"Isolation Forest initialized with contamination={self.contamination}")
            except Exception as e:
                logger.error(f"Failed to initialize Isolation Forest: {e}")
                self.model = None
        else:
            logger.warning("Scikit-learn not available, using simple detection")
    
    def fit(self, data: List[List[float]]) -> bool:
        """
        Fit the model to historical data
        
        Args:
            data: list of feature vectors
            
        Returns:
            True if successful
        """
        if self.model is None:
            return False
        
        try:
            # Scale the data
            scaled_data = self.scaler.fit_transform(data)
            self.model.fit(scaled_data)
            logger.info("Isolation Forest model fitted")
            return True
        except Exception as e:
            logger.error(f"Isolation Forest fitting error: {e}")
            return False
    
    def predict(self, features: List[float]) -> bool:
        """
        Predict if current readings indicate a leak
        
        Args:
            features: current sensor readings
            
        Returns:
            True if anomaly (leak detected), False otherwise
        """
        if self.model is None:
            return self._simple_predict(features)
        
        try:
            scaled_features = self.scaler.transform([features])
            prediction = self.model.predict(scaled_features)
            # -1 means anomaly (leak), 1 means normal
            return prediction[0] == -1
        except Exception as e:
            logger.error(f"Isolation Forest prediction error: {e}")
            return self._simple_predict(features)
    
    def predict_proba(self, features: List[float]) -> float:
        """
        Get probability of being an anomaly
        
        Args:
            features: current sensor readings
            
        Returns:
            Anomaly score (higher = more likely to be anomaly)
        """
        if self.model is None:
            return 0.5
        
        try:
            scaled_features = self.scaler.transform([features])
            # Get decision function (lower = more anomalous)
            score = self.model.decision_function(scaled_features)
            # Convert to 0-1 range where 1 is most anomalous
            normalized = 1 / (1 + np.exp(-score[0]))
            return float(normalized)
        except Exception as e:
            logger.error(f"Error getting anomaly probability: {e}")
            return 0.5
    
    def detect_leakage(self, historical_data: List[List[float]], 
                       current_readings: List[float]) -> Tuple[bool, float]:
        """
        Full detection pipeline
        
        Args:
            historical_data: historical sensor readings for training
            current_readings: current sensor readings
           
        Returns:
            Tuple of (is_leak: bool, confidence: float)
        """
        # Fit model with historical data
        self.fit(historical_data)
        
        # Predict
        is_leak = self.predict(current_readings)
        confidence = self.predict_proba(current_readings)
        
        return is_leak, confidence
    
    def _simple_predict(self, features: List[float]) -> bool:
        """Simple anomaly detection fallback"""
        # Check for sudden spikes or drops
        if len(features) < 2:
            return False
        
        # Simple threshold-based detection
        mean = np.mean(features[:-1])
        std = np.std(features[:-1]) if len(features) > 1 else 1
        
        if std == 0:
            std = 1
            
        current = features[-1]
        z_score = abs(current - mean) / std
        
        # If z-score > 2, consider it an anomaly
        return z_score > 2


# Global detector instance
_detector: Optional[IsolationForestDetector] = None


def get_detector(contamination: float = 0.1) -> IsolationForestDetector:
    """Get or create detector instance"""
    global _detector
    if _detector is None:
        _detector = IsolationForestDetector(contamination)
    return _detector


def detect_leakage(values: List[float], threshold: float = 0.5) -> bool:
    """
    Convenience function to detect water leakage
    
    Args:
        values: list of water usage readings
        threshold: anomaly threshold
        
    Returns:
        True if leak detected
    """
    detector = get_detector()
    
    if len(values) < 10:
        # Not enough data, use simple detection
        return detector._simple_predict(values)
    
    # Use last N readings as features
    features = values[-10:]
    is_leak = detector.predict(features)
    confidence = detector.predict_proba(features)
    
    return is_leak and confidence > threshold
