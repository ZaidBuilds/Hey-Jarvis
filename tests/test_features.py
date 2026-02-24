import sys
import unittest
from unittest.mock import MagicMock

# Mock dependencies before importing engine.features
# This is crucial because engine.features has module-level side effects (e.g. database connection, audio initialization)

sys.modules['pyaudio'] = MagicMock()
sys.modules['playsound'] = MagicMock()
sys.modules['eel'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Mock engine.command specifically
mock_command = MagicMock()
sys.modules['engine.command'] = mock_command

# Mock engine.config
mock_config = MagicMock()
mock_config.ASSISTANT_NAME = "jarvis"
mock_config.LLM_KEY = "test_key"
sys.modules['engine.config'] = mock_config

# Mock sqlite3 to avoid real DB connection
mock_sqlite3 = MagicMock()
sys.modules['sqlite3'] = mock_sqlite3

# Now we can import engine.features
import engine.features as features

class TestFindContact(unittest.TestCase):

    def setUp(self):
        # Reset mocks before each test
        features.cursor = MagicMock()
        features.con = MagicMock()
        mock_command.speak.reset_mock()

    def test_findContact_success_existing_number(self):
        """Test finding a contact that exists and has a number."""
        # Setup mock return value
        # fetchall returns a list of tuples
        features.cursor.fetchall.return_value = [('1234567890',)]

        # Call the function
        mobile_no, query = features.findContact("call john")

        # Assertions
        # It should add +91 if missing
        self.assertEqual(mobile_no, '+911234567890')
        self.assertEqual(query, 'john')

        # Verify SQL query
        # query should be 'john' after removing 'call'
        features.cursor.execute.assert_called_once()
        args, _ = features.cursor.execute.call_args
        sql_query = args[0]
        params = args[1]

        self.assertIn("SELECT mobile_no FROM contacts", sql_query)
        self.assertEqual(params, ('%john%', 'john%'))

    def test_findContact_success_with_country_code(self):
        """Test finding a contact that already has a country code."""
        features.cursor.fetchall.return_value = [('+919876543210',)]

        mobile_no, query = features.findContact("phone jane")

        self.assertEqual(mobile_no, '+919876543210')
        self.assertEqual(query, 'jane')

    def test_findContact_word_removal(self):
        """Test that stop words are removed from the query."""
        features.cursor.fetchall.return_value = [('1122334455',)]

        # 'make', 'a', 'call', 'to' should be removed
        mobile_no, query = features.findContact("make a call to bob")

        self.assertEqual(query, 'bob')

        # Verify params passed to execute
        args, _ = features.cursor.execute.call_args
        params = args[1]
        self.assertEqual(params, ('%bob%', 'bob%'))

    def test_findContact_not_found(self):
        """Test when the contact is not found in the database."""
        # fetchall returns empty list, accessing [0] will raise IndexError in the code
        features.cursor.fetchall.return_value = []

        mobile_no, query = features.findContact("call ghost")

        # Should return 0, 0
        self.assertEqual(mobile_no, 0)
        self.assertEqual(query, 0)

        # Should speak error message
        mock_command.speak.assert_called_with('not exist in contacts')

    def test_findContact_db_error(self):
        """Test handling of database errors."""
        features.cursor.execute.side_effect = Exception("DB Error")

        mobile_no, query = features.findContact("call error")

        self.assertEqual(mobile_no, 0)
        self.assertEqual(query, 0)
        mock_command.speak.assert_called_with('not exist in contacts')

if __name__ == '__main__':
    unittest.main()
