import unittest
import sys
from unittest.mock import MagicMock, patch

class TestHelper(unittest.TestCase):

    def setUp(self):
        # Create a dictionary of mocks for the dependencies
        self.mock_modules = {
            'markdown2': MagicMock(),
            'bs4': MagicMock(),
        }
        # Start patching sys.modules
        self.patcher = patch.dict(sys.modules, self.mock_modules)
        self.patcher.start()

        # Import the module under test inside the patched environment
        # This ensures that if the module hasn't been imported yet,
        # it will use the mocked dependencies.
        import engine.helper
        self.module = engine.helper

    def tearDown(self):
        self.patcher.stop()

    def test_replace_spaces_with_percent_s(self):
        """Test replace_spaces_with_percent_s helper function."""
        func = self.module.replace_spaces_with_percent_s

        # Test case 1: Basic replacement
        self.assertEqual(func("hello world"), "hello%sworld")

        # Test case 2: No spaces
        self.assertEqual(func("helloworld"), "helloworld")

        # Test case 3: Empty string
        self.assertEqual(func(""), "")

        # Test case 4: Multiple spaces
        self.assertEqual(func("hello  world"), "hello%s%sworld")

        # Test case 5: Leading/Trailing spaces
        self.assertEqual(func(" hello "), "%shello%s")

        # Test case 6: All spaces
        self.assertEqual(func("   "), "%s%s%s")

if __name__ == '__main__':
    unittest.main()
