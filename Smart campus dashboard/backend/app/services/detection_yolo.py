"""
YOLOv8 People Detection Service
Real-time object detection from CCTV RTSP streams
"""

import numpy as np
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

# Try to import ultralytics, handle if not available
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    logger.warning("Ultralytics not installed. Using mock detection.")

class YOLODetector:
    """YOLOv8-based people detection"""
    
    def __init__(self, model_path: str = "yolov8n.pt"):
        self.model_path = model_path
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load YOLO model"""
        if YOLO_AVAILABLE:
            try:
                self.model = YOLO(self.model_path)
                logger.info(f"YOLO model loaded: {self.model_path}")
            except Exception as e:
                logger.error(f"Failed to load YOLO model: {e}")
                self.model = None
        else:
            logger.warning("YOLO not available, using mock detection")
    
    def detect(self, frame: np.ndarray) -> Tuple[int, List]:
        """
        Detect people in a frame
        
        Args:
            frame: numpy array image (BGR format from OpenCV)
            
        Returns:
            Tuple of (count, detections)
            - count: number of people detected
            - detections: list of detection boxes
        """
        if self.model is None:
            # Return mock detection for demo purposes
            return self._mock_detect(frame)
        
        try:
            results = self.model(frame)[0]
            # Class 0 is 'person' in COCO dataset
            people = [r for r in results.boxes if int(r.cls) == 0]
            count = len(people)
            return count, people
        except Exception as e:
            logger.error(f"Detection error: {e}")
            return 0, []
    
    def _mock_detect(self, frame: np.ndarray) -> Tuple[int, List]:
        """Mock detection for testing without model"""
        # Simulate detection based on frame size
        h, w = frame.shape[:2]
        # Random count between 0-10 for demo
        count = int(np.random.randint(0, 10))
        return count, []


# Global detector instance
_detector: Optional[YOLODetector] = None


def get_detector(model_path: str = "yolov8n.pt") -> YOLODetector:
    """Get or create detector instance"""
    global _detector
    if _detector is None:
        _detector = YOLODetector(model_path)
    return _detector


def detect_people(frame: np.ndarray, model_path: str = "yolov8n.pt") -> Tuple[int, List]:
    """
    Convenience function to detect people in a frame
    
    Args:
        frame: numpy array image
        model_path: path to YOLO model
        
    Returns:
        Tuple of (count, detections)
    """
    detector = get_detector(model_path)
    return detector.detect(frame)
