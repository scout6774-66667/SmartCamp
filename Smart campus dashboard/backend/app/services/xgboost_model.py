"""
XGBoost Equipment Failure Prediction Service
Classification model for predictive maintenance
"""

import numpy as np
from typing import List, Optional, Dict, Tuple
import logging
import json

logger = logging.getLogger(__name__)

# Try to import XGBoost, handle if not available
try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    logger.warning("XGBoost not installed. Using simple prediction.")


class XGBoostPredictor:
    """XGBoost-based equipment failure prediction"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load XGBoost model"""
        if XGBOOST_AVAILABLE and self.model_path:
            try:
                self.model = xgb.XGBClassifier()
                self.model.load_model(self.model_path)
                logger.info(f"XGBoost model loaded: {self.model_path}")
            except Exception as e:
                logger.error(f"Failed to load XGBoost model: {e}")
                self.model = None
        else:
            logger.warning("XGBoost model not available, using simple prediction")
    
    def predict(self, features: List[float]) -> int:
        """
        Predict equipment failure probability
        
        Args:
            features: equipment sensor features
            
        Returns:
            0 = normal, 1 = failure predicted
        """
        if self.model is None:
            return self._simple_predict(features)
        
        try:
            prediction = self.model.predict([features])[0]
            return int(prediction)
        except Exception as e:
            logger.error(f"XGBoost prediction error: {e}")
            return self._simple_predict(features)
    
    def predict_proba(self, features: List[float]) -> float:
        """
        Get probability of failure
        
        Args:
            features: equipment sensor features
            
        Returns:
            Failure probability (0-1)
        """
        if self.model is None:
            return self._simple_proba(features)
        
        try:
            proba = self.model.predict_proba([features])[0]
            # Return probability of failure (class 1)
            return float(proba[1])
        except Exception as e:
            logger.error(f"XGBoost probability error: {e}")
            return self._simple_proba(features)
    
    def predict_health_score(self, features: List[float]) -> int:
        """
        Predict equipment health score (0-100)
        
        Args:
            features: equipment sensor features
            
        Returns:
            Health score (0-100)
        """
        failure_prob = self.predict_proba(features)
        # Convert failure probability to health score
        health = int((1 - failure_prob) * 100)
        return max(0, min(100, health))
    
    def predict_rul(self, features: List[float], 
                   degradation_rate: float = 0.1) -> int:
        """
        Estimate Remaining Useful Life (RUL)
        
        Args:
            features: equipment sensor features
            degradation_rate: daily degradation rate
            
        Returns:
            RUL in days
        """
        health = self.predict_health_score(features)
        if health >= 80:
            return int((100 - health) / degradation_rate) + 30
        elif health >= 50:
            return int((100 - health) / degradation_rate) + 15
        else:
            return int((100 - health) / degradation_rate)
    
    def get_status(self, features: List[float]) -> str:
        """
        Get equipment status
        
        Args:
            features: equipment sensor features
            
        Returns:
            Status: 'normal', 'watch', or 'critical'
        """
        health = self.predict_health_score(features)
        
        if health >= 70:
            return 'normal'
        elif health >= 40:
            return 'watch'
        else:
            return 'critical'
    
    def _simple_predict(self, features: List[float]) -> int:
        """Simple prediction fallback"""
        # Use simple threshold-based logic
        if len(features) < 3:
            return 0
        
        # Check for anomalous patterns
        recent = np.mean(features[-3:])
        baseline = np.mean(features[:-3]) if len(features) > 3 else recent
        
        if baseline > 0 and recent > baseline * 1.5:
            return 1  # Potential failure
        return 0
    
    def _simple_proba(self, features: List[float]) -> float:
        """Simple probability fallback"""
        if len(features) < 3:
            return 0.1
        
        recent = np.mean(features[-3:])
        baseline = np.mean(features[:-3]) if len(features) > 3 else recent
        
        if baseline == 0:
            return 0.1
        
        ratio = recent / baseline
        if ratio > 2:
            return 0.9
        elif ratio > 1.5:
            return 0.6
        else:
            return 0.1


# Global predictor instance
_predictor: Optional[XGBoostPredictor] = None


def get_predictor(model_path: Optional[str] = None) -> XGBoostPredictor:
    """Get or create predictor instance"""
    global _predictor
    if _predictor is None:
        _predictor = XGBoostPredictor(model_path)
    return _predictor


def predict_failure(features: List[float], model_path: Optional[str] = None) -> int:
    """
    Convenience function to predict equipment failure
    
    Args:
        features: equipment sensor features
        model_path: optional path to XGBoost model
        
    Returns:
        0 = normal, 1 = failure predicted
    """
    predictor = get_predictor(model_path)
    return predictor.predict(features)


def get_health_score(features: List[float], model_path: Optional[str] = None) -> int:
    """
    Get equipment health score
    
    Args:
        features: equipment sensor features
        model_path: optional path to XGBoost model
        
    Returns:
        Health score (0-100)
    """
    predictor = get_predictor(model_path)
    return predictor.predict_health_score(features)
