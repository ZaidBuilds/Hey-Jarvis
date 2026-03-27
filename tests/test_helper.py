import unittest
from engine.helper import replace_spaces_with_percent_s

class TestHelper(unittest.TestCase):
    def test_standard_case(self):
        """Test with a standard string containing spaces."""
        self.assertEqual(replace_spaces_with_percent_s("hello world"), "hello%sworld")
        self.assertEqual(replace_spaces_with_percent_s("this is a test"), "this%sis%sa%stest")

    def test_no_spaces(self):
        """Test with a string containing no spaces."""
        self.assertEqual(replace_spaces_with_percent_s("hello"), "hello")
        self.assertEqual(replace_spaces_with_percent_s(""), "")

    def test_multiple_consecutive_spaces(self):
        """Test with multiple consecutive spaces."""
        self.assertEqual(replace_spaces_with_percent_s("a  b"), "a%s%sb")
        self.assertEqual(replace_spaces_with_percent_s("   "), "%s%s%s")

    def test_leading_trailing_spaces(self):
        """Test with leading and trailing spaces."""
        self.assertEqual(replace_spaces_with_percent_s(" hello "), "%shello%s")
        self.assertEqual(replace_spaces_with_percent_s(" world"), "%sworld")
        self.assertEqual(replace_spaces_with_percent_s("bye "), "bye%s")

if __name__ == '__main__':
    unittest.main()
