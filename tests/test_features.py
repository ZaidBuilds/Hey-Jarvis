import sys
import unittest
from unittest.mock import MagicMock, patch, call
import json

# Create mocks for external dependencies
modules_to_mock = [
    'playsound',
    'eel',
    'pyautogui',
    'pywhatkit',
    'pvporcupine',
    'pyaudio',
    'hugchat',
    'google',
    'google.generativeai',
    'engine.command',
    'engine.helper',
    'webbrowser',
    'subprocess'
]

for module in modules_to_mock:
    sys.modules[module] = MagicMock()

# IMPORTANT: Link submodules to parent package mocks to ensure consistency
sys.modules['google'].generativeai = sys.modules['google.generativeai']

# Specifically for config, set the attributes
sys.modules['engine.config'] = MagicMock()
sys.modules['engine.config'].ASSISTANT_NAME = "jarvis"
sys.modules['engine.config'].LLM_KEY = "test_key"

# Configure eel.expose to be a pass-through decorator
def expose_side_effect(func):
    return func
sys.modules['eel'].expose.side_effect = expose_side_effect

# Mock sqlite3 to prevent database connection
sqlite3_mock = MagicMock()
sys.modules['sqlite3'] = sqlite3_mock
con_mock = MagicMock()
sqlite3_mock.connect.return_value = con_mock
cursor_mock = MagicMock()
con_mock.cursor.return_value = cursor_mock

# Import the module under test
try:
    from engine import features
except ImportError as e:
    print(f"Import failed: {e}")
    features = None

