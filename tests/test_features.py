
import unittest
import sys
from unittest.mock import MagicMock

# --- MOCKING ---
# We must mock dependencies before importing engine.features because
# it has side effects (sqlite3.connect) and imports heavy/missing modules.

# Mock modules that might be missing or heavy
sys.modules['pyaudio'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()

# Mock engine.helper because it imports markdown2/bs4 which might be missing
mock_helper = MagicMock()
sys.modules['engine.helper'] = mock_helper

# Mock remove_words to just return the string (or simplified behavior)
def fake_remove_words(query, words):
    # Minimal implementation for testing
    return query
mock_helper.remove_words = fake_remove_words

# Mock engine.command to avoid side effects and circular imports
mock_command = MagicMock()
sys.modules['engine.command'] = mock_command

# Mock sqlite3 because engine.features connects to DB on import
mock_sqlite3 = MagicMock()
sys.modules['sqlite3'] = mock_sqlite3
mock_con = MagicMock()
mock_cursor = MagicMock()
# When connect is called, return mock_con
mock_sqlite3.connect.return_value = mock_con
# When cursor is called, return mock_cursor
mock_con.cursor.return_value = mock_cursor

# --- END MOCKING ---

# Now we can import engine.features safely
from engine import features

class TestFindContact(unittest.TestCase):

    def setUp(self):
        # Reset mocks before each test
        mock_cursor.reset_mock()
        mock_cursor.execute.side_effect = None
        mock_cursor.fetchall.side_effect = None
        mock_command.reset_mock()

    def test_find_contact_success_starts_with_plus91(self):
        # Arrange
        query = "call john"
        # Mock fetchall to return a result
        mock_cursor.fetchall.return_value = [('+911234567890',)]

        # Act
        mobile, result_query = features.findContact(query)

        # Assert
        self.assertEqual(mobile, '+911234567890')
        self.assertEqual(result_query, query)
        mock_cursor.execute.assert_called()

    def test_find_contact_success_adds_plus91(self):
        # Arrange
        query = "call john"
        # Mock fetchall to return a result without +91
        mock_cursor.fetchall.return_value = [('1234567890',)]

        # Act
        mobile, result_query = features.findContact(query)

        # Assert
        self.assertEqual(mobile, '+911234567890')
        self.assertEqual(result_query, query)

    def test_find_contact_not_found(self):
        # Arrange
        query = "call unknown"
        # Mock fetchall to return empty list, simulating "not found"
        # Accessing results[0] will raise IndexError in the actual code
        mock_cursor.fetchall.return_value = []

        # Act
        mobile, result_query = features.findContact(query)

        # Assert
        # Current behavior: returns 0, 0 and speaks 'not exist in contacts'
        self.assertEqual(mobile, 0)
        self.assertEqual(result_query, 0)
        mock_command.speak.assert_called_with('not exist in contacts')

    def test_find_contact_db_error(self):
        # Arrange
        query = "call error"
        # Mock execute to raise an exception
        mock_cursor.execute.side_effect = Exception("DB Error")

        # Act
        mobile, result_query = features.findContact(query)

        # Assert
        # New behavior: catches unexpected exceptions, logs them, returns 0, 0, speaks 'error finding contact'
        self.assertEqual(mobile, 0)
        self.assertEqual(result_query, 0)
        mock_command.speak.assert_called_with('error finding contact')

if __name__ == '__main__':
    unittest.main()
