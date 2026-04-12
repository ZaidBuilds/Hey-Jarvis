"""
==========================================================================
  JARVIS PHASE 8: ADVANCED SECURITY & LOCKDOWN PROTOCOLS
  ────────────────────────────────────────────────────────
  
  This module turns Jarvis into a true virtual bodyguard for your laptop.
  
  FEATURES:
  ─────────
  1. Instant Lockdown:
     Locks the screen, mutes the volume, and dims the brightness to zero.
     
  2. Active Security Monitoring (Sentry Mode):
     Uses the laptop's camera in a background thread to watch for intruders.
     If it detects a face that is NOT the owner (or unverified), it:
       a) Plays a loud alarm via system speakers
       b) Takes a snapshot of the intruder and saves it
       c) Logs the security breach into the persistent memory DB
       
  3. Snapshot Capture:
     Quickly grabs a high-res photo from the webcam on command.
==========================================================================
"""

import os
import ctypes
import time
import threading
import cv2
from datetime import datetime
from jarvis.core.logger import logger, log_system_action
from jarvis.core.command import speak

# Global flag to control the security monitoring thread
_security_active = False
_security_thread = None

def _play_alarm():
    """Play a loud, jarring alarm sound (using Windows beep if no audio file)."""
    # Quick fallback alarm using system beeps
    import winsound
    logger.warning("🚨 INTRUDER DETECTED! Playing alarm...")
    for _ in range(5):
        winsound.Beep(2500, 500)
        time.sleep(0.1)

def _monitor_camera():
    """
    Background thread that constantly watches the camera.
    Uses LBPH Face Recognizer to determine if the face in frame is the owner.
    """
    global _security_active
    from jarvis.config import OWNER_NAME, SECURITY_SNAPSHOT_DIR
    
    trainer_path = os.path.join('data', 'auth', 'trainer.yml')
    cascade_path = os.path.join('data', 'auth', 'haarcascade_frontalface_default.xml')
    
    # If the user hasn't trained their face auth yet, we can't do identity checks
    can_identify = os.path.exists(trainer_path) and os.path.exists(cascade_path)
    
    if can_identify:
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.read(trainer_path)
    
    faceCascade = cv2.CascadeClassifier(cascade_path)
    
    try:
        cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cam.isOpened():
            logger.error("Security Monitor: Could not open camera.")
            _security_active = False
            return
            
        logger.info("🛡️ Sentry Mode Active: Monitoring camera...")
        
        # Debounce logic: don't alarm every single frame
        last_alarm_time = 0
        
        while _security_active:
            ret, img = cam.read()
            if not ret:
                time.sleep(1)
                continue
                
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = faceCascade.detectMultiScale(
                gray,
                scaleFactor=1.2,
                minNeighbors=5,
                minSize=(int(0.1 * cam.get(3)), int(0.1 * cam.get(4)))
            )
            
            for (x, y, w, h) in faces:
                # We see a face!
                if can_identify:
                    # Crop and predict
                    id_, confidence = recognizer.predict(gray[y:y+h, x:x+w])
                    # Lower confidence means a BETTER match (0 is perfect match)
                    # LBPH usually considers < 50 as a solid match, > 80 is unknown
                    is_owner = (id_ == 1 and confidence < 75)
                else:
                    # If model isn't trained, ANY face triggers it!
                    is_owner = False
                
                if not is_owner:
                    current_time = time.time()
                    if current_time - last_alarm_time > 10:  # Prevent spamming alarms
                        logger.warning("🚨 SENTRY TRIGGERED: Unauthorized face detected.")
                        
                        # 1. Take a snapshot of the intruder
                        os.makedirs(SECURITY_SNAPSHOT_DIR, exist_ok=True)
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        filename = os.path.join(SECURITY_SNAPSHOT_DIR, f"intruder_{timestamp}.jpg")
                        cv2.imwrite(filename, img)
                        logger.info(f"📸 Intruder snapshot saved to: {filename}")
                        
                        # 2. Log it to the database
                        log_system_action("security_breach", details={"confidence": confidence if can_identify else "N/A"})
                        
                        # 3. Sound the alarm
                        threading.Thread(target=_play_alarm, daemon=True).start()
                        
                        last_alarm_time = current_time
            
            # Sleep briefly to not max out the CPU
            time.sleep(0.5)
            
    except Exception as e:
        logger.error(f"Error in Sentry Mode: {e}")
    finally:
        if cam:
            cam.release()
        logger.info("🛡️ Sentry Mode Deactivated.")

# ═══════════════════════════════════════════════
#  PUBLIC COMMAND FUNCTIONS
# ═══════════════════════════════════════════════

