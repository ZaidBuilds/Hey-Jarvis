import unittest
from engine.helper import remove_words

class TestRemoveWords(unittest.TestCase):

    def test_basic_removal(self):
        """Test removing specific words from a string."""
        input_str = "Hello world this is a test"
        remove = ["this", "is", "a"]
        expected = "Hello world test"
        self.assertEqual(remove_words(input_str, remove), expected)

    def test_case_insensitive_removal(self):
        """Test that words are removed regardless of case in the input."""
        input_str = "Hello World THIS is A test"
        remove = ["this", "is", "a"]
        expected = "Hello World test"
        self.assertEqual(remove_words(input_str, remove), expected)

    def test_empty_string(self):
        """Test with an empty input string."""
        input_str = ""
        remove = ["word"]
        expected = ""
        self.assertEqual(remove_words(input_str, remove), expected)

    def test_empty_removal_list(self):
        """Test with an empty list of words to remove."""
        input_str = "Hello world"
        remove = []
        expected = "Hello world"
        self.assertEqual(remove_words(input_str, remove), expected)

    def test_no_match(self):
        """Test when no words in the input match the removal list."""
        input_str = "Hello world"
        remove = ["foo", "bar"]
        expected = "Hello world"
        self.assertEqual(remove_words(input_str, remove), expected)

    def test_all_match(self):
        """Test when all words in the input match the removal list."""
        input_str = "foo bar"
        remove = ["foo", "bar"]
        expected = ""
        self.assertEqual(remove_words(input_str, remove), expected)

    def test_preserve_case(self):
        """Test that remaining words preserve their original case."""
        input_str = "HeLLo WoRLd"
        remove = ["foo"]
        expected = "HeLLo WoRLd"
        self.assertEqual(remove_words(input_str, remove), expected)

    def test_punctuation_behavior(self):
        """Test behavior with punctuation attached to words."""
        # Note: current implementation splits by whitespace, so "world!" is a single token "world!"
        # "world!".lower() != "world", so it won't be removed if "world" is in remove list.
        input_str = "Hello, world!"
        remove = ["hello", "world"]
        expected = "Hello, world!"
        self.assertEqual(remove_words(input_str, remove), expected)

if __name__ == '__main__':
    unittest.main()
