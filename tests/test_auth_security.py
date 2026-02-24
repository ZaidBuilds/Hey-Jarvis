import unittest
from unittest.mock import MagicMock
import sys
# import numpy as np # Not available in env

# Mock modules before import
# engine.db
mock_db = MagicMock()
sys.modules['engine.db'] = mock_db

# cv2
mock_cv2 = MagicMock()
mock_cv2.CAP_DSHOW = 700
mock_cv2.FONT_HERSHEY_SIMPLEX = 1
mock_cv2.COLOR_BGR2GRAY = 6
# CascadeClassifier needs to be a class that returns an instance
mock_cv2.CascadeClassifier.return_value = MagicMock()
# LBPHFaceRecognizer_create needs to return an instance
mock_recognizer = MagicMock()
mock_cv2.face.LBPHFaceRecognizer_create.return_value = mock_recognizer
sys.modules['cv2'] = mock_cv2

# pyautogui
mock_pyautogui = MagicMock()
sys.modules['pyautogui'] = mock_pyautogui

# Now import the module under test
# Ensure we can import from engine package
import os
sys.path.append(os.getcwd())

from engine.auth import recoganize

class TestAuthSecurity(unittest.TestCase):
    def setUp(self):
        # Reset mocks
        mock_db.cursor.reset_mock()
        mock_cv2.reset_mock()

    def test_authenticate_face_success(self):
        # Configure DB
        # fetchall returns list of tuples (id, name)
        mock_db.cursor.fetchall.return_value = [(1, 'Digambar')]

        # Configure CV2
        mock_cam = MagicMock()
        mock_cv2.VideoCapture.return_value = mock_cam

        # Mock frame reading: return (True, dummy_img)
        dummy_img = MagicMock() # np.zeros((480, 640, 3), dtype=np.uint8)
        mock_cam.read.return_value = (True, dummy_img)

        # Mock face detection
        mock_cascade = mock_cv2.CascadeClassifier.return_value
        # return one face: (x, y, w, h)
        mock_cascade.detectMultiScale.return_value = [(10, 10, 100, 100)]

        # Mock recognizer
        # We need to access the recognizer instance created inside the function.
        # It's created via cv2.face.LBPHFaceRecognizer_create()
        # So we configure the return value of that factory function.
        mock_recognizer_instance = mock_cv2.face.LBPHFaceRecognizer_create.return_value
        # predict returns (id, confidence)
        # ID 1 is in our DB mock
        mock_recognizer_instance.predict.return_value = (1, 50.0) # 50 is < 100

        # Mock waitKey to avoid infinite loop if flag logic fails (but flag=1 should break it)
        mock_cv2.waitKey.return_value = 27

        # Run function
        result = recoganize.AuthenticateFace()

        # Assertions
        # 1. Check DB query
        mock_db.cursor.execute.assert_called_with("SELECT id, name FROM users")

        # 2. Check putText calls for the name
        # We look for call args
        calls = mock_cv2.putText.call_args_list
        # We expect at least one call with 'Digambar'
        found = False
        for call in calls:
            args, _ = call
            if args[1] == 'Digambar':
                found = True
                break
        self.assertTrue(found, "Should display 'Digambar' on the image")

        # 3. Check result
        self.assertEqual(result, 1)

    def test_authenticate_face_unknown(self):
        mock_db.cursor.fetchall.return_value = [(1, 'Digambar')]

        mock_cam = MagicMock()
        mock_cv2.VideoCapture.return_value = mock_cam
        dummy_img = MagicMock() # np.zeros((480, 640, 3), dtype=np.uint8)
        mock_cam.read.return_value = (True, dummy_img)

        mock_cascade = mock_cv2.CascadeClassifier.return_value
        mock_cascade.detectMultiScale.return_value = [(10, 10, 100, 100)]

        mock_recognizer_instance = mock_cv2.face.LBPHFaceRecognizer_create.return_value
        # Predict ID 99 (not in DB)
        mock_recognizer_instance.predict.return_value = (99, 50.0)

        mock_cv2.waitKey.return_value = 27

        result = recoganize.AuthenticateFace()

        # Assert 'unknown' is displayed
        calls = mock_cv2.putText.call_args_list
        found = False
        for call in calls:
            args, _ = call
            if args[1] == 'unknown':
                found = True
                break
        self.assertTrue(found, "Should display 'unknown' for unknown ID")

        self.assertEqual(result, 1)

if __name__ == '__main__':
    unittest.main()
