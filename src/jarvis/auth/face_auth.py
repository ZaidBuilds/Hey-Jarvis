"""
==========================================================================
  JARVIS FACE AUTHENTICATION — "Owner Verification"
  ───────────────────────────────────────────────────
  Verifies the owner's identity using face recognition before
  allowing access to Jarvis.
  
  HOW IT WORKS:
  ─────────────
  1. Opens the laptop camera
  2. Uses LBPH (Local Binary Patterns Histograms) face recognizer
  3. Compares detected face against trained model
  4. Returns True if owner (Zaid) is recognized, False otherwise
  
  SETUP REQUIRED:
  ───────────────
  1. Run the face trainer first to create 'data/auth/trainer.yml'
  2. Place 'haarcascade_frontalface_default.xml' in 'data/auth/'
  3. The trainer creates a model from sample face images
  
  FILES NEEDED:
  ─────────────
  - data/auth/trainer.yml              → Trained face model
  - data/auth/haarcascade_frontalface_default.xml → Face detector
==========================================================================
"""

import os
import time
from jarvis.core.logger import logger, log_system_action

try:
    import cv2
except ImportError:
    cv2 = None


def AuthenticateFace(timeout=15):
    """
    Authenticate the owner using face recognition.
    
    Args:
        timeout (int): Max seconds to attempt recognition (default 15)
    
    Returns:
        int: 1 if owner recognized, 0 if unknown/failed
    """
    if cv2 is None:
        logger.warning("Face auth unavailable: OpenCV is not installed.")
        return 0

    from jarvis.config import OWNER_NAME
    
    flag = 0
    
    # Check required files exist
    trainer_path = os.path.join('data', 'auth', 'trainer.yml')
    cascade_path = os.path.join('data', 'auth', 'haarcascade_frontalface_default.xml')
    
    if not os.path.exists(trainer_path):
        logger.error(f"Face auth: trainer file not found at {trainer_path}")
        print(f"⚠️  Face auth requires trained model. Missing: {trainer_path}")
        print(f"   Run the face training script first!")
        return 0
    
    if not os.path.exists(cascade_path):
        logger.error(f"Face auth: cascade file not found at {cascade_path}")
        print(f"⚠️  Face auth requires Haar cascade. Missing: {cascade_path}")
        return 0
    
    # Local Binary Patterns Histograms recognizer
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(trainer_path)
    
    faceCascade = cv2.CascadeClassifier(cascade_path)
    font = cv2.FONT_HERSHEY_SIMPLEX
    
    # Names of people in the trained model
    # Index 0 is empty because LBPH IDs start at 1
    names = ['', OWNER_NAME]
    
    cam = None
    try:
        cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        cam.set(3, 640)  # Width
        cam.set(4, 480)  # Height
        
        if not cam.isOpened():
            logger.error("Face auth: Cannot access camera")
            return 0
        
        # Minimum face size to detect (10% of frame)
        minW = 0.1 * cam.get(3)
        minH = 0.1 * cam.get(4)
        
        start_time = time.time()
        logger.info("🔐 Face authentication started...")
        log_system_action("face_auth_start")
        
        while True:
            # Timeout check
            if time.time() - start_time > timeout:
                logger.warning("Face auth: Timeout — no face recognized")
                break
            
            ret, img = cam.read()
            if not ret:
                continue
            
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            faces = faceCascade.detectMultiScale(
                gray,
                scaleFactor=1.2,
                minNeighbors=5,
                minSize=(int(minW), int(minH)),
            )
            
            for (x, y, w, h) in faces:
                cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
                
                id_num, confidence = recognizer.predict(gray[y:y + h, x:x + w])
                
                # confidence < 100 means a match (0 = perfect match)
                if confidence < 100:
                    name = names[id_num] if id_num < len(names) else "unknown"
                    accuracy_str = f"  {round(100 - confidence)}%"
                    flag = 1
                    logger.info(f"🔓 Owner verified: {name} (accuracy: {round(100 - confidence)}%)")
                    log_system_action("face_auth_success", {"name": name, "accuracy": round(100 - confidence)})
                else:
                    name = "unknown"
                    accuracy_str = f"  {round(100 - confidence)}%"
                    flag = 0
                    logger.warning(f"🚫 Unknown face detected (confidence: {round(100 - confidence)}%)")
                
                cv2.putText(img, str(name), (x + 5, y - 5), font, 1, (255, 255, 255), 2)
                cv2.putText(img, accuracy_str, (x + 5, y + h - 5), font, 1, (255, 255, 0), 1)
            
            cv2.imshow('Jarvis Face Auth', img)
            
            k = cv2.waitKey(10) & 0xff
            if k == 27:  # ESC to skip
                break
            if flag == 1:
                break
    
    except Exception as e:
        logger.error(f"Face auth error: {e}")
        return 0
    
    finally:
        if cam is not None:
            cam.release()
        cv2.destroyAllWindows()
    
    return flag


# ═══════════════════════════════════════════════
#  TEST
# ═══════════════════════════════════════════════
if __name__ == "__main__":
    print("🧪 Testing Face Authentication...\n")
    result = AuthenticateFace(timeout=10)
    if result == 1:
        print("✅ Owner verified!")
    else:
        print("❌ Authentication failed or unknown face.")
    print("\n✅ Face auth test complete!")
