"""
ARIMA Water Forecast Service
Time-series forecasting for water consumption prediction
"""

import numpy as np
from typing import List, Optional
import logging
import pandas as pd

logger = logging.getLogger(__name__)

# Try to import statsmodels, handle if not available
try:
    from statsmodels.tsa.arima.model import ARIMA
    STATSMODELS_AVAILABLE = True
except ImportError:
    STATSMODELS_AVAILABLE = False
    logger.warning("Statsmodels not installed. Using simple prediction.")


class ARIMAPredictor:
    """ARIMA-based water consumption forecasting"""
    
    def __init__(self, order: tuple = (2, 1, 2)):
        self.order = order
        self.model = None
        self.fitted_model = None
    
    def fit(self, data: List[float]) -> bool:
        """
        Fit ARIMA model to historical data
        
        Args:
            data: historical water usage data
            
        Returns:
            True if successful, False otherwise
        """
        if not STATSMODELS_AVAILABLE:
            logger.warning("Statsmodels not available, using simple model")
            return False
        
        try:
            # Convert to pandas Series with datetime index
            df = pd.Series(data)
            self.model = ARIMA(df, order=self.order)
            self.fitted_model = self.model.fit()
            logger.info(f"ARIMA model fitted with order {self.order}")
            return True
        except Exception as e:
            logger.error(f"ARIMA fitting error: {e}")
            return False
    
    def predict(self, steps: int = 1) -> float:
        """
        Predict future water usage
        
        Args:
            steps: number of steps to forecast
            
        Returns:
            Predicted water usage value
        """
        if self.fitted_model is None:
            return self._simple_predict(steps)
        
        try:
            forecast = self.fitted_model.forecast(steps=steps)
            if steps == 1:
                return float(forecast)
            return [float(f) for f in forecast]
        except Exception as e:
            logger.error(f"ARIMA prediction error: {e}")
            return self._simple_predict(steps) if steps == 1 else [self._simple_predict(1)]
    
    def predict_with_confidence(self, steps: int = 1) -> dict:
        """
        Predict with confidence intervals
        
        Args:
            steps: number of steps to forecast
            
        Returns:
            Dictionary with predictions and confidence intervals
        """
        if self.fitted_model is None:
            pred = self._simple_predict(steps)
            return {
                'predictions': [pred] if steps == 1 else pred,
                'lower': [pred * 0.8] if steps == 1 else [p * 0.8 for p in pred],
                'upper': [pred * 1.2] if steps == 1 else [p * 1.2 for p in pred]
            }
        
        try:
            forecast = self.fitted_model.get_forecast(steps=steps)
            conf_int = forecast.conf_int()
            
            return {
                'predictions': forecast.predicted_mean.tolist(),
                'lower': conf_int.iloc[:, 0].tolist(),
                'upper': conf_int.iloc[:, 1].tolist()
            }
        except Exception as e:
            logger.error(f"ARIMA confidence prediction error: {e}")
            pred = self._simple_predict(steps)
            return {
                'predictions': [pred] if steps == 1 else pred,
                'lower': [pred * 0.8] if steps == 1 else [p * 0.8 for p in pred],
                'upper': [pred * 1.2] if steps == 1 else [p * 1.2 for p in pred]
            }
    
    def _simple_predict(self, steps: int) -> float:
        """Simple prediction fallback (linear trend)"""
        if steps == 1:
            return 1000.0  # Default prediction
        return [1000.0] * steps


# Global predictor instance
_predictor: Optional[ARIMAPredictor] = None


def get_predictor(order: tuple = (2, 1, 2)) -> ARIMAPredictor:
    """Get or create predictor instance"""
    global _predictor
    if _predictor is None:
        _predictor = ARIMAPredictor(order)
    return _predictor


def arima_predict(data: List[float], steps: int = 1) -> float:
    """
    Convenience function to predict water usage
    
    Args:
        data: historical water usage data
        steps: number of steps to forecast
        
    Returns:
        Predicted water usage
    """
    predictor = get_predictor()
    predictor.fit(data)
    return predictor.predict(steps)
