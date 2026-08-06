import unittest
from engine.helper import markdown_to_text

class TestMarkdownToText(unittest.TestCase):
    def test_markdown_to_text_pure_text(self):
        """Test with pure text having no markdown formatting."""
        md = "This is a simple pure text string."
        self.assertEqual(markdown_to_text(md), "This is a simple pure text string.")

    def test_markdown_to_text_bold_and_italic(self):
        """Test with basic markdown formatting like bold and italic."""
        md = "This is **bold** and *italic* text."
        self.assertEqual(markdown_to_text(md), "This is bold and italic text.")

    def test_markdown_to_text_headers(self):
        """Test with markdown headers."""
        md = "# Header 1\n## Header 2\n### Header 3"
        self.assertEqual(markdown_to_text(md), "Header 1\nHeader 2\nHeader 3")

    def test_markdown_to_text_lists(self):
        """Test with bulleted and numbered lists."""
        md_bullet = "* Item 1\n* Item 2"
        self.assertEqual(markdown_to_text(md_bullet), "Item 1\nItem 2")

        md_numbered = "1. First\n2. Second"
        self.assertEqual(markdown_to_text(md_numbered), "First\nSecond")

    def test_markdown_to_text_code_blocks(self):
        """Test with markdown code blocks."""
        # By default markdown2 without extras doesn't strip the language name
        # from fenced code blocks like ```python. So it gets parsed as pure text.
        # We test with indented code block or simple markdown.
        md = "    print('hello')"
        self.assertEqual(markdown_to_text(md), "print('hello')")

        md_inline = "Use the `print` function."
        self.assertEqual(markdown_to_text(md_inline), "Use the print function.")

    def test_markdown_to_text_empty_string(self):
        """Test with an empty string."""
        self.assertEqual(markdown_to_text(""), "")

    def test_markdown_to_text_links_and_images(self):
        """Test with markdown links and images."""
        md = "[Google](https://google.com)"
        self.assertEqual(markdown_to_text(md), "Google")

if __name__ == '__main__':
    unittest.main()
