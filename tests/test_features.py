import unittest
from unittest.mock import MagicMock, patch, call
import sys
import os

# Define mocks globally so we can access them in tests
mock_sqlite3 = MagicMock()
mock_con = MagicMock()
mock_cursor = MagicMock()
mock_sqlite3.connect.return_value = mock_con
mock_con.cursor.return_value = mock_cursor

mock_playsound = MagicMock()
mock_eel = MagicMock()
mock_pyautogui = MagicMock()
mock_pywhatkit = MagicMock()
mock_speak = MagicMock()
mock_hugchat = MagicMock()
mock_pvporcupine = MagicMock()
mock_pyaudio = MagicMock()
mock_genai = MagicMock()
mock_markdown2 = MagicMock()
mock_bs4 = MagicMock()
mock_webbrowser = MagicMock()
mock_subprocess = MagicMock()

modules_to_patch = {
    'sqlite3': mock_sqlite3,
    'playsound': mock_playsound,
    'eel': mock_eel,
    'pyautogui': mock_pyautogui,
    'pywhatkit': mock_pywhatkit,
    'engine.command': MagicMock(),
    'hugchat': mock_hugchat,
    'pvporcupine': mock_pvporcupine,
    'pyaudio': mock_pyaudio,
    'google': MagicMock(),
    'google.generativeai': mock_genai,
    'markdown2': mock_markdown2,
    'bs4': mock_bs4,
    'webbrowser': mock_webbrowser,
    'subprocess': mock_subprocess,
}
# Configure nested mocks
modules_to_patch['engine.command'].speak = mock_speak
modules_to_patch['eel'].expose.side_effect = lambda f: f

