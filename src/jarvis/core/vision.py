"""
==========================================================================
  JARVIS VISION SYSTEM — "The Eyes"
  ──────────────────────────────────
  Gives Jarvis the ability to SEE using the laptop camera.
  
  CAPABILITIES:
  ─────────────
  📸 Object Scanning   — Identify objects in the room
  🔒 Security Monitor  — Background thread watches for intruders
  📷 Snapshot Capture   — Save photos when person is detected
  
  ARCHITECTURE:
  ─────────────
  scan_objects(timeout)     → One-shot scan, returns list of objects
  start_security_mode()     → Background thread, alerts on person
  stop_security_mode()      → Stops the background thread
  capture_snapshot()        → Save a photo from the camera
  
  TOOLS:
  ──────
  - OpenCV (cv2)  → Camera access, image processing
  - cvlib         → Pre-trained object detection (YOLOv4-tiny)
  
  NOTE: cvlib downloads the YOLO model on first use (~50MB).
==========================================================================
"""

import os
import time
import datetime
import threading

from jarvis.core.logger import logger, log_system_action

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    cv2 = None
    CV2_AVAILABLE = False

# Try to import cvlib (optional dependency)
try:
    import cvlib as cv
    from cvlib.object_detection import draw_bbox
    CVLIB_AVAILABLE = CV2_AVAILABLE
except ImportError:
    CVLIB_AVAILABLE = False
    logger.warning("cvlib not installed. Vision features disabled. Install: pip install cvlib tensorflow")

# Security monitoring state
_security_thread = None
_security_active = False
_security_stop_event = threading.Event()


# ═══════════════════════════════════════════════
#  📸 OBJECT SCANNING
# ═══════════════════════════════════════════════
def scan_objects(timeout=5):
    """
    Opens the camera for 'timeout' seconds and identifies objects.
    Returns a descriptive string of what Jarvis sees.
    
    Args:
        timeout (int): How many seconds to scan (default 5)
    
    Returns:
        str: Description of detected objects, or error message
    """
    if not CV2_AVAILABLE:
        return "Sir, OpenCV is not installed. Install the vision dependencies first."

    if not CVLIB_AVAILABLE:
        return "Sir, my vision module is not installed. Run: pip install cvlib tensorflow"
    
    logger.info(f"📸 Vision scan initiated (timeout={timeout}s)")
    log_system_action("vision_scan", {"timeout": timeout})
    
    video = None
    try:
        video = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
        if not video.isOpened():
            return "Sir, I cannot access the camera. Please check the connection or close other apps using it."
        
        start_time = time.time()
        detected_objects = {}  # object_name -> count
        frames_processed = 0
        
        while time.time() - start_time < timeout:
            ret, frame = video.read()
            if not ret:
                break
            
            # Detect objects using YOLOv4-tiny (fast, decent accuracy)
            bbox, labels, conf = cv.detect_common_objects(frame, model='yolov4-tiny', confidence=0.4)
            frames_processed += 1
            
            for label, confidence in zip(labels, conf):
                if label in detected_objects:
                    detected_objects[label] = max(detected_objects[label], confidence)
                else:
                    detected_objects[label] = confidence
        
        logger.info(f"📸 Scanned {frames_processed} frames, found {len(detected_objects)} objects")
        
        if not detected_objects:
            return "I scanned the area but couldn't identify any objects, Sir. It might be too dark or the camera angle needs adjusting."
        
        # Build a natural-sounding response
        items = []
        for obj, conf in sorted(detected_objects.items(), key=lambda x: -x[1]):
            confidence_pct = int(conf * 100)
            items.append(f"{obj} ({confidence_pct}% confidence)")
        
        objects_list = ", ".join(items[:8])  # Limit to top 8 for speech
        count = len(detected_objects)
        
        return f"Sir, I have identified {count} item{'s' if count > 1 else ''}: {objects_list}."
    
    except Exception as e:
        logger.error(f"Vision scan error: {e}")
        return f"Sir, the vision scan encountered an error: {str(e)}"
    
    finally:
        if video is not None:
            video.release()
        cv2.destroyAllWindows()


# ═══════════════════════════════════════════════
#  📷 SNAPSHOT CAPTURE
# ═══════════════════════════════════════════════
def capture_snapshot(reason="manual"):
    """
    Capture a single photo from the camera and save it.
    
    Args:
        reason (str): Why the snapshot was taken (for logging)
    
    Returns:
        str: Path to saved image, or error message
    """
    if not CV2_AVAILABLE:
        return None

    from jarvis.config import SECURITY_SNAPSHOT_DIR
    
    os.makedirs(SECURITY_SNAPSHOT_DIR, exist_ok=True)
    
    video = None
    try:
        video = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not video.isOpened():
            return None
        
        # Wait a moment for camera to adjust exposure
        time.sleep(0.3)
        ret, frame = video.read()
        
        if not ret:
            return None
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"snapshot_{reason}_{timestamp}.jpg"
        filepath = os.path.join(SECURITY_SNAPSHOT_DIR, filename)
        
        cv2.imwrite(filepath, frame)
        logger.info(f"📷 Snapshot saved: {filepath} (reason: {reason})")
        
        return filepath
    
    except Exception as e:
        logger.error(f"Snapshot error: {e}")
        return None
    
    finally:
        if video is not None:
            video.release()
        cv2.destroyAllWindows()


