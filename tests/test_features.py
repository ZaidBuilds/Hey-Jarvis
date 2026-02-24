import unittest
import sqlite3
import os
import sys
from unittest.mock import MagicMock, patch

# Mock dependencies
sys.modules['playsound'] = MagicMock()
eel_mock = MagicMock()
eel_mock.expose.side_effect = lambda func: func
sys.modules['eel'] = eel_mock
sys.modules['pyaudio'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()
sys.modules['pywhatkit'] = MagicMock()
sys.modules['pvporcupine'] = MagicMock()
sys.modules['hugchat'] = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = MagicMock()
sys.modules['markdown2'] = MagicMock()
sys.modules['bs4'] = MagicMock()
sys.modules['bs4'].BeautifulSoup = MagicMock()
sys.modules['engine.command'] = MagicMock()

# Import engine.features - this will execute module level code including DB connection
# We want to test that it works, so we let it connect to real jarvis.db or mocked one.
# Since we want to test logic, let's mock sqlite3.connect inside engine.features
# But that's hard because it's at module level.

# Strategy:
# 1. Create a temporary jarvis.db with known data.
# 2. Import engine.features.
# 3. Test functions.
# 4. Cleanup.

class TestFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create dummy DB
        cls.db_name = "jarvis.db"
        if os.path.exists(cls.db_name):
            os.rename(cls.db_name, cls.db_name + ".bak")

        con = sqlite3.connect(cls.db_name)
        cur = con.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS sys_command(id integer primary key, name VARCHAR(100), path VARCHAR(1000))")
        cur.execute("CREATE TABLE IF NOT EXISTS web_command(id integer primary key, name VARCHAR(100), url VARCHAR(1000))")
        cur.execute("CREATE TABLE IF NOT EXISTS contacts(id integer primary key, name VARCHAR(200), mobile_no VARCHAR(255), email VARCHAR(255) NULL, address VARCHAR(255) NULL)")
        cur.execute("CREATE TABLE IF NOT EXISTS info(name VARCHAR(100), designation VARCHAR(50),mobileno VARCHAR(40), email VARCHAR(200), city VARCHAR(300))")

        cur.execute("INSERT INTO sys_command VALUES (null, 'notepad', 'notepad.exe')")
        cur.execute("INSERT INTO web_command VALUES (null, 'google', 'https://google.com')")
        cur.execute("INSERT INTO contacts VALUES (null, 'mom', '1234567890', null, null)")

        con.commit()
        con.close()

        # Import engine.features
        import engine.features
        cls.features = engine.features

    @classmethod
    def tearDownClass(cls):
        # Close the global connection in engine.features if it exists (for clean cleanup on Windows especially)
        if hasattr(cls.features, 'con'):
            cls.features.con.close()

        if os.path.exists(cls.db_name):
            os.remove(cls.db_name)
        if os.path.exists(cls.db_name + ".bak"):
            os.rename(cls.db_name + ".bak", cls.db_name)

    def setUp(self):
        # Reset mocks
        self.features.speak = MagicMock()
        self.features.os.startfile = MagicMock()
        self.features.webbrowser.open = MagicMock()
        self.features.os.system = MagicMock()

    def test_openCommand_sys(self):
        self.features.openCommand("open notepad")
        self.features.os.startfile.assert_called_with("notepad.exe")

    def test_openCommand_web(self):
        self.features.openCommand("open google")
        self.features.webbrowser.open.assert_called_with("https://google.com")

    def test_findContact(self):
        mobile, query = self.features.findContact("call mom")
        self.assertTrue(mobile.endswith("1234567890"))

    def test_addSysCommand(self):
        self.features.addSysCommand("calculator", "calc.exe")
        # Verify
        con = sqlite3.connect(self.db_name)
        cur = con.cursor()
        cur.execute("SELECT path FROM sys_command WHERE name='calculator'")
        res = cur.fetchone()
        con.close()
        self.assertEqual(res[0], "calc.exe")

    def test_personalInfo(self):
        # Insert info first
        con = sqlite3.connect(self.db_name)
        cur = con.cursor()
        cur.execute("INSERT INTO info VALUES ('Me', 'Dev', '999', 'me@test.com', 'City')")
        con.commit()
        con.close()

        # Mock eel
        self.features.eel.getData = MagicMock()
        self.features.personalInfo()
        self.features.eel.getData.assert_called()

if __name__ == '__main__':
    unittest.main()
