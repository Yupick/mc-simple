import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SERVER_PATH", tempfile.gettempdir())
os.environ.setdefault("JWT_SECRET", "test-secret")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.rcon_service import RCONService
from app.services.server_service import ServerService


class RCONServiceTests(unittest.TestCase):
    def test_parses_modern_list_response(self):
        result = RCONService.parse_list_response(
            "There are 2 of a max of 20 players online: Steve, Alex"
        )
        self.assertEqual(result["online"], 2)
        self.assertEqual(result["max"], 20)
        self.assertEqual(result["players"], ["Steve", "Alex"])

    def test_parses_empty_list_response(self):
        result = RCONService.parse_list_response(
            "There are 0 of a max of 20 players online:"
        )
        self.assertEqual(result["online"], 0)
        self.assertEqual(result["max"], 20)
        self.assertEqual(result["players"], [])

    def test_rejects_unknown_response(self):
        result = RCONService.parse_list_response("Unknown command")
        self.assertIn("error", result)


class ServerVersionTests(unittest.TestCase):
    def test_reads_version_history(self):
        with tempfile.TemporaryDirectory() as server_path:
            Path(server_path, "version_history.json").write_text(
                '{"currentVersion":"1.21.8-60-29c8822 (MC: 1.21.8)"}',
                encoding="utf-8",
            )
            service = ServerService()
            service.server_path = Path(server_path)
            service.pid_file = Path(server_path, "server.pid")

            version = service.get_version()

            self.assertEqual(version["paper"], "1.21.8")
            self.assertEqual(version["minecraft"], "1.21.8")

    def test_falls_back_to_paper_jar_name(self):
        with tempfile.TemporaryDirectory() as server_path:
            Path(server_path, "paper-1.21.8-60.jar").touch()
            service = ServerService()
            service.server_path = Path(server_path)
            service.pid_file = Path(server_path, "server.pid")

            version = service.get_version()

            self.assertEqual(version["paper"], "1.21.8-60")
            self.assertEqual(version["minecraft"], "1.21.8")


if __name__ == "__main__":
    unittest.main()
