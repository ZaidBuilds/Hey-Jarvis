import sys
import unittest
from unittest.mock import MagicMock, patch

# Mock modules that might be missing or cause side effects
# We need to mock eel carefully because of decorators
eel_mock = MagicMock()
def mock_expose(func):
    return func
eel_mock.expose = mock_expose
sys.modules['eel'] = eel_mock

sys.modules['playsound'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Patch sqlite3.connect before importing engine.features to avoid creating jarvis.db
with patch('sqlite3.connect') as mock_connect:
    # We need to make sure engine.features is imported after patching
    from engine import features

class TestFeatures(unittest.TestCase):
    def setUp(self):
        # Reset mocks before each test
        # We need to re-mock cursor and con on the imported module
        # primarily because existing code uses global 'cursor'
        features.cursor = MagicMock()
        features.con = MagicMock()
        features.eel = eel_mock # Use the same mock object

        # Reset the mock calls on eel
        features.eel.getData.reset_mock()

    def test_update_personal_info_existing(self):
        """Test updatePersonalInfo when record exists (UPDATE path)"""
        # Mock cursor.fetchone to return count > 0
        features.cursor.fetchone.return_value = [1]

        # Mock fetchall for personalInfo() call at the end
        features.cursor.fetchall.return_value = [('John', 'Dev', '123', 'test@test.com', 'City')]

        # Call the function
        result = features.updatePersonalInfo("John", "Dev", "123", "test@test.com", "City")

        # Verify SELECT COUNT was called
        features.cursor.execute.assert_any_call("SELECT COUNT(*) FROM info")

        # Verify UPDATE was called
        # We check if any call starts with UPDATE info
        update_called = False
        for call in features.cursor.execute.call_args_list:
            args, _ = call
            if args[0].strip().startswith("UPDATE info"):
                update_called = True
                self.assertEqual(args[1], ("John", "Dev", "123", "test@test.com", "City"))
                break
        self.assertTrue(update_called, "UPDATE statement not found")

        # Verify commit
        features.con.commit.assert_called()

        # Verify personalInfo was called (and thus eel.getData)
        features.eel.getData.assert_called()

        self.assertEqual(result, 1)

    def test_update_personal_info_new(self):
        """Test updatePersonalInfo when no record exists (INSERT path)"""
        # Mock cursor.fetchone to return count == 0
        features.cursor.fetchone.return_value = [0]

        # Mock fetchall for personalInfo() call at the end
        features.cursor.fetchall.return_value = [('Jane', 'Manager', '456', 'jane@test.com', 'Town')]

        # Call the function
        result = features.updatePersonalInfo("Jane", "Manager", "456", "jane@test.com", "Town")

        # Verify SELECT COUNT was called
        features.cursor.execute.assert_any_call("SELECT COUNT(*) FROM info")

        # Verify INSERT was called
        insert_called = False
        for call in features.cursor.execute.call_args_list:
            args, _ = call
            if args[0].strip().startswith("INSERT INTO info"):
                insert_called = True
                self.assertEqual(args[1], ("Jane", "Manager", "456", "jane@test.com", "Town"))
                break
        self.assertTrue(insert_called, "INSERT statement not found")

        # Verify commit
        features.con.commit.assert_called()

        # Verify personalInfo was called
        features.eel.getData.assert_called()

        self.assertEqual(result, 1)

if __name__ == '__main__':
    unittest.main()
