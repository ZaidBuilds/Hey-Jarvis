import sys
import unittest
from unittest.mock import MagicMock

# Mock dependencies before importing engine.features
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['webbrowser'] = MagicMock()
sys.modules['subprocess'] = MagicMock()

# Mock engine.command which has side effects
mock_command_module = MagicMock()
sys.modules['engine.command'] = mock_command_module

# Mock sqlite3 to prevent connection during import
mock_sqlite3 = MagicMock()
sys.modules['sqlite3'] = mock_sqlite3

# Now import the module under test
import engine.features
from engine.config import ASSISTANT_NAME

class TestFindContact(unittest.TestCase):
    def setUp(self):
        # Reset the mock cursor for each test
        self.mock_cursor = MagicMock()
        engine.features.cursor = self.mock_cursor

        # Reset speak mock
        self.mock_speak = engine.features.speak
        self.mock_speak.reset_mock()

    def test_find_contact_success(self):
        # Setup mock return value
        # fetchall returns a list of tuples
        self.mock_cursor.fetchall.return_value = [('1234567890',)]

        query = "call john"
        mobile, name = engine.features.findContact(query)

        # Verify cursor execution
        # Expected query cleaning: "call john" -> "john" (assuming "call" is in remove list)
        cleaned_query = "john"
        self.mock_cursor.execute.assert_called_once()
        args, _ = self.mock_cursor.execute.call_args
        sql = args[0]
        params = args[1]

        self.assertIn("SELECT mobile_no FROM contacts", sql)
        self.assertEqual(params, ('%' + cleaned_query + '%', cleaned_query + '%'))

        # Verify result
        self.assertEqual(mobile, '+911234567890') # Function adds +91
        self.assertEqual(name, cleaned_query)

    def test_find_contact_already_has_country_code(self):
        self.mock_cursor.fetchall.return_value = [('+919876543210',)]

        query = "message jane"
        mobile, name = engine.features.findContact(query)

        cleaned_query = "jane"

        self.assertEqual(mobile, '+919876543210')
        self.assertEqual(name, cleaned_query)

    def test_find_contact_not_found(self):
        # fetchall returns empty list, causing IndexError
        self.mock_cursor.fetchall.return_value = []

        query = "call nobody"
        mobile, name = engine.features.findContact(query)

        # Expect (0, 0) return and speak called
        self.assertEqual(mobile, 0)
        self.assertEqual(name, 0)
        self.mock_speak.assert_called_with('not exist in contacts')

    def test_find_contact_db_error(self):
        # execute raises exception
        self.mock_cursor.execute.side_effect = Exception("DB Error")

        query = "call anyone"
        mobile, name = engine.features.findContact(query)

        self.assertEqual(mobile, 0)
        self.assertEqual(name, 0)
        self.mock_speak.assert_called_with('not exist in contacts')

    def test_remove_words_logic(self):
        # Test that words are removed correctly
        # "make a phone call to david" -> "david"
        self.mock_cursor.fetchall.return_value = [('111',)]

        query = f"{ASSISTANT_NAME} make a phone call to david"
        mobile, name = engine.features.findContact(query)

        self.assertEqual(name, "david")

if __name__ == '__main__':
    unittest.main()
