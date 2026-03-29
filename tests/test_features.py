import sys
import unittest
from unittest.mock import MagicMock, patch

class TestAddSysCommand(unittest.TestCase):

    def setUp(self):
        # Create a dictionary of mocks for modules
        # We need to mock everything that engine.features imports
        self.modules_to_patch = {
            'playsound': MagicMock(),
            'eel': MagicMock(),
            'pyautogui': MagicMock(),
            'pywhatkit': MagicMock(),
            'hugchat': MagicMock(),
            'google': MagicMock(),
            'google.generativeai': MagicMock(),
            'pyttsx3': MagicMock(),
            'speech_recognition': MagicMock(),
            'pyaudio': MagicMock(),
            'pvporcupine': MagicMock(),
            'markdown2': MagicMock(),
            'bs4': MagicMock(),
            'bs4.BeautifulSoup': MagicMock(),
            'sqlite3': MagicMock(),
        }

        # Start patching sys.modules
        self.patcher = patch.dict(sys.modules, self.modules_to_patch)
        self.patcher.start()

        # Configure eel mock specially
        mock_eel = sys.modules['eel']
        mock_eel.expose = lambda func: func

        # Configure sqlite3 mock
        self.mock_sqlite3 = sys.modules['sqlite3']

        # Ensure engine.features is imported freshly
        # We need to remove it if it was already imported (e.g. by previous test)
        if 'engine.features' in sys.modules:
            del sys.modules['engine.features']

        try:
            import engine.features
            self.features = engine.features
        except ImportError:
            # If import fails, test should fail
            self.fail("Could not import engine.features")

        # Setup the mocks from the imported module
        self.mock_cursor = self.features.cursor
        self.mock_con = self.features.con

        self.mock_cursor.reset_mock()
        self.mock_con.reset_mock()

        # Clear side effects
        self.mock_cursor.execute.side_effect = None

    def tearDown(self):
        self.patcher.stop()
        # Clean up sys.modules to avoid leaving the mocked module
        if 'engine.features' in sys.modules:
             del sys.modules['engine.features']

    def test_add_sys_command_success(self):
        """Test adding a system command successfully."""
        key = "test_key"
        value = "test_value"

        self.features.addSysCommand(key, value)

        # Verify execute was called with correct SQL and parameters
        expected_sql = '''INSERT INTO sys_command VALUES (?, ?, ?)'''
        expected_params = (None, key, value)

        self.mock_cursor.execute.assert_called_once_with(expected_sql, expected_params)

        # Verify commit was called
        self.mock_con.commit.assert_called_once()

    def test_add_sys_command_db_error(self):
        """Test adding a system command with a database error."""
        key = "test_key"
        value = "test_value"

        # Simulate an exception during execution
        self.mock_cursor.execute.side_effect = Exception("DB Error")

        with self.assertRaises(Exception) as context:
            self.features.addSysCommand(key, value)

        self.assertEqual(str(context.exception), "DB Error")

        # Verify commit was NOT called
        self.mock_con.commit.assert_not_called()

if __name__ == '__main__':
    unittest.main()
