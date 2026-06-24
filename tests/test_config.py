from pathlib import Path
import tempfile
import unittest

from hermes_monitor.config import load_config


class ConfigTests(unittest.TestCase):
    def test_load_config_defaults_interval(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_file = Path(directory) / "config.yaml"
            config_file.write_text(
                """
checks:
  - name: local
    type: tcp
    host: 127.0.0.1
    port: 80
""",
                encoding="utf-8",
            )

            config = load_config(config_file)

        self.assertEqual(config["interval_seconds"], 60)
        self.assertEqual(config["checks"][0]["name"], "local")

    def test_load_config_rejects_unknown_check_type(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_file = Path(directory) / "config.yaml"
            config_file.write_text(
                """
checks:
  - name: bad
    type: ping
""",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "unsupported type"):
                load_config(config_file)

    def test_load_config_rejects_missing_required_fields(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_file = Path(directory) / "config.yaml"
            config_file.write_text(
                """
checks:
  - name: broken-http
    type: http
""",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "missing required field"):
                load_config(config_file)

    def test_load_config_accepts_empty_checks_list(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_file = Path(directory) / "config.yaml"
            config_file.write_text("interval_seconds: 60\nchecks: []\n", encoding="utf-8")

            config = load_config(config_file)

        self.assertEqual(config["checks"], [])


if __name__ == "__main__":
    unittest.main()
