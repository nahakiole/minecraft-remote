from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from minecraft_remote import MinecraftRemote, MinecraftRemoteCommandError, __version__
from minecraft_remote.cli import main
from minecraft_remote.doctor import (
    OK,
    PROBLEM,
    SKIPPED,
    check_fabric,
    check_minecraft_folder,
    check_mod_jar,
    check_paused,
    jar_version,
)
from minecraft_remote.starter import STARTER_PROGRAM


def run_cli(*args: str) -> tuple[int, str]:
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = main(list(args))
    return code, output.getvalue()


@contextlib.contextmanager
def working_directory(path: str):
    previous = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


def make_minecraft(root: Path, *, fabric: bool = True, jar: str | None = None) -> Path:
    folder = root / "minecraft"
    folder.mkdir()
    (folder / "versions" / "26.2").mkdir(parents=True)
    if fabric:
        (folder / "versions" / "fabric-loader-0.19.3-26.2").mkdir()
    (folder / "mods").mkdir()
    (folder / "mods" / "some-other-mod.jar").write_bytes(b"")
    if jar:
        (folder / "mods" / jar).write_bytes(b"jar")
    return folder


class NewCommandTests(unittest.TestCase):
    def test_creates_main_py_with_template(self) -> None:
        with tempfile.TemporaryDirectory() as directory, working_directory(directory):
            code, output = run_cli("new")
            path = Path(directory) / "main.py"
            self.assertEqual(code, 0)
            self.assertEqual(path.read_text(encoding="utf-8"), STARTER_PROGRAM)
            self.assertIn("Created main.py", output)
            self.assertIn("uv run main.py", output)
            self.assertIn("Escape", output)

    def test_template_compiles(self) -> None:
        compile(STARTER_PROGRAM, "main.py", "exec")

    def test_custom_filename(self) -> None:
        with tempfile.TemporaryDirectory() as directory, working_directory(directory):
            code, output = run_cli("new", "rocket.py")
            self.assertEqual(code, 0)
            self.assertTrue((Path(directory) / "rocket.py").is_file())
            self.assertIn("uv run rocket.py", output)

    def test_refuses_to_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as directory, working_directory(directory):
            path = Path(directory) / "main.py"
            path.write_text("my own work\n", encoding="utf-8")
            code, output = run_cli("new")
            self.assertEqual(code, 1)
            self.assertEqual(path.read_text(encoding="utf-8"), "my own work\n")
            self.assertIn("already exists", output)
            self.assertIn("--force", output)

    def test_force_overwrites(self) -> None:
        with tempfile.TemporaryDirectory() as directory, working_directory(directory):
            path = Path(directory) / "main.py"
            path.write_text("old\n", encoding="utf-8")
            code, output = run_cli("new", "--force")
            self.assertEqual(code, 0)
            self.assertEqual(path.read_text(encoding="utf-8"), STARTER_PROGRAM)
            self.assertIn("Replaced main.py", output)


