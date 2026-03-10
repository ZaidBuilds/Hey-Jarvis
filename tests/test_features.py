import sys
import unittest
from unittest.mock import MagicMock, patch
import importlib

class TestUpdatePersonalInfo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 1. Patch sys.modules to mock external dependencies
        # This prevents side effects (like audio init) and allows testing without real libraries
        cls.modules_patcher = patch.dict(sys.modules, {
            'eel': MagicMock(),
            'playsound': MagicMock(),
            'pyautogui': MagicMock(),
            'pywhatkit': MagicMock(),
            'pvporcupine': MagicMock(),
            'pyaudio': MagicMock(),
            'hugchat': MagicMock(),
            'engine.command': MagicMock(),
            'engine.helper': MagicMock(),
            'google': MagicMock(),
            'google.generativeai': MagicMock(),
        })
        cls.modules_patcher.start()

        # 2. Configure eel.expose to return the decorated function
        # We need to access the mock object that was put into sys.modules
        sys.modules['eel'].expose.side_effect = lambda f: f

        # 3. Patch sqlite3.connect to mock database
        cls.sqlite_patcher = patch('sqlite3.connect')
        cls.mock_connect = cls.sqlite_patcher.start()

        # Setup mock connection and cursor
        cls.mock_con = MagicMock()
        cls.mock_cursor = MagicMock()
        cls.mock_connect.return_value = cls.mock_con
        cls.mock_con.cursor.return_value = cls.mock_cursor

        # 4. Import/Reload engine.features
        # We need to ensure engine.features is imported using the mocks we just set up.
        # If it was already imported, we reload it.
        if 'engine.features' in sys.modules:
            import engine.features
            importlib.reload(engine.features)
        else:
            import engine.features

        # Store reference to the imported module for use in tests
        cls.features = sys.modules['engine.features']

    @classmethod
    def tearDownClass(cls):
        # Stop patches to clean up
        cls.sqlite_patcher.stop()
        cls.modules_patcher.stop()

    def setUp(self):
        # Reset mocks before each test to ensure isolation
        self.features.cursor.reset_mock()
        self.features.con.reset_mock()
        self.features.eel.reset_mock()

    def test_update_existing_record(self):
        # Setup: Simulate that a record exists (count > 0)
        self.features.cursor.fetchone.return_value = [1]
        # Setup: Simulate returning data for personalInfo() call
        self.features.cursor.fetchall.return_value = [('OldName', 'OldDesig', 'OldMob', 'OldEmail', 'OldCity')]

        # Execute
        result = self.features.updatePersonalInfo("John", "Dev", "123", "john@test.com", "NYC")

        # Verify
        # Check SELECT COUNT(*)
        self.features.cursor.execute.assert_any_call("SELECT COUNT(*) FROM info")

        # Check UPDATE query
        expected_params = ("John", "Dev", "123", "john@test.com", "NYC")
        update_calls = [
            call for call in self.features.cursor.execute.call_args_list
            if "UPDATE info" in call[0][0]
        ]
        self.assertEqual(len(update_calls), 1, "UPDATE query should be called exactly once")
        self.assertEqual(update_calls[0][0][1], expected_params)

        # Check INSERT query NOT called
        insert_calls = [
            call for call in self.features.cursor.execute.call_args_list
            if "INSERT INTO info" in call[0][0]
        ]
        self.assertEqual(len(insert_calls), 0, "INSERT query should not be called")

        # Check commit
        self.features.con.commit.assert_called()
        self.assertEqual(result, 1)

    def test_insert_new_record(self):
        # Setup: Simulate that NO record exists (count == 0)
        self.features.cursor.fetchone.return_value = [0]
        # Setup: Simulate returning data for personalInfo() call
        self.features.cursor.fetchall.return_value = [('John', 'Dev', '123', 'john@test.com', 'NYC')]

        # Execute
        result = self.features.updatePersonalInfo("John", "Dev", "123", "john@test.com", "NYC")

        # Verify
        # Check SELECT COUNT(*)
        self.features.cursor.execute.assert_any_call("SELECT COUNT(*) FROM info")

        # Check INSERT query
        expected_params = ("John", "Dev", "123", "john@test.com", "NYC")
        insert_calls = [
            call for call in self.features.cursor.execute.call_args_list
            if "INSERT INTO info" in call[0][0]
        ]
        self.assertEqual(len(insert_calls), 1, "INSERT query should be called exactly once")
        self.assertEqual(insert_calls[0][0][1], expected_params)

        # Check UPDATE query NOT called
        update_calls = [
            call for call in self.features.cursor.execute.call_args_list
            if "UPDATE info" in call[0][0]
        ]
        self.assertEqual(len(update_calls), 0, "UPDATE query should not be called")

        # Check commit
        self.features.con.commit.assert_called()
        self.assertEqual(result, 1)

if __name__ == '__main__':
    unittest.main()
