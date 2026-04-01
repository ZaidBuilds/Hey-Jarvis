import time
import cv2
import sqlite3


def load_face_names():
    """
    Loads face names from the database.
    Creates the table and inserts default user if it doesn't exist.
    Returns a dictionary mapping ID to Name.
    """
    con = sqlite3.connect("jarvis.db")
    cursor = con.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS user_faces (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")

    # Check if table is empty
    cursor.execute("SELECT count(*) FROM user_faces")
    if cursor.fetchone()[0] == 0:
        # Default user as per original code: ID 1 is 'Digambar' (ID 0 was empty string in original list)
        cursor.execute("INSERT INTO user_faces (id, name) VALUES (1, 'Digambar')")
        con.commit()

    cursor.execute("SELECT id, name FROM user_faces")
    results = cursor.fetchall()

    names_dict = {}
    for row in results:
        names_dict[row[0]] = row[1]

    con.close()
    return names_dict


def AuthenticateFace():

    flag = ""
    # Local Binary Patterns Histograms
    recognizer = cv2.face.LBPHFaceRecognizer_create()

    recognizer.read('engine\\auth\\trainer\\trainer.yml')  # load trained model
    cascadePath = "engine\\auth\\haarcascade_frontalface_default.xml"
    # initializing haar cascade for object detection approach
    faceCascade = cv2.CascadeClassifier(cascadePath)

    font = cv2.FONT_HERSHEY_SIMPLEX  # denotes the font type

    names = load_face_names()

    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # cv2.CAP_DSHOW to remove warning
    cam.set(3, 640)  # set video FrameWidht
    cam.set(4, 480)  # set video FrameHeight

    # Define min window size to be recognized as a face
    minW = 0.1*cam.get(3)
    minH = 0.1*cam.get(4)

    # flag = True

    while True:

        ret, img = cam.read()  # read the frames using the above created object

        # The function converts an input image from one color space to another
        converted_image = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        faces = faceCascade.detectMultiScale(
            converted_image,
            scaleFactor=1.2,
            minNeighbors=5,
            minSize=(int(minW), int(minH)),
        )

        for(x, y, w, h) in faces:

            # used to draw a rectangle on any image
            cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)

            # to predict on every single image
            predicted_id, accuracy = recognizer.predict(converted_image[y:y+h, x:x+w])

            # Check if accuracy is less them 100 ==> "0" is perfect match
            if (accuracy < 100):
                name = names.get(predicted_id, "unknown")
                accuracy = "  {0}%".format(round(100 - accuracy))
                flag = 1
            else:
                name = "unknown"
                accuracy = "  {0}%".format(round(100 - accuracy))
                flag = 0

            cv2.putText(img, str(name), (x+5, y-5), font, 1, (255, 255, 255), 2)
            cv2.putText(img, str(accuracy), (x+5, y+h-5),
                        font, 1, (255, 255, 0), 1)

        cv2.imshow('camera', img)

        k = cv2.waitKey(10) & 0xff  # Press 'ESC' for exiting video
        if k == 27:
            break
        if flag == 1:
            break
            

    # Do a bit of cleanup
    
    cam.release()
    cv2.destroyAllWindows()
    return flag
