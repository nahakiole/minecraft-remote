from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch
from urllib.error import HTTPError
from zipfile import ZipFile

from minecraft_remote.installer import (
    ModInstallError,
    default_minecraft_dir,
    install_jar,
    jar_from_release_zip,
    release_tag_candidates,
    resolve_release,
    select_release_asset,
)


def release_zip(*names: str) -> bytes:
    output = io.BytesIO()
    with ZipFile(output, "w") as archive:
        for name in names:
            archive.writestr(name, f"contents of {name}".encode())
    return output.getvalue()


class InstallerTests(unittest.TestCase):
    def test_release_tag_candidates_support_old_short_zero_tag(self) -> None:
        self.assertEqual(release_tag_candidates("0.3.0"), ("v0.3.0", "v0.3"))
        self.assertEqual(release_tag_candidates("0.4.1"), ("v0.4.1",))

    @patch("minecraft_remote.installer._release_json")
    def test_matching_release_falls_back_to_old_short_tag(self, release_json) -> None:
        missing = HTTPError("https://example.invalid/v0.3.0", 404, "missing", {}, None)
        release_json.side_effect = [missing, {"tag_name": "v0.3"}]

        release = resolve_release("0.3.0")

        self.assertEqual(release["tag_name"], "v0.3")
        self.assertEqual(
            release_json.call_args_list,
            [
                call("https://api.github.com/repos/nahakiole/minecraft-remote/releases/tags/v0.3.0"),
                call("https://api.github.com/repos/nahakiole/minecraft-remote/releases/tags/v0.3"),
            ],
        )

    def test_default_minecraft_directories(self) -> None:
        home = Path("/home/player")
        self.assertEqual(
            default_minecraft_dir(system="Windows", home=home, environ={"APPDATA": "C:/Users/Player/AppData/Roaming"}),
            Path("C:/Users/Player/AppData/Roaming/.minecraft"),
        )
        self.assertEqual(
            default_minecraft_dir(system="Darwin", home=home),
            home / "Library" / "Application Support" / "minecraft",
        )
        self.assertEqual(default_minecraft_dir(system="Linux", home=home), home / ".minecraft")

    def test_select_release_asset_uses_current_operating_system(self) -> None:
        release = {
            "assets": [
                {"name": "minecraft-remote-0.4.0-ubuntu-latest.zip", "browser_download_url": "linux"},
                {"name": "minecraft-remote-0.4.0-windows-latest.zip", "browser_download_url": "windows"},
            ]
        }
        self.assertEqual(select_release_asset(release, system="Windows")["browser_download_url"], "windows")

    def test_release_zip_must_contain_one_runnable_jar(self) -> None:
        name, data = jar_from_release_zip(
            release_zip("minecraft-remote-0.4.0.jar", "minecraft-remote-0.4.0-sources.jar")
        )
        self.assertEqual(name, "minecraft-remote-0.4.0.jar")
        self.assertEqual(data, b"contents of minecraft-remote-0.4.0.jar")

        with self.assertRaisesRegex(ModInstallError, "found 0"):
            jar_from_release_zip(release_zip("README.txt"))

    def test_install_jar_replaces_only_older_minecraft_remote_jars(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            minecraft_dir = Path(directory)
            mods = minecraft_dir / "mods"
            mods.mkdir()
            old = mods / "minecraft-remote-0.3.0.jar"
            other = mods / "another-mod.jar"
            old.write_bytes(b"old")
            other.write_bytes(b"other")

            target, removed = install_jar("minecraft-remote-0.4.0.jar", b"new", minecraft_dir)

            self.assertEqual(target.read_bytes(), b"new")
            self.assertEqual(removed, (old,))
            self.assertFalse(old.exists())
            self.assertEqual(other.read_bytes(), b"other")

    def test_unsupported_platform_has_a_clear_error(self) -> None:
        with self.assertRaisesRegex(ModInstallError, "not supported"):
            select_release_asset({"assets": []}, system="Plan9")


if __name__ == "__main__":
    unittest.main()
