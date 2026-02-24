import cv2
import os

def AuthenticateFace():
    flag = 0
    # Local Binary Patterns Histograms
    # Ensure opencv-contrib-python is installed for this
    try:
        recognizer = cv2.face.LBPHFaceRecognizer_create()
    except AttributeError:
        print("LBPHFaceRecognizer_create not found. Ensure opencv-contrib-python is installed.")
        return 1 # Bypass if module missing

    trainer_path = os.path.join("engine", "auth", "trainer", "trainer.yml")
    cascade_path = os.path.join("engine", "auth", "haarcascade_frontalface_default.xml")

    if not os.path.exists(trainer_path):
        print(f"Trainer file not found at {trainer_path}. Skipping face auth.")
        return 1 # Treat as success (bypass) if no model

    recognizer.read(trainer_path)
    faceCascade = cv2.CascadeClassifier(cascade_path)

    font = cv2.FONT_HERSHEY_SIMPLEX

    # Ideally names should be loaded dynamically
    names = ['', 'User']

    # Open camera
    # Remove cv2.CAP_DSHOW as it is Windows only
    cam = cv2.VideoCapture(0)
    if not cam.isOpened():
        print("Could not open camera. Skipping face auth.")
        return 1 # Bypass

    cam.set(3, 640)
    cam.set(4, 480)

    minW = 0.1 * cam.get(3)
    minH = 0.1 * cam.get(4)

    print("Starting Face Authentication... Press ESC to quit.")

    try:
        while True:
            ret, img = cam.read()
            if not ret:
                break

            converted_image = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            faces = faceCascade.detectMultiScale(
                converted_image,
                scaleFactor=1.2,
                minNeighbors=5,
                minSize=(int(minW), int(minH)),
            )

            for(x, y, w, h) in faces:
                cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)
                id_idx, accuracy = recognizer.predict(converted_image[y:y+h, x:x+w])

                # Check if accuracy is less them 100 ==> "0" is perfect match
                if (accuracy < 100):
                    # id = names[id_idx]
                    accuracy_text = "  {0}%".format(round(100 - accuracy))
                    flag = 1
                else:
                    # id = "unknown"
                    accuracy_text = "  {0}%".format(round(100 - accuracy))
                    flag = 0

                cv2.putText(img, str(id_idx), (x+5, y-5), font, 1, (255, 255, 255), 2)
                cv2.putText(img, str(accuracy_text), (x+5, y+h-5), font, 1, (255, 255, 0), 1)

            cv2.imshow('camera', img)

            k = cv2.waitKey(10) & 0xff
            if k == 27: # ESC
                break
            if flag == 1:
                break
    except Exception as e:
        print(f"Face auth error: {e}")
    finally:
        cam.release()
        cv2.destroyAllWindows()

    return flag