class TestFeatures(unittest.TestCase):
    def setUp(self):
        if features is None:
            self.fail("Could not import engine.features")

        # Reset mocks
        sys.modules['playsound'].playsound.reset_mock()
        sys.modules['engine.command'].speak.reset_mock()

        # Reset cursor mock configuration
        cursor_mock.reset_mock()
        cursor_mock.fetchall.side_effect = None
        cursor_mock.fetchall.return_value = []
        cursor_mock.fetchone.side_effect = None
        cursor_mock.fetchone.return_value = None

        sys.modules['webbrowser'].open.reset_mock()
        sys.modules['subprocess'].run.reset_mock()
        sys.modules['pyautogui'].hotkey.reset_mock()
        sys.modules['pyautogui'].press.reset_mock()
        sys.modules['pyautogui'].typewrite.reset_mock()
        sys.modules['pyautogui'].keyDown.reset_mock()
        sys.modules['pyautogui'].keyUp.reset_mock()
        sys.modules['engine.helper'].extract_yt_term.reset_mock()
        sys.modules['engine.helper'].remove_words.reset_mock()
        sys.modules['engine.helper'].markdown_to_text.reset_mock()
        sys.modules['google.generativeai'].GenerativeModel.reset_mock()
        sys.modules['hugchat'].reset_mock()
        sys.modules['hugchat'].hugchat.reset_mock()
        sys.modules['eel'].getData.reset_mock()

    def test_play_assistant_sound(self):
        features.playAssistantSound()
        sys.modules['playsound'].playsound.assert_called_with("www\\assets\\audio\\start_sound.mp3")

    @patch('engine.features.os.startfile', create=True)
    def test_open_command_sys_command_found(self, mock_startfile):
        cursor_mock.fetchall.return_value = [("C:\\Program Files\\App\\app.exe",)]
        features.openCommand("open app")

        sys.modules['engine.command'].speak.assert_called_with("Opening  app")
        mock_startfile.assert_called_with("C:\\Program Files\\App\\app.exe")

    def test_open_command_web_command_found(self):
        cursor_mock.fetchall.side_effect = [[], [("https://example.com",)]]
        features.openCommand("open example")
        sys.modules['engine.command'].speak.assert_called_with("Opening  example")
        sys.modules['webbrowser'].open.assert_called_with("https://example.com")

    @patch('engine.features.os.system')
    def test_open_command_fallback(self, mock_system):
        cursor_mock.fetchall.side_effect = [[], []]
        features.openCommand("open unknown")
        sys.modules['engine.command'].speak.assert_called_with("Opening  unknown")
        mock_system.assert_called_with("start  unknown")

    def test_play_youtube(self):
        sys.modules['engine.helper'].extract_yt_term.return_value = "song name"
        features.kit = MagicMock()
        features.PlayYoutube("play song name on youtube")
        sys.modules['engine.command'].speak.assert_called_with("Playing song name on YouTube")
        features.kit.playonyt.assert_called_with("song name")

    def test_play_youtube_kit_none(self):
        features.kit = None
        features.PlayYoutube("play song name on youtube")
        sys.modules['engine.command'].speak.assert_called_with("pywhatkit not available")
        features.kit = sys.modules['pywhatkit']

    def test_find_contact_found(self):
        sys.modules['engine.helper'].remove_words.return_value = "john"
        cursor_mock.fetchall.return_value = [("1234567890",)]
        mobile, query = features.findContact("call john")
        self.assertEqual(mobile, "+911234567890")
        self.assertEqual(query, "john")

    def test_find_contact_not_found(self):
        sys.modules['engine.helper'].remove_words.return_value = "unknown"
        cursor_mock.fetchall.side_effect = Exception("Not found")
        mobile, query = features.findContact("call unknown")
        sys.modules['engine.command'].speak.assert_called_with("not exist in contacts")
        self.assertEqual(mobile, 0)
        self.assertEqual(query, 0)

    def test_whatsapp_message(self):
        features.whatsApp("1234567890", "hello", "message", "john")
        self.assertTrue(sys.modules['subprocess'].run.called)
        sys.modules['pyautogui'].hotkey.assert_any_call('ctrl', 'f')
        sys.modules['pyautogui'].hotkey.assert_any_call('enter')
        sys.modules['engine.command'].speak.assert_called_with("message send successfully to john")

    def test_chatbot(self):
        chatbot_mock = MagicMock()
        sys.modules['hugchat'].hugchat.ChatBot.return_value = chatbot_mock
        chatbot_mock.chat.return_value = "I am a bot"

        response = features.chatBot("hello")

        self.assertEqual(response, "I am a bot")
        sys.modules['engine.command'].speak.assert_called_with("I am a bot")

    @patch('engine.features.os.system')
    def test_make_call(self, mock_system):
        features.makeCall("john", "1234567890")
        sys.modules['engine.command'].speak.assert_called_with("Calling john")
        mock_system.assert_called_with("adb shell am start -a android.intent.action.CALL -d tel:1234567890")

    def test_geminai(self):
        model_mock = MagicMock()
        sys.modules['google.generativeai'].GenerativeModel.return_value = model_mock
        response_mock = MagicMock()
        response_mock.text = "**response**"
        model_mock.generate_content.return_value = response_mock

        sys.modules['engine.helper'].markdown_to_text.return_value = "response"

        features.geminai("search something")

        model_mock.generate_content.assert_called_with(" something")
        sys.modules['engine.command'].speak.assert_called_with("response")

    def test_personal_info(self):
        cursor_mock.fetchall.side_effect = None
        cursor_mock.fetchall.return_value = [{"name": "Jarvis"}]
        res = features.personalInfo()
        sys.modules['eel'].getData.assert_called()
        self.assertEqual(res, 1)

    def test_update_personal_info_insert(self):
        cursor_mock.fetchone.return_value = [0]
        cursor_mock.fetchall.return_value = [{"name": "Name"}]

        features.updatePersonalInfo("Name", "Desig", "123", "email", "city")

        insert_called = False
        for call_args in cursor_mock.execute.call_args_list:
            if "INSERT INTO info" in call_args[0][0]:
                insert_called = True
                break
        self.assertTrue(insert_called)
        con_mock.commit.assert_called()
        sys.modules['eel'].getData.assert_called()

    def test_sys_command_crud(self):
        cursor_mock.fetchall.side_effect = None
        cursor_mock.fetchall.return_value = []
        features.displaySysCommand()
        sys.modules['eel'].displaySysCommand.assert_called()

        features.addSysCommand("cmd", "path")
        insert_called = False
        for call_args in cursor_mock.execute.call_args_list:
            if "INSERT INTO sys_command" in call_args[0][0]:
                insert_called = True
                break
        self.assertTrue(insert_called)
        con_mock.commit.assert_called()

        features.deleteSysCommand(1)
        delete_called = False
        for call_args in cursor_mock.execute.call_args_list:
            if "DELETE FROM sys_command" in call_args[0][0]:
                delete_called = True
                break
        self.assertTrue(delete_called)
        con_mock.commit.assert_called()

    def test_send_message(self):
        # Mock helper functions that are imported inside sendMessage
        sys.modules['engine.helper'].replace_spaces_with_percent_s.side_effect = lambda x: x.replace(' ', '%s')

        features.sendMessage("hello world", "123 456", "john")

        sys.modules['engine.command'].speak.assert_called_with("message send successfully to john")
        # Verify helper calls
        sys.modules['engine.helper'].goback.assert_called_with(4)
        sys.modules['engine.helper'].keyEvent.assert_called_with(3)
        sys.modules['engine.helper'].tapEvents.assert_called()
        sys.modules['engine.helper'].adbInput.assert_called()

    def test_web_command_crud(self):
        cursor_mock.fetchall.return_value = []
        features.displayWebCommand()
        sys.modules['eel'].displayWebCommand.assert_called()

        features.addWebCommand("name", "url")
        self.assertTrue(any("INSERT INTO web_command" in call[0][0] for call in cursor_mock.execute.call_args_list))

        features.deleteWebCommand(1)
        self.assertTrue(any("DELETE FROM web_command" in call[0][0] for call in cursor_mock.execute.call_args_list))

    def test_phonebook_command_crud(self):
        cursor_mock.fetchall.return_value = []
        features.displayPhoneBookCommand()
        sys.modules['eel'].displayPhoneBookCommand.assert_called()

        features.InsertContacts("Name", "Mobile", "Email", "City")
        self.assertTrue(any("INSERT INTO contacts" in call[0][0] for call in cursor_mock.execute.call_args_list))

        features.deletePhoneBookCommand(1)
        self.assertTrue(any("DELETE FROM contacts" in call[0][0] for call in cursor_mock.execute.call_args_list))

    def test_hotword_detection(self):
        # Mock pvporcupine and pyaudio
        porcupine_mock = MagicMock()
        porcupine_mock.frame_length = 512
        porcupine_mock.sample_rate = 16000
        sys.modules['pvporcupine'].create.return_value = porcupine_mock

        paud_mock = MagicMock()
        sys.modules['pyaudio'].PyAudio.return_value = paud_mock
        stream_mock = MagicMock()
        paud_mock.open.return_value = stream_mock

        # Data needed for unpack_from: frame_length * 2 bytes
        data = b'\x00' * (512 * 2)

        # loop 1: no keyword
        # loop 2: keyword detected
        # loop 3: exception to break
        stream_mock.read.side_effect = [data, data, Exception("End loop")]
        porcupine_mock.process.side_effect = [-1, 0]

        features.hotword()

        # Verify win+j shortcut
        sys.modules['pyautogui'].keyDown.assert_called_with("win")
        sys.modules['pyautogui'].press.assert_called_with("j")
        sys.modules['pyautogui'].keyUp.assert_called_with("win")

        # Verify clean up
        porcupine_mock.delete.assert_called()
        stream_mock.close.assert_called()
        paud_mock.terminate.assert_called()

if __name__ == '__main__':
    unittest.main()
