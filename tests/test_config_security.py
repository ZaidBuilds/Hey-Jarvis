import os
import unittest
import subprocess

class TestConfigSecurity(unittest.TestCase):
    def test_llm_key_from_env(self):
        # Test case 1: Environment variable is set
        env = os.environ.copy()
        test_key = "test_secret_key_12345"
        env["LLM_KEY"] = test_key

        result = subprocess.run(
            ["python3", "-c", "import engine.config; print(engine.config.LLM_KEY)"],
            env=env,
            capture_output=True,
            text=True
        )

        self.assertEqual(result.returncode, 0, f"Import failed with stderr: {result.stderr}")
        self.assertEqual(result.stdout.strip(), test_key, "LLM_KEY should match the environment variable")

    def test_llm_key_default(self):
        # Test case 2: Environment variable is NOT set
        env = os.environ.copy()
        if "LLM_KEY" in env:
            del env["LLM_KEY"]

        result = subprocess.run(
            ["python3", "-c", "import engine.config; print(engine.config.LLM_KEY)"],
            env=env,
            capture_output=True,
            text=True
        )

        self.assertEqual(result.returncode, 0, f"Import failed with stderr: {result.stderr}")
        self.assertEqual(result.stdout.strip(), "", "LLM_KEY should default to empty string")

if __name__ == "__main__":
    unittest.main()
