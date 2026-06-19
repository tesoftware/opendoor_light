import os
import tempfile
import unittest
from pathlib import Path

from opendoor_service.config import load_dotenv


class ConfigTest(unittest.TestCase):
    def test_load_dotenv_overrides_existing_environment(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            env_path.write_text("LIGHT_ON_TIMEOUT_SECONDS=30\n", encoding="utf-8")

            old_value = os.environ.get("LIGHT_ON_TIMEOUT_SECONDS")
            os.environ["LIGHT_ON_TIMEOUT_SECONDS"] = "120"
            try:
                load_dotenv(env_path)
                self.assertEqual(os.environ["LIGHT_ON_TIMEOUT_SECONDS"], "30")
            finally:
                if old_value is None:
                    os.environ.pop("LIGHT_ON_TIMEOUT_SECONDS", None)
                else:
                    os.environ["LIGHT_ON_TIMEOUT_SECONDS"] = old_value


if __name__ == "__main__":
    unittest.main()