def lock_screen():
    """Instantly locks the Windows machine."""
    logger.info("🔒 Protocol: Lockdown initiated.")
    try:
        # Lock Screen
        ctypes.windll.user32.LockWorkStation()
        
        # Mute audio if possible
        from jarvis.tools.system_control import volume_mute
        volume_mute()
        
        speak("System locked. Initiating lockdown protocols.")
        log_system_action("lockdown")
        return "System has been locked successfully."
    except Exception as e:
        logger.error(f"Failed to lock screen: {e}")
        return "Failed to initiate lockdown."

def activate_security_mode():
    """Starts the background sentry mode."""
    global _security_active, _security_thread
    if _security_active:
        return "Security mode is already active, Sir."
    
    _security_active = True
    _security_thread = threading.Thread(target=_monitor_camera, daemon=True)
    _security_thread.start()
    
    speak("Sentry mode activated. Monitoring visual feeds for intruders.")
    log_system_action("sentry_mode_on")
    return "Security monitoring started."

def deactivate_security_mode():
    """Stops the background sentry mode."""
    global _security_active
    if not _security_active:
        return "Security mode is not currently active."
        
    _security_active = False
    speak("Sentry mode deactivated. Stand down.")
    log_system_action("sentry_mode_off")
    return "Security monitoring stopped."

def capture_snapshot():
    """Takes a single high-res photo from the webcam immediately."""
    from jarvis.config import SECURITY_SNAPSHOT_DIR
    
    os.makedirs(SECURITY_SNAPSHOT_DIR, exist_ok=True)
    
    try:
        cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        # Warm up the camera for 1 second to adjust exposure
        for _ in range(10):
            ret, img = cam.read()
            time.sleep(0.1)
            
        ret, img = cam.read()
        if ret:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(SECURITY_SNAPSHOT_DIR, f"snapshot_{timestamp}.jpg")
            cv2.imwrite(filename, img)
            cam.release()
            
            speak("Snapshot captured, Sir.")
            log_system_action("snapshot_captured")
            return f"Snapshot saved to {filename}"
        else:
            cam.release()
            speak("I could not capture an image from the camera.")
            return "Failed to capture snapshot."
    except Exception as e:
        logger.error(f"Snapshot error: {e}")
        return "An error occurred while accessing the camera."


def register_face():
    """
    Learns the owner's face automatically.
    Captures 100 samples and trains the LBPH model.
    """
    import numpy as np
    from PIL import Image
    from jarvis.config import OWNER_NAME
    
    speak(f"Initializing face registration sequence. Please look directly at the camera, {OWNER_NAME}.")
    
    cascade_path = os.path.join('data', 'auth', 'haarcascade_frontalface_default.xml')
    samples_dir = os.path.join('data', 'auth', 'samples')
    trainer_path = os.path.join('data', 'auth', 'trainer.yml')
    
    os.makedirs(samples_dir, exist_ok=True)
    
    if not os.path.exists(cascade_path):
        return "Missing Haar Cascade file. Security setup aborted."
        
    detector = cv2.CascadeClassifier(cascade_path)
    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    
    count = 0
    face_id = 1  # Owner ID is always 1
    
    try:
        while count < 100:
            ret, img = cam.read()
            if not ret:
                continue
                
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = detector.detectMultiScale(gray, 1.3, 5)
            
            for (x, y, w, h) in faces:
                cv2.rectangle(img, (x,y), (x+w, y+h), (255, 0, 0), 2)
                count += 1
                
                # Save the captured image into the datasets folder
                cv2.imwrite(f"{samples_dir}/face.{face_id}.{count}.jpg", gray[y:y+h, x:x+w])
                
            cv2.imshow('Face Registration - Look at Camera', img)
            cv2.waitKey(50)
            
    finally:
        cam.release()
        cv2.destroyAllWindows()
    
    speak("Face sampling complete. Now training the neural net. Please wait.")
    logger.info("Training face model...")
    
    # -- TRAIN --
    try:
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        imagePaths = [os.path.join(samples_dir, f) for f in os.listdir(samples_dir) if f.endswith('.jpg')]
        faceSamples = []
        ids = []
        
        for imagePath in imagePaths:
            gray_img = Image.open(imagePath).convert('L')
            img_arr = np.array(gray_img, 'uint8')
            
            # id is 1 because file is face.1.count.jpg
            id = int(os.path.split(imagePath)[-1].split(".")[1])
            faces = detector.detectMultiScale(img_arr)
            
            for (x, y, w, h) in faces:
                faceSamples.append(img_arr[y:y+h, x:x+w])
                ids.append(id)
                
        recognizer.train(faceSamples, np.array(ids))
        recognizer.write(trainer_path)
        
        speak("Security profile updated. I can now recognize you visually.")
        log_system_action("face_registered")
        return "Face registration completed successfully."
        
    except Exception as e:
        logger.error(f"Face registration failed: {e}")
        return "An error occurred during training."