class TestFeatures(unittest.TestCase):
    def setUp(self):
        # Patch sys.modules
        self.patcher = patch.dict(sys.modules, modules_to_patch)
        self.patcher.start()

        # Ensure engine.features is re-imported to use mocks
        if 'engine.features' in sys.modules:
            del sys.modules['engine.features']
        if 'engine.helper' in sys.modules:
            del sys.modules['engine.helper']

        import engine.features
        self.features = engine.features

        # Reset mocks
        mock_cursor.reset_mock()
        mock_cursor.fetchall.side_effect = None
        mock_cursor.fetchall.return_value = MagicMock()
        mock_cursor.fetchone.side_effect = None
        mock_cursor.fetchone.return_value = MagicMock()
        mock_con.reset_mock()
        mock_playsound.reset_mock()
        mock_eel.reset_mock()
        mock_pyautogui.reset_mock()
        mock_speak.reset_mock()
        mock_pywhatkit.reset_mock()
        mock_webbrowser.reset_mock()
        mock_subprocess.reset_mock()

    def tearDown(self):
        self.patcher.stop()

    def test_playAssistantSound(self):
        self.features.playAssistantSound()
        # features.py imports playsound function from playsound module
        mock_playsound.playsound.assert_called_with("www\\assets\\audio\\start_sound.mp3")

    def test_openCommand_app_found(self):
        # Setup mock db response for sys_command
        mock_cursor.fetchall.return_value = [("C:\\Path\\To\\App.exe",)]

        # We need create=True because os.startfile might not exist on the test runner OS
        with patch.object(self.features.os, 'startfile', create=True) as mock_startfile:
            self.features.openCommand("open notepad")

            # Verify DB query
            mock_cursor.execute.assert_called_with('SELECT path FROM sys_command WHERE name IN (?)', ('notepad',))

            # Verify action
            mock_startfile.assert_called_with("C:\\Path\\To\\App.exe")
            # Note: The code preserves the space after removing "open", resulting in "  notepad"
            mock_speak.assert_called_with("Opening  notepad")

    def test_openCommand_web_found(self):
        # Setup mock db response: empty for sys_command, found for web_command
        mock_cursor.fetchall.side_effect = [[], [("https://www.youtube.com",)]]

        # We mocked webbrowser in sys.modules, so self.features.webbrowser is mock_webbrowser
        self.features.openCommand("open youtube")

        # Verify DB queries
        self.assertEqual(mock_cursor.execute.call_count, 2)

        # Verify action
        mock_webbrowser.open.assert_called_with("https://www.youtube.com")
        # Note: The code preserves the space after removing "open", resulting in "  youtube"
        mock_speak.assert_called_with("Opening  youtube")

    def test_openCommand_not_found(self):
        # Setup mock db response: empty for both
        mock_cursor.fetchall.side_effect = [[], []]

        with patch.object(self.features.os, 'system') as mock_system:
            self.features.openCommand("open something")

            # Verify fallback
            # Note: The code preserves the space after removing "open", resulting in "  something"
            mock_system.assert_called_with('start  something')
            mock_speak.assert_called_with("Opening  something")

    def test_PlayYoutube(self):
        # We need to patch extract_yt_term inside the loaded module
        # Since we just imported it, we can patch it on self.features

        # However, features.py does `from engine.helper import extract_yt_term`.
        # So we must patch `engine.features.extract_yt_term`.
        # Since engine.features IS self.features, we can patch `self.features.extract_yt_term`.
        # But `patch` expects a string name.

        # We can use `patch.object`.
        with patch.object(self.features, 'extract_yt_term', return_value="some song"):
            self.features.PlayYoutube("play some song on youtube")

            mock_speak.assert_called_with("Playing some song on YouTube")
            mock_pywhatkit.playonyt.assert_called_with("some song")

    def test_findContact_found(self):
        # Mock remove_words
        with patch.object(self.features, 'remove_words', return_value="pawan"):
            mock_cursor.fetchall.return_value = [("1234567890",)]

            mobile, query = self.features.findContact("call pawan")

            self.assertEqual(mobile, "+911234567890")
            self.assertEqual(query, "pawan")

    def test_findContact_not_found(self):
        with patch.object(self.features, 'remove_words', return_value="unknown"):
            mock_cursor.fetchall.side_effect = Exception("Not found")

            mobile, query = self.features.findContact("call unknown")

            mock_speak.assert_called_with('not exist in contacts')
            self.assertEqual(mobile, 0)
            self.assertEqual(query, 0)

    def test_whatsApp_message(self):
        # Mock subprocess.run and pyautogui
        # We mocked subprocess in sys.modules, so self.features.subprocess is mock_subprocess
        # We mocked pyautogui in sys.modules, so self.features.pyautogui is mock_pyautogui

        with patch('time.sleep'): # skip sleep

            self.features.whatsApp("1234567890", "hello", "message", "pawan")

            # Check if subprocess was called (twice as per code)
            self.assertEqual(mock_subprocess.run.call_count, 2)

            # Check speak message
            mock_speak.assert_called_with("message send successfully to pawan")

    def test_makeCall(self):
        with patch.object(self.features.os, 'system') as mock_system:
            self.features.makeCall("pawan", "1234567890")

            mock_speak.assert_called_with("Calling pawan")
            expected_cmd = 'adb shell am start -a android.intent.action.CALL -d tel:1234567890'
            mock_system.assert_called_with(expected_cmd)

    def test_sendMessage(self):
        # sendMessage imports helper functions locally.
        # `from engine.helper import replace_spaces_with_percent_s...`
        # Since we delete `engine.helper` in setUp, it will be re-imported.
        # But we didn't explicitly mock `engine.helper` in `modules_to_patch`.
        # However, we mocked `markdown2` and `bs4` which `engine.helper` needs.
        # So `engine.helper` will be the real module, but using mocked deps.

        # To test `sendMessage`, we want to mock `replace_spaces_with_percent_s` etc.
        # Since they are imported LOCALLY inside `sendMessage`, we can't easily patch them on `engine.helper`
        # BEFORE calling `sendMessage` unless `engine.helper` is already imported.

        # `engine.helper` is imported by `engine.features` at top level: `from engine.helper import ...`
        # So `sys.modules['engine.helper']` exists.

        # So we can patch `sys.modules['engine.helper'].replace_spaces_with_percent_s`.
        # Or patch `engine.helper.replace_spaces_with_percent_s`.

        with patch('engine.helper.replace_spaces_with_percent_s', side_effect=lambda x: x.replace(' ', '%s')) as mock_replace, \
             patch('engine.helper.goback') as mock_goback, \
             patch('engine.helper.keyEvent') as mock_keyEvent, \
             patch('engine.helper.tapEvents') as mock_tapEvents, \
             patch('engine.helper.adbInput') as mock_adbInput, \
             patch('time.sleep'):

             self.features.sendMessage("hello world", "1234567890", "pawan")

             mock_speak.assert_any_call("sending message")
             mock_speak.assert_any_call("message send successfully to pawan")
             mock_adbInput.assert_any_call("hello%sworld")

    def test_assistantName(self):
        name = self.features.assistantName()
        self.assertEqual(name, self.features.ASSISTANT_NAME)

    def test_personalInfo(self):
        mock_cursor.fetchall.return_value = [("Jarvis", "AI", "123", "email", "City")]

        self.features.personalInfo()

        mock_eel.getData.assert_called()

    def test_updatePersonalInfo_update(self):
        # First fetchone returns count > 0
        mock_cursor.fetchone.return_value = [1]

        self.features.updatePersonalInfo("Name", "Desig", "123", "email", "City")

        # Verify UPDATE was called
        args, _ = mock_cursor.execute.call_args_list[1] # 0 is select count, 1 is update
        self.assertIn("UPDATE info", args[0])
        self.assertEqual(args[1], ("Name", "Desig", "123", "email", "City"))

        mock_con.commit.assert_called()

    def test_updatePersonalInfo_insert(self):
        # First fetchone returns count == 0
        mock_cursor.fetchone.return_value = [0]

        self.features.updatePersonalInfo("Name", "Desig", "123", "email", "City")

        # Verify INSERT was called
        args, _ = mock_cursor.execute.call_args_list[1]
        self.assertIn("INSERT INTO info", args[0])

        mock_con.commit.assert_called()

    def test_sysCommand_crud(self):
        # Display
        mock_cursor.fetchall.return_value = [(1, "cmd", "path")]
        self.features.displaySysCommand()
        mock_eel.displaySysCommand.assert_called()

        # Add
        self.features.addSysCommand("new_cmd", "new_path")
        mock_cursor.execute.assert_called_with('''INSERT INTO sys_command VALUES (?, ?, ?)''', (None, "new_cmd", "new_path"))
        mock_con.commit.assert_called()

        # Delete
        self.features.deleteSysCommand(1)
        mock_cursor.execute.assert_called_with("DELETE FROM sys_command WHERE id = ?", (1,))
        mock_con.commit.assert_called()

    def test_webCommand_crud(self):
        # Display
        mock_cursor.fetchall.return_value = [(1, "web", "url")]
        self.features.displayWebCommand()
        mock_eel.displayWebCommand.assert_called()

        # Add
        self.features.addWebCommand("new_web", "new_url")
        mock_cursor.execute.assert_called_with('''INSERT INTO web_command VALUES (?, ?, ?)''', (None, "new_web", "new_url"))
        mock_con.commit.assert_called()

        # Delete
        self.features.deleteWebCommand(1)
        mock_cursor.execute.assert_called_with("DELETE FROM web_command WHERE Id = ?", (1,))
        mock_con.commit.assert_called()

    def test_contacts_crud(self):
        # Display
        mock_cursor.fetchall.return_value = [(1, "name", "123")]
        self.features.displayPhoneBookCommand()
        mock_eel.displayPhoneBookCommand.assert_called()

        # Insert
        self.features.InsertContacts("Name", "123", "email", "City")
        mock_cursor.execute.assert_called_with('''INSERT INTO contacts VALUES (?, ?, ?, ?, ?)''', (None, "Name", "123", "email", "City"))
        mock_con.commit.assert_called()

        # Delete
        self.features.deletePhoneBookCommand(1)
        mock_cursor.execute.assert_called_with("DELETE FROM contacts WHERE Id = ?", (1,))
        mock_con.commit.assert_called()

if __name__ == '__main__':
    unittest.main()