class DoctorFolderCheckTests(unittest.TestCase):
    def test_missing_folder(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result, folder = check_minecraft_folder(Path(directory) / "nope")
            self.assertEqual(result.status, PROBLEM)
            self.assertIsNone(folder)
            self.assertIn("--minecraft-dir", result.hint)
            self.assertEqual(check_fabric(folder).status, SKIPPED)
            self.assertEqual(check_mod_jar(folder, "0.7.3").status, SKIPPED)

    def test_no_fabric(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            folder = make_minecraft(Path(directory), fabric=False)
            result = check_fabric(folder)
            self.assertEqual(result.status, PROBLEM)
            self.assertIn("https://fabricmc.net/use/installer/", result.hint)

    def test_fabric_found(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            folder = make_minecraft(Path(directory))
            result = check_fabric(folder)
            self.assertEqual(result.status, OK)
            self.assertIn("fabric-loader", result.detail)

    def test_no_jar(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = check_mod_jar(make_minecraft(Path(directory)), "0.7.3")
            self.assertEqual(result.status, PROBLEM)
            self.assertEqual(result.hint, "Run: uv run minecraft-remote install")

    def test_wrong_version_jar(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            folder = make_minecraft(Path(directory), jar="minecraft-remote-0.6.0.jar")
            result = check_mod_jar(folder, "0.7.3")
            self.assertEqual(result.status, PROBLEM)
            self.assertIn("0.6.0", result.detail)
            self.assertIn("minecraft-remote install", result.hint)

    def test_matching_jar(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            folder = make_minecraft(Path(directory), jar="minecraft-remote-0.7.3.jar")
            result = check_mod_jar(folder, "0.7.3")
            self.assertEqual(result.status, OK)
            self.assertEqual(result.detail, "minecraft-remote-0.7.3.jar")

    def test_jar_version_parsing(self) -> None:
        self.assertEqual(jar_version("minecraft-remote-0.7.3.jar"), "0.7.3")
        self.assertEqual(jar_version("minecraft-remote-0.3.jar"), "0.3")
        self.assertIsNone(jar_version("minecraft-remote.jar"))
        with tempfile.TemporaryDirectory() as directory:
            folder = make_minecraft(Path(directory), jar="minecraft-remote-0.3.jar")
            self.assertEqual(check_mod_jar(folder, "0.3.0").status, OK)

    def test_paused_is_a_note_not_a_problem(self) -> None:
        result = check_paused({"pause_screen": True})
        self.assertEqual(result.status, OK)
        self.assertIn("resume_game", result.hint)
        self.assertEqual(check_paused(None).status, SKIPPED)


class DoctorCommandTests(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.root = Path(self._directory.name)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def doctor(self, folder: Path) -> tuple[int, str]:
        return run_cli("doctor", "--minecraft-dir", str(folder))

    @contextlib.contextmanager
    def game(self, state: dict | Exception):
        state_patch = (
            patch.object(MinecraftRemote, "state", side_effect=state)
            if isinstance(state, Exception)
            else patch.object(MinecraftRemote, "state", return_value=state)
        )
        with (
            patch.object(MinecraftRemote, "connect"),
            patch.object(MinecraftRemote, "ping", return_value={"ok": True}),
            state_patch,
        ):
            yield

    def good_folder(self) -> Path:
        return make_minecraft(self.root, jar=f"minecraft-remote-{__version__}.jar")

    def test_all_good(self) -> None:
        with self.game({"pause_screen": False}):
            code, output = self.doctor(self.good_folder())
        self.assertEqual(code, 0)
        self.assertNotIn(PROBLEM, output)
        self.assertNotIn("Try this:", output)
        self.assertIn(f"OK       Python SDK: version {__version__}", output)
        self.assertTrue(output.rstrip().endswith("Everything looks good. Try: uv run main.py"))

    def test_connection_refused(self) -> None:
        with patch(
            "minecraft_remote.client.create_connection",
            side_effect=ConnectionRefusedError(61, "Connection refused"),
        ):
            code, output = self.doctor(self.good_folder())
        self.assertEqual(code, 1)
        self.assertIn("PROBLEM  Connection", output)
        self.assertIn("Try this: Start Minecraft with the Fabric profile", output)
        self.assertIn("SKIPPED  World", output)
        self.assertIn("SKIPPED  Game paused", output)
        self.assertNotIn("Technical detail", output)
        self.assertIn("1 thing(s) to fix. Start with the first PROBLEM above.", output)

    def test_no_world(self) -> None:
        with self.game(MinecraftRemoteCommandError("No world is loaded", code="no_world")):
            code, output = self.doctor(self.good_folder())
        self.assertEqual(code, 1)
        self.assertIn("PROBLEM  World", output)
        self.assertIn("Try this: Open a single-player world", output)

    def test_paused(self) -> None:
        with self.game({"pause_screen": True}):
            code, output = self.doctor(self.good_folder())
        self.assertEqual(code, 0)
        self.assertNotIn(PROBLEM, output)
        self.assertIn("Note: Programs that move the player should call mc.resume_game() first.", output)

    def test_missing_folder(self) -> None:
        with self.game({"pause_screen": False}):
            code, output = self.doctor(self.root / "missing")
        self.assertEqual(code, 1)
        self.assertIn("PROBLEM  Minecraft folder", output)
        self.assertIn("SKIPPED  Fabric", output)
        self.assertIn("Try this:", output)

    def test_no_fabric_and_no_jar(self) -> None:
        with self.game({"pause_screen": False}):
            code, output = self.doctor(make_minecraft(self.root, fabric=False))
        self.assertEqual(code, 1)
        self.assertIn("PROBLEM  Fabric", output)
        self.assertIn("PROBLEM  Minecraft Remote mod", output)
        self.assertIn("2 thing(s) to fix", output)

    def test_wrong_version_jar(self) -> None:
        with self.game({"pause_screen": False}):
            code, output = self.doctor(make_minecraft(self.root, jar="minecraft-remote-0.1.0.jar"))
        self.assertEqual(code, 1)
        self.assertIn("PROBLEM  Minecraft Remote mod", output)
        self.assertIn("Try this: Run: uv run minecraft-remote install", output)

    def test_url_option_is_used(self) -> None:
        with patch(
            "minecraft_remote.client.create_connection",
            side_effect=ConnectionRefusedError(61, "Connection refused"),
        ) as connect:
            run_cli("doctor", "--minecraft-dir", str(self.good_folder()), "--url", "ws://127.0.0.1:9999")
        self.assertEqual(connect.call_args.args[0], "ws://127.0.0.1:9999")
        self.assertEqual(connect.call_args.kwargs["timeout"], 3.0)


if __name__ == "__main__":
    unittest.main()
