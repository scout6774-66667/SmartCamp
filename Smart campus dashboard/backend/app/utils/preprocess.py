"""
Video Frame Preprocessing Utilities
Image preprocessing for AI/ML models
"""

import cv2
import numpy as np
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class Preprocessor:
    """Video frame preprocessor"""
    
    def __init__(self, target_size: Tuple[int, int] = (640, 640)):
        self.target_size = target_size
    
    def resize(self, frame: np.ndarray) -> np.ndarray:
        """Resize frame to target size"""
        return cv2.resize(frame, self.target_size)
    
    def normalize(self, frame: np.ndarray) -> np.ndarray:
        """Normalize pixel values"""
        return frame.astype(np.float32) / 255.0
    
    def enhance_contrast(self, frame: np.ndarray) -> np.ndarray:
        """Enhance image contrast using CLAHE"""
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        enhanced = cv2.merge([l, a, b])
        return cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
    
    def denoise(self, frame: np.ndarray) -> np.ndarray:
        """Remove noise from frame"""
        return cv2.fastNlMeansDenoisingColored(frame, None, 10, 10, 7, 21)
    
    def crop_roi(self, frame: np.ndarray, roi: Tuple[int, int, int, int]) -> np.ndarray:
        """
        Crop region of interest
        
        Args:
            frame: input frame
            roi: (x, y, width, height)
        """
        x, y, w, h = roi
        return frame[y:y+h, x:x+w]
    
    def preprocess(self, frame: np.ndarray, 
                   enhance: bool = True,
                   normalize: bool = False) -> np.ndarray:
        """
        Full preprocessing pipeline
        
        Args:
            frame: input frame
            enhance: apply contrast enhancement
            normalize: normalize pixel values
            
        Returns:
            Preprocessed frame
        """
        processed = frame.copy()
        
        if enhance:
            processed = self.enhance_contrast(processed)
        
        processed = self.resize(processed)
        
        if normalize:
            processed = self.normalize(processed)
        
        return processed


def preprocess_frame(frame: np.ndarray, 
                     target_size: Tuple[int, int] = (640, 640),
                     enhance: bool = True) -> np.ndarray:
    """
    Convenience function to preprocess a frame
    
    Args:
        frame: input frame
        target_size: target size for resizing
        enhance: apply contrast enhancement
        
    Returns:
        Preprocessed frame
    """
    preprocessor = Preprocessor(target_size)
    return preprocessor.preprocess(frame, enhance=enhance)


def extract_detection_box(frame: np.ndarray, 
                         detection) -> np.ndarray:
    """
    Extract detection region from frame
    
    Args:
        frame: input frame
        detection: detection object with box attribute
        
    Returns:
        Cropped detection region
    """
    if hasattr(detection, 'box'):
        box = detection.box
        x1, y1, x2, y2 = map(int, box)
        return frame[y1:y2, x1:x2]
    return frame


def create_heatmap(frames: list, alpha: float = 0.5) -> np.ndarray:
    """
    Create heatmap from multiple frames
    
    Args:
        frames: list of frames
        alpha: blending factor
        
    Returns:
        Heatmap image
    """
    if not frames:
        return np.zeros((480, 640, 3), dtype=np.uint8)
    
    # Accumulate frames
    accumulator = np.zeros((frames[0].shape[0], frames[0].shape[1]), dtype=np.float32)
    
    for frame in frames:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        accumulator += gray
    
    # Normalize
    accumulator = cv2.normalize(accumulator, None, 0, 255, cv2.NORM_MINMAX)
    accumulator = accumulator.astype(np.uint8)
    
    # Apply colormap
    heatmap = cv2.applyColorMap(accumulator, cv2.COLORMAP_JET)
    
    return heatmap
