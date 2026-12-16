"""Check optional rendering profiles without downloading any third-party binaries."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch
import zipfile

import render_profiles as render


class ProfileTest(unittest.TestCase):
    def test_client_only_downloads(self):
        for profile in render.PROFILES:
            with self.subTest(profile=profile):
                files = list(render.downloads(profile))
                self.assertEqual(len(files), len({item["path"] for item in files}))
                for item in files:
                    self.assertEqual(item["env"], {"client": "required", "server": "unsupported"})
                    self.assertEqual(len(item["hashes"]["sha512"]), 128)
                    self.assertEqual(len(item["hashes"]["sha1"]), 40)
                paths = [item["path"] for item in files]
                self.assertEqual(any(name.endswith(".dll") for name in paths), profile == "windows-rtx")
                if profile.startswith("mac-"):
                    self.assertEqual(len(files), 1)
                    self.assertTrue(paths[0].startswith("mods/MetalUpscaler-"))
                else:
                    self.assertTrue(any(name.startswith("mods/NeoForgeGGTU-") for name in paths))
                    self.assertTrue(any(name.startswith("mods/super_resolution-") for name in paths))

    def test_ggtu_only_interpolates(self):
        self.assertEqual(render.GGTU["frameGenMode"], "X2")
        self.assertEqual(render.GGTU["frameGenQuality"], "QUALITY")
        self.assertTrue(render.GGTU["frameGenAsyncPresent"])
        self.assertFalse(render.GGTU["upscalingEnabled"])
        self.assertFalse(render.GGTU["shaderPresetSync"])

    def test_foreign_binaries_are_rejected(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            helper = root / "helper.zip"
            with zipfile.ZipFile(helper, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("SkyExplorer-SR.exe", bytes(3901952))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                render.windows_files(helper, b"", True)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                render.mac_files(helper, False, b"")

    def test_apple_profiles(self):
        with patch.object(render, "check", return_value=b""), TemporaryDirectory() as directory:
            adapter = Path(directory) / render.DEPTH_JAR
            adapter.touch()
            for interpolate in (False, True):
                files = render.mac_files(adapter, interpolate, b'{"enabled":{"value":"ON"},"maxFps":20}')
                self.assertEqual(render.GNETUM in files, interpolate)
                if interpolate:
                    hud = json.loads(files[render.GNETUM])
                    self.assertEqual(hud["enabled"]["value"], "OFF")
                    self.assertEqual(hud["maxFps"], 20)
                cfg = tomllib.loads(files["config/metalupscaler-client.toml"].decode())
                self.assertEqual(cfg["render_scale"]["filter"], "METALFX_TEMPORAL" if interpolate else "METALFX")
                self.assertFalse(cfg["render_scale"]["dynamic"])
                self.assertTrue(cfg["macos"]["disable_with_shaders_and_distant_horizons"])
                self.assertEqual(cfg["macos"]["experimental"]["frame_generation"], interpolate)

    def test_reject_foreign_pack(self):
        with TemporaryDirectory() as directory:
            base = Path(directory) / "base.mrpack"
            with zipfile.ZipFile(base, "w") as archive:
                archive.writestr(render.INDEX, json.dumps({}))
                archive.writestr("overrides/options.txt", "unmanaged")
            with self.assertRaisesRegex(ValueError, "client files"):
                render.build(base, "windows-fsr2", Path(directory))


if __name__ == "__main__":
    unittest.main()