# ═══════════════════════════════════════════════
#  🔒 SECURITY MONITORING (Background Thread)
# ═══════════════════════════════════════════════
def start_security_mode(callback=None):
    """
    Start security monitoring in a background thread.
    When a person is detected, calls the callback function
    with the alert message and saves a snapshot.
    
    Args:
        callback: Function to call with alert message (e.g., speak)
    
    Returns:
        str: Status message
    """
    if not CV2_AVAILABLE:
        return "Sir, OpenCV is not installed. Security mode is unavailable."

    global _security_thread, _security_active
    
    if not CVLIB_AVAILABLE:
        return "Sir, vision module not available. Cannot start security mode."
    
    if _security_active:
        return "Security mode is already active, Sir."
    
    from jarvis.config import SECURITY_ENABLED
    if not SECURITY_ENABLED:
        return "Security mode is disabled in configuration, Sir."
    
    _security_stop_event.clear()
    _security_active = True
    
    _security_thread = threading.Thread(
        target=_security_monitor_loop,
        args=(callback,),
        daemon=True,
        name="Security-Monitor"
    )
    _security_thread.start()
    
    log_system_action("security_mode_started")
    logger.info("🔒 Security monitoring started")
    
    return "Security protocol engaged, Sir. I am monitoring the visual feed for any unauthorized presence."


def stop_security_mode():
    """Stop the background security monitoring."""
    global _security_active
    
    if not _security_active:
        return "Security mode is not running, Sir."
    
    _security_stop_event.set()
    _security_active = False
    
    log_system_action("security_mode_stopped")
    logger.info("🔓 Security monitoring stopped")
    
    return "Security monitoring deactivated, Sir."


def is_security_active():
    """Check if security monitoring is running."""
    return _security_active


def _security_monitor_loop(callback=None):
    """
    Background loop that continuously scans for persons.
    
    This runs in a separate thread so it doesn't block Jarvis.
    When a person is detected:
    1. Saves a snapshot photo
    2. Calls the callback (speak) with an alert
    3. Logs the event
    4. Waits before checking again (prevent spam)
    """
    global _security_active
    
    from jarvis.config import SECURITY_SAVE_SNAPSHOTS
    
    video = None
    try:
        video = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
        if not video.isOpened():
            logger.error("Security mode: Cannot access camera")
            _security_active = False
            return
        
        logger.info("🔒 Security monitor loop running...")
        person_detected_count = 0
        last_alert_time = 0
        
        while not _security_stop_event.is_set():
            ret, frame = video.read()
            if not ret:
                time.sleep(1)
                continue
            
            try:
                bbox, labels, conf = cv.detect_common_objects(frame, model='yolov4-tiny', confidence=0.5)
            except Exception:
                time.sleep(2)
                continue
            
            if "person" in labels:
                person_detected_count += 1
                current_time = time.time()
                
                # Only alert every 30 seconds to prevent spam
                if current_time - last_alert_time > 30:
                    last_alert_time = current_time
                    
                    # Save snapshot as evidence
                    if SECURITY_SAVE_SNAPSHOTS:
                        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        from jarvis.config import SECURITY_SNAPSHOT_DIR
                        os.makedirs(SECURITY_SNAPSHOT_DIR, exist_ok=True)
                        filepath = os.path.join(SECURITY_SNAPSHOT_DIR, f"intruder_{timestamp}.jpg")
                        
                        # Draw bounding boxes on the frame
                        annotated = draw_bbox(frame.copy(), bbox, labels, conf)
                        cv2.imwrite(filepath, annotated)
                        
                        logger.warning(f"🚨 INTRUDER DETECTED! Snapshot saved: {filepath}")
                    
                    alert_msg = (
                        f"Sir, I have detected a person in the monitored area. "
                        f"Detection count: {person_detected_count}. "
                        f"A snapshot has been saved as evidence."
                    )
                    
                    # Call the callback if provided (e.g., speak)
                    if callback:
                        try:
                            callback(alert_msg)
                        except Exception as e:
                            logger.error(f"Security callback error: {e}")
            
            # Small delay to reduce CPU usage
            time.sleep(0.5)
    
    except Exception as e:
        logger.error(f"Security monitor error: {e}")
    
    finally:
        if video is not None:
            video.release()
        cv2.destroyAllWindows()
        _security_active = False
        logger.info("🔓 Security monitor loop ended")


# ═══════════════════════════════════════════════
#  TEST
# ═══════════════════════════════════════════════
if __name__ == "__main__":
    print("🧪 Testing Vision System...\n")
    
    if not CVLIB_AVAILABLE:
        print("❌ cvlib not installed. Install: pip install cvlib tensorflow")
        exit(1)
    
    print("📸 Testing object scan (3 seconds)...")
    result = scan_objects(timeout=3)
    print(f"  Result: {result}")
    
    print("\n📷 Testing snapshot...")
    path = capture_snapshot(reason="test")
    if path:
        print(f"  Snapshot saved: {path}")
    else:
        print("  Snapshot failed (camera may not be available)")
    
    print("\n✅ Vision system test complete!")
