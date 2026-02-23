"""
RTSP Video Stream Processing
Handle live video streams from CCTV cameras
"""

import cv2
import numpy as np
from typing import Generator, Optional, List
import logging
from app.config import RTSP_URLS

logger = logging.getLogger(__name__)


class VideoStream:
    """RTSP video stream handler"""
    
    def __init__(self, rtsp_url: str):
        self.rtsp_url = rtsp_url
        self.cap = None
        self._connect()
    
    def _connect(self):
        """Connect to RTSP stream"""
        try:
            self.cap = cv2.VideoCapture(self.rtsp_url)
            if self.cap.isOpened():
                logger.info(f"Connected to RTSP stream: {self.rtsp_url}")
            else:
                logger.warning(f"Failed to open RTSP stream: {self.rtsp_url}")
        except Exception as e:
            logger.error(f"Error connecting to RTSP: {e}")
            self.cap = None
    
    def read(self) -> Optional[np.ndarray]:
        """Read next frame"""
        if self.cap is None or not self.cap.isOpened():
            return None
        
        ret, frame = self.cap.read()
        if ret:
            return frame
        return None
    
    def read_batch(self, batch_size: int = 10) -> List[np.ndarray]:
        """Read multiple frames"""
        frames = []
        for _ in range(batch_size):
            frame = self.read()
            if frame is not None:
                frames.append(frame)
            else:
                break
        return frames
    
    def release(self):
        """Release video capture"""
        if self.cap is not None:
            self.cap.release()
            logger.info(f"Released RTSP stream: {self.rtsp_url}")
    
    def is_connected(self) -> bool:
        """Check if stream is connected"""
        return self.cap is not None and self.cap.isOpened()


def read_rtsp(rtsp_url: str) -> Generator[Optional[np.ndarray], None, None]:
    """
    Generator function to read frames from RTSP stream
    
    For testing without cameras, this returns None frames.
    Replace with actual RTSP URL or video file for production.
    
    Args:
        rtsp_url: RTSP URL of the camera
        
    Yields:
        Video frames as numpy arrays, or None if no frame available
    """
    # Check if it's a mock/test URL
    if "camera" in rtsp_url.lower() or not rtsp_url.startswith("rtsp://"):
        logger.info(f"RTSP disabled for testing: {rtsp_url}")
        return
    
    cap = cv2.VideoCapture(rtsp_url)
    
    if not cap.isOpened():
        logger.warning(f"Failed to open RTSP stream: {rtsp_url}")
        return
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.warning(f"Failed to read frame from {rtsp_url}")
                break
            yield frame
    finally:
        cap.release()


def get_stream(camera_name: str = "gate_1") -> Optional[VideoStream]:
    """
    Get video stream for a specific camera
    
    Args:
        camera_name: name of the camera (gate_1, gate_2, etc.)
        
    Returns:
        VideoStream instance or None if not found
    """
    rtsp_url = RTSP_URLS.get(camera_name)
    if rtsp_url:
        return VideoStream(rtsp_url)
    return None


def list_cameras() -> List[str]:
    """Get list of available cameras"""
    return list(RTSP_URLS.keys())
