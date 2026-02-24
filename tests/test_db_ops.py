import unittest
from unittest.mock import MagicMock, patch
import sys
import sqlite3
import json

# Mock dependencies
sys.modules['playsound'] = MagicMock()
# Configure eel mock to pass through decorated functions
mock_eel = MagicMock()
def expose(func):
    return func
mock_eel.expose = expose
sys.modules['eel'] = mock_eel

sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['pyttsx3'] = MagicMock()
sys.modules['speech_recognition'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['pyaudio'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['pyowm'] = MagicMock()
sys.modules['bs4'] = MagicMock()

# Now we can import engine.features
import engine.features
import engine.db

class ConnectionWrapper:
    def __init__(self, conn):
        self.conn = conn
    def close(self):
        # Ignore close on shared memory connection for tests
        pass
    def commit(self):
        self.conn.commit()
    def cursor(self):
        return self.conn.cursor()
    def __getattr__(self, name):
        return getattr(self.conn, name)

class TestDBOps(unittest.TestCase):
    def setUp(self):
        # Create a memory database for testing
        self.real_db = sqlite3.connect(':memory:')
        self.cursor = self.real_db.cursor()

        # Setup schema
        self.cursor.execute("CREATE TABLE IF NOT EXISTS sys_command(id integer primary key, name VARCHAR(100), path VARCHAR(1000))")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS web_command(id integer primary key, name VARCHAR(100), url VARCHAR(1000))")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS contacts (id integer primary key, name VARCHAR(200), mobile_no VARCHAR(255), email VARCHAR(255) NULL, address VARCHAR(255) NULL)")
        self.real_db.commit()

        self.wrapped_db = ConnectionWrapper(self.real_db)

        # Patch create_connection to return our wrapped db
        self.patcher = patch('engine.features.create_connection', return_value=self.wrapped_db)
        self.mock_create_connection = self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.real_db.close()

    def test_add_and_display_sys_command(self):
        # Test adding a command
        engine.features.addSysCommand("test_cmd", "C:/test.exe")

        # Verify it's in the DB
        self.cursor.execute("SELECT * FROM sys_command WHERE name='test_cmd'")
        res = self.cursor.fetchall()
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0][1], "test_cmd")
        self.assertEqual(res[0][2], "C:/test.exe")

        # Test displaying (this calls eel, which is mocked)
        engine.features.displaySysCommand()

        # Verify eel was called
        # The argument to displaySysCommand is a JSON string of the results
        call_args = sys.modules['eel'].displaySysCommand.call_args
        self.assertIsNotNone(call_args)
        args, _ = call_args
        json_data = json.loads(args[0])

        # Check if our command is in the json data
        found = any(cmd[1] == "test_cmd" for cmd in json_data)
        self.assertTrue(found)

    def test_find_contact(self):
        # Add contact
        self.cursor.execute("INSERT INTO contacts (name, mobile_no) VALUES (?, ?)", ("mom", "1234567890"))
        self.real_db.commit()

        # Test finding contact
        mobile, query = engine.features.findContact("call mom")

        self.assertEqual(mobile, "+911234567890")

    def test_find_contact_not_found(self):
        mobile, query = engine.features.findContact("call nobody")
        self.assertEqual(mobile, 0)

if __name__ == '__main__':
    unittest.main()
