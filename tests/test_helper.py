import unittest
from engine.helper import remove_words

class TestRemoveWords(unittest.TestCase):
    def test_basic_removal(self):
        input_string = "hello world"
        words_to_remove = ["hello"]
        expected = "world"
        self.assertEqual(remove_words(input_string, words_to_remove), expected)

    def test_case_insensitivity(self):
        input_string = "Hello World"
        words_to_remove = ["hello"]
        expected = "World"
        self.assertEqual(remove_words(input_string, words_to_remove), expected)

    def test_no_removal(self):
        input_string = "hello world"
        words_to_remove = ["foo"]
        expected = "hello world"
        self.assertEqual(remove_words(input_string, words_to_remove), expected)

    def test_empty_input(self):
        input_string = ""
        words_to_remove = ["hello"]
        expected = ""
        self.assertEqual(remove_words(input_string, words_to_remove), expected)

    def test_empty_removal_list(self):
        input_string = "hello world"
        words_to_remove = []
        expected = "hello world"
        self.assertEqual(remove_words(input_string, words_to_remove), expected)

    def test_multiple_spaces(self):
        # Note: remove_words splits by whitespace and rejoins with a single space
        input_string = "hello   world"
        words_to_remove = ["hello"]
        expected = "world"
        self.assertEqual(remove_words(input_string, words_to_remove), expected)

    def test_multiple_spaces_no_removal(self):
         # Note: remove_words splits by whitespace and rejoins with a single space
        input_string = "hello   world"
        words_to_remove = ["foo"]
        expected = "hello world"
        self.assertEqual(remove_words(input_string, words_to_remove), expected)

if __name__ == '__main__':
    unittest.main()
