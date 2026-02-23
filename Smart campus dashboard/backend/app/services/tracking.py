"""
DeepSORT Object Tracking Service
Multi-object tracking for accurate people counting
"""

import numpy as np
from typing import List, Tuple, Optional, Dict
import logging

logger = logging.getLogger(__name__)

# Try to import deep_sort_realtime, handle if not available
try:
    from deep_sort_realtime.deepsort_tracker import DeepSort
    DEEPSORT_AVAILABLE = True
except ImportError:
    DEEPSORT_AVAILABLE = False
    logger.warning("DeepSORT not installed. Using simple tracking.")


class ObjectTracker:
    """DeepSORT-based object tracking"""
    
    def __init__(self, max_age: int = 30, n_init: int = 3):
        self.max_age = max_age
        self.n_init = n_init
        self.tracker = None
        self._init_tracker()
    
    def _init_tracker(self):
        """Initialize DeepSORT tracker"""
        if DEEPSORT_AVAILABLE:
            try:
                self.tracker = DeepSort(
                    max_age=self.max_age,
                    n_init=self.n_init
                )
                logger.info("DeepSORT tracker initialized")
            except Exception as e:
                logger.error(f"Failed to initialize DeepSORT: {e}")
                self.tracker = None
        else:
            logger.warning("DeepSORT not available, using simple tracking")
    
    def update(self, detections: List, frame: Optional[np.ndarray] = None) -> List[Dict]:
        """
        Update tracker with new detections
        
        Args:
            detections: list of detections in format [[x1,y1,x2,y2, score], ...]
            frame: optional frame for visual tracking
            
        Returns:
            List of track dictionaries with id, bbox, confidence
        """
        if self.tracker is None:
            return self._simple_track(detections)
        
        try:
            if len(detections) == 0:
                tracks = self.tracker.update_tracks([], frame=frame)
            else:
                tracks = self.tracker.update_tracks(detections, frame=frame)
            
            result = []
            for track in tracks:
                if track.is_confirmed():
                    result.append({
                        'track_id': track.track_id,
                        'bbox': track.to_tlbr(),  # top-left, bottom-right
                        'confidence': track.det_conf,
                        'age': track.age
                    })
            return result
        except Exception as e:
            logger.error(f"Tracking error: {e}")
            return []
    
    def _simple_track(self, detections: List) -> List[Dict]:
        """Simple tracking fallback without DeepSORT"""
        result = []
        for i, det in enumerate(detections):
            result.append({
                'track_id': i,
                'bbox': det[:4],
                'confidence': det[4] if len(det) > 4 else 1.0,
                'age': 0
            })
        return result


# Global tracker instance
_tracker: Optional[ObjectTracker] = None


def get_tracker(max_age: int = 30) -> ObjectTracker:
    """Get or create tracker instance"""
    global _tracker
    if _tracker is None:
        _tracker = ObjectTracker(max_age)
    return _tracker


def track_objects(detections: List, frame: Optional[np.ndarray] = None) -> List[Dict]:
    """
    Convenience function to track objects
    
    Args:
        detections: list of detections [[x1,y1,x2,y2, score], ...]
        frame: optional frame
        
    Returns:
        List of tracked objects
    """
    tracker = get_tracker()
    return tracker.update(detections, frame)
