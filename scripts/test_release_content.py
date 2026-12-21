#!/usr/bin/env python3

import hashlib
import importlib.util
import io
import os
import subprocess
import tarfile
import tempfile
import time
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("release_content.py")
SPEC = importlib.util.spec_from_file_location("release_content", MODULE_PATH)
release_content = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(release_content)


class ReleaseContentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self._write("themes/zulu/theme.toml", "[metadata]\nname = 'Zulu'\n")
        self._write("themes/alpha/theme.toml", "[metadata]\nname = 'Alpha'\n")
        self._write("templates/terminal/config.toml", "[metadata]\nname = 'Terminal'\n")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write(self, relative: str, content: str | bytes) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content)

    def _add_tracer(self, *, screenshot: str = "screenshots/desktop.png") -> None:
        self._write(
            "rices/tracer/rice.toml",
            "\n".join(
                [
                    "slug = 'tracer'",
                    "name = 'Tracer Rice'",
                    "theme = 'alpha'",
                    "wallpaper = 'wallpapers/desktop.jpg'",
                    "configs = ['terminal']",
                    f"screenshots = ['{screenshot}']",
                    "",
                ]
            ),
        )
        self._write("rices/tracer/wallpapers/desktop.jpg", b"wallpaper")
        if ".." not in screenshot:
            self._write(f"rices/tracer/{screenshot}", b"screenshot")

    def test_manifest_lists_all_item_kinds_in_sorted_order(self) -> None:
        self._add_tracer()
        data = release_content.manifest_data(
            self.root, "2.20260714.42", 2, "2026-07-14T00:00:00Z"
        )
        self.assertEqual(data["themes"], ["alpha", "zulu"])
        self.assertEqual(data["configs"], ["terminal"])
        self.assertEqual(data["integrations"], [])
        self.assertEqual(data["rices"], ["tracer"])

    def test_manifest_without_rices_keeps_existing_item_arrays(self) -> None:
        data = release_content.manifest_data(
            self.root, "2.20260714.42", 2, "2026-07-14T00:00:00Z"
        )
        self.assertEqual(data["themes"], ["alpha", "zulu"])
        self.assertEqual(data["configs"], ["terminal"])
        self.assertEqual(data["integrations"], [])
        self.assertEqual(data["rices"], [])

    def test_missing_rice_manifest_reports_actionable_path(self) -> None:
        (self.root / "rices" / "broken").mkdir(parents=True)
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].path, self.root / "rices/broken/rice.toml")
        self.assertEqual(errors[0].message, "missing rice.toml")

    def test_invalid_rice_toml_reports_actionable_path(self) -> None:
        self._write("rices/broken/rice.toml", "this = [")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].path, self.root / "rices/broken/rice.toml")
        self.assertIn("TOML parse failed", errors[0].message)

    def test_missing_reference_fails_validation(self) -> None:
        self._add_tracer()
        (self.root / "rices/tracer/screenshots/desktop.png").unlink()
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("screenshot asset is missing", errors[0].message)

    def test_missing_theme_and_config_references_fail_validation(self) -> None:
        self._add_tracer()
        manifest = self.root / "rices/tracer/rice.toml"
        manifest.write_text(
            manifest.read_text()
            .replace("theme = 'alpha'", "theme = 'missing-theme'")
            .replace("configs = ['terminal']", "configs = ['missing-config']")
        )
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("theme reference does not exist", errors[0].message)

        manifest.write_text(manifest.read_text().replace("missing-theme", "alpha"))
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("config reference does not exist", errors[0].message)

    def test_rice_macos_menu_bar_accepts_only_supported_values(self) -> None:
        self._add_tracer()
        manifest = self.root / "rices/tracer/rice.toml"
        original = manifest.read_text()

        manifest.write_text(original + "\n[macos]\nmenu_bar = 'auto_hide'\n")
        self.assertEqual(release_content.validate_content(self.root), [])

        manifest.write_text(original + "\n[macos]\nmenu_bar = 'hide_on_desktop'\n")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("[macos] menu_bar must be one of auto_hide", errors[0].message)

        manifest.write_text(original + "\n[macos]\ndock = 'hidden'\n")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("unknown [macos] keys: dock", errors[0].message)

        manifest.write_text(original + "\nmacos = 'auto_hide'\n")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("'macos' must be a table", errors[0].message)

    def test_rice_shell_bar_needs_a_fallback_it_replaces(self) -> None:
        self._add_tracer()
        manifest = self.root / "rices/tracer/rice.toml"
        original = manifest.read_text()

        manifest.write_text(
            original + "\n[shell]\nreplaces = ['terminal']\n\n[shell.bar]\nheight = 30\n"
        )
        self.assertEqual(release_content.validate_content(self.root), [])

        manifest.write_text(original + "\n[shell.bar]\nheight = 30\n")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("needs content schema major 3", errors[0].message)

        manifest.write_text(
            original + "\n[shell]\nreplaces = ['sketchybar-colors']\n\n[shell.bar]\n"
        )
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("not in the Rice's configs", errors[0].message)

        manifest.write_text(original + "\n[shell]\nreplaces = ['terminal']\n")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("replaces needs a [shell.bar] or [shell.borders]", errors[0].message)

        manifest.write_text(
            original + "\n[shell]\nreplaces = ['terminal']\n\n[shell.borders]\nwidth = 4\n"
        )
        self.assertEqual(release_content.validate_content(self.root), [])

        manifest.write_text(original + "\n[shell]\nborders = 'round'\n")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("borders must be a table", errors[0].message)

        manifest.write_text(original + "\nshell = 'bar'\n")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("'shell' must be a table", errors[0].message)

    def test_traversing_asset_reference_fails_validation(self) -> None:
        self._add_tracer(screenshot="../outside.png")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("confined relative path", errors[0].message)

    def test_symlink_in_rice_content_fails_validation(self) -> None:
        self._add_tracer()
        target = self.root / "rices/tracer/screenshots/desktop.png"
        target.unlink()
        target.symlink_to(self.root / "themes/alpha/theme.toml")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("symlinks are not allowed", errors[0].message)

    def test_symlink_in_non_rice_content_fails_validation(self) -> None:
        target = self.root / "templates/terminal/templates/theme.conf"
        target.parent.mkdir(parents=True)
        target.symlink_to(self.root / "themes/alpha/theme.toml")
        errors = release_content.validate_content(self.root)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].path, target)
        self.assertIn("symlinks are not allowed", errors[0].message)

    def test_build_release_packages_manifest_content_and_checksum(self) -> None:
        self._add_tracer()
        output = self.root / "dist"
        manifest, tarball, checksum = release_content.build_release(
            self.root,
            output,
            "2.20260714.42",
            2,
            "2026-07-14T00:00:00Z",
        )
        self.assertEqual(tarball.name, "ricekit-content-v2.20260714.42.tar.gz")
        self.assertEqual(checksum.name, f"{tarball.name}.sha256")
        release_content.verify_release(self.root, manifest, tarball, checksum)

        checksum.write_text("0" * 64 + "\n")
        with self.assertRaises(release_content.ContentError) as error:
            release_content.verify_release(self.root, manifest, tarball, checksum)
        self.assertIn("checksum does not match", error.exception.message)

        checksum.write_text(hashlib.sha256(tarball.read_bytes()).hexdigest().upper())
        with self.assertRaises(release_content.ContentError) as error:
            release_content.verify_release(self.root, manifest, tarball, checksum)
        self.assertIn("lowercase SHA256", error.exception.message)

    def test_verify_release_rejects_unsafe_archive_member(self) -> None:
        self._add_tracer()
        output = self.root / "dist"
        manifest, tarball, checksum = release_content.build_release(
            self.root,
            output,
            "2.20260714.42",
            2,
            "2026-07-14T00:00:00Z",
        )
        with tarfile.open(tarball, "w:gz") as archive:
            info = tarfile.TarInfo("../escape")
            info.size = 1
            archive.addfile(info, io.BytesIO(b"x"))
        checksum.write_text("0" * 64 + "\n")
        with self.assertRaises(release_content.ContentError) as error:
            release_content.verify_release(self.root, manifest, tarball, checksum)
        self.assertIn("unsafe archive entries", error.exception.message)

    def test_verify_release_rejects_special_archive_member(self) -> None:
        self._add_tracer()
        output = self.root / "dist"
        manifest, tarball, checksum = release_content.build_release(
            self.root,
            output,
            "2.20260714.42",
            2,
            "2026-07-14T00:00:00Z",
        )
        with tarfile.open(tarball, "w:gz") as archive:
            info = tarfile.TarInfo("named-pipe")
            info.type = tarfile.FIFOTYPE
            archive.addfile(info)
        with self.assertRaises(release_content.ContentError) as error:
            release_content.verify_release(self.root, manifest, tarball, checksum)
        self.assertIn("unsafe archive entries", error.exception.message)

    def test_verify_release_rejects_duplicate_directory_entries(self) -> None:
        self._add_tracer()
        output = self.root / "dist"
        manifest, tarball, checksum = release_content.build_release(
            self.root,
            output,
            "2.20260714.42",
            2,
            "2026-07-14T00:00:00Z",
        )
        with tarfile.open(tarball, "w:gz") as archive:
            for _ in range(2):
                info = tarfile.TarInfo("themes/")
                info.type = tarfile.DIRTYPE
                archive.addfile(info)
        with self.assertRaises(release_content.ContentError) as error:
            release_content.verify_release(self.root, manifest, tarball, checksum)
        self.assertIn("duplicate entry names", error.exception.message)

    def test_verify_release_rejects_unexpected_directory(self) -> None:
        self._add_tracer()
        output = self.root / "dist"
        manifest, tarball, checksum = release_content.build_release(
            self.root,
            output,
            "2.20260714.42",
            2,
            "2026-07-14T00:00:00Z",
        )
        with tarfile.open(tarball, "w:gz") as archive:
            info = tarfile.TarInfo("private/")
            info.type = tarfile.DIRTYPE
            archive.addfile(info)
        with self.assertRaises(release_content.ContentError) as error:
            release_content.verify_release(self.root, manifest, tarball, checksum)
        self.assertIn("unexpected directories", error.exception.message)

    def test_build_release_remains_compatible_without_rices_directory(self) -> None:
        output = self.root / "dist"
        manifest, tarball, checksum = release_content.build_release(
            self.root,
            output,
            "2.20260714.42",
            2,
            "2026-07-14T00:00:00Z",
        )
        self.assertIn('"rices": []', manifest.read_text())
        release_content.verify_release(self.root, manifest, tarball, checksum)

    def test_version_matches_ricekit_three_segment_selection_contract(self) -> None:
        self.assertEqual(
            release_content.validate_version("2.20260714.42", 2),
            (2, 20260714, 42),
        )
        for version in (
            "2026.07.14.0000",
            "2.20260714",
            "2.20260714.42.1",
            "content-v2.20260714.42",
            "2.20260714.run",
        ):
            with self.subTest(version=version):
                with self.assertRaises(release_content.ContentError):
                    release_content.validate_version(version, 2)

        with self.assertRaises(release_content.ContentError):
            release_content.validate_version("1.20260714.42", 2)
        with self.assertRaises(release_content.ContentError):
            release_content.validate_version("2.20260714.42", 1)

    def test_v1_release_window_ignores_drafts(self) -> None:
        releases = [
            {"tag_name": "draft-v9.0.0", "draft": True},
            {"tag_name": "content-v2.0.0", "draft": False},
            {"tag_name": "content-v1.9.9", "draft": False},
        ]
        self.assertEqual(release_content.check_v1_release_window(releases), 1)

    def test_v1_release_window_ignores_malformed_v1_tags(self) -> None:
        releases = [
            {"tag_name": "content-v1.backup", "draft": False},
            {"tag_name": "content-v1.2.3.4", "draft": False},
            {"tag_name": "content-v1.9.9", "draft": False},
        ]
        self.assertEqual(release_content.check_v1_release_window(releases), 2)

        with self.assertRaises(release_content.ContentError):
            release_content.check_v1_release_window(releases[:2])

    def test_v1_release_window_accepts_public_index_28(self) -> None:
        releases = [
            {"tag_name": f"content-v2.0.{index}", "draft": False}
            for index in range(28)
        ]
        releases.append({"tag_name": "content-v1.9.9", "draft": False})
        self.assertEqual(release_content.check_v1_release_window(releases), 28)

    def test_v1_release_window_rejects_public_index_29(self) -> None:
        releases = [
            {"tag_name": f"content-v2.0.{index}", "draft": False}
            for index in range(29)
        ]
        releases.append({"tag_name": "content-v1.9.9", "draft": False})
        with self.assertRaises(release_content.ContentError) as error:
            release_content.check_v1_release_window(releases)
        self.assertIn("would strand schema-v1 clients", error.exception.message)

    def test_v1_release_window_rejects_missing_v1(self) -> None:
        releases = [
            {"tag_name": f"content-v2.0.{index}", "draft": False}
            for index in range(30)
        ]
        with self.assertRaises(release_content.ContentError) as error:
            release_content.check_v1_release_window(releases)
        self.assertIn("no schema-v1 content release", error.exception.message)

    def test_publication_marker_blocks_release(self) -> None:
        marker = self.root / "rices/.publication-blocked"
        marker.parent.mkdir()
        marker.write_text("screenshots are provisional")
        with self.assertRaises(release_content.ContentError) as error:
            release_content.require_publication_ready(self.root)
        self.assertIn("screenshots are provisional", error.exception.message)

        marker.unlink()
        release_content.require_publication_ready(self.root)


# First-party Rices whose acceptance evidence (screenshot, clean-account run)
# is still pending. Each one must be named in the publication blocker so the
# main-branch release workflow refuses to ship it early.
PROVISIONAL_RICES = ("rose-pine-tiling",)


class ProductionRiceTests(unittest.TestCase):
    def test_full_desktop_rice_contract(self) -> None:
        root = MODULE_PATH.parent.parent
        rice = release_content.load_toml(root / "rices/rose-pine-tiling/rice.toml")

        self.assertEqual(rice["slug"], "rose-pine-tiling")
        self.assertEqual(rice["theme"], "rose-pine")
        self.assertEqual(
            rice["configs"],
            [
                "macos-appearance",
                "terminal-profile",
                "aerospace-colors",
                "sketchybar-colors",
                "jankyborders-colors",
            ],
        )
        # Every desktop tool must offer previewed, non-clobbering setup or be
        # covered by first-party guided installation plus a starter recipe.
        for slug, starter_path in (
            ("aerospace-colors", ".aerospace.toml"),
            ("sketchybar-colors", ".config/sketchybar/sketchybarrc"),
        ):
            config = release_content.load_toml(root / "templates" / slug / "config.toml")
            automatic = [
                action
                for action in config["setup"]["actions"]
                if action["type"] != "manual"
            ]
            self.assertEqual(len(automatic), 1, slug)
            self.assertEqual(automatic[0]["type"], "create_missing_default_config")
            self.assertEqual(automatic[0]["path"], starter_path)

        # The tiling look puts SketchyBar at the top edge; the Rice asks to
        # auto-hide the macOS menu bar (consented, restorable in RiceKit).
        self.assertEqual(rice["macos"], {"menu_bar": "auto_hide"})

        if not rice.get("screenshots"):
            blocker = (root / release_content.PUBLICATION_BLOCKER).read_text()
            self.assertIn("rices/rose-pine-tiling", blocker)

    def test_aerospace_starter_is_valid_toml_that_starts_ricekit_tools(self) -> None:
        import tomllib

        config = release_content.load_toml(
            MODULE_PATH.parent.parent / "templates/aerospace-colors/config.toml"
        )
        self.assertEqual(config["metadata"]["app"], "aerospace")
        self.assertNotIn("conflicts", config["metadata"]["setup_instructions"])
        (starter_action,) = [
            action
            for action in config["setup"]["actions"]
            if action["type"] == "create_missing_default_config"
        ]
        starter = tomllib.loads(starter_action["content"])

        self.assertIs(starter["start-at-login"], True)
        # AeroSpace warns on any config-version below the current maximum (2);
        # version 2 needs the bound workspaces listed explicitly.
        self.assertEqual(starter["config-version"], 2)
        bound = sorted(
            value.split()[1]
            for value in starter["mode"]["main"]["binding"].values()
            if isinstance(value, str) and value.startswith("workspace ")
        )
        self.assertEqual(sorted(starter["persistent-workspaces"]), bound)
        commands = starter["after-startup-command"]
        self.assertEqual(len(commands), 2)
        for command, script in zip(
            commands,
            (
                "$HOME/.config/sketchybar/ricekit-start.sh",
                "$HOME/.config/aerospace/ricekit-borders.sh",
            ),
        ):
            # Guarded so a disabled RiceKit config is skipped, not an error;
            # --aerospace-startup keeps a turned-off Rice off (#52).
            self.assertEqual(
                command,
                f'exec-and-forget [ -f "{script}" ] && /bin/bash "{script}" --aerospace-startup',
            )
        self.assertEqual(starter["mode"]["main"]["binding"]["alt-1"], "workspace 1")
        # The SketchyBar bar highlights the focused workspace from this hook.
        hook = starter["exec-on-workspace-change"]
        self.assertEqual(hook[:2], ["/bin/bash", "-c"])
        self.assertIn("--trigger aerospace_workspace_change", hook[2])
        self.assertIn('FOCUSED_WORKSPACE="$AEROSPACE_FOCUSED_WORKSPACE"', hook[2])
        self.assertTrue(hook[2].endswith("exit 0"))

    def test_first_party_launch_set_contract(self) -> None:
        root = MODULE_PATH.parent.parent
        errors = release_content.validate_content(root)
        self.assertEqual(errors, [])

        expected = {
            "flexoki-paper": {
                "theme": "flexoki-light",
                "wallpaper": "wallpapers/desktop.png",
                # The Rice keeps its own copy of Euan Deas's original PNG orb;
                # the theme now ships Omarchy's WebP backgrounds instead.
                "wallpaper_sha256": "5fec32ec9b7270c4afe5f36ac2885a8f37bff1a5a8ae4edb3b01b7d262628456",
                "configs": ["macos-appearance", "terminal-profile"],
            },
            "kanagawa-wave": {
                "theme": "kanagawa",
                "wallpaper": "wallpapers/desktop.jpg",
                # The Rice keeps its own copy of The Met's Open Access image;
                # the theme now ships Omarchy's backgrounds instead.
                "wallpaper_sha256": "cbb9988f2f18b9180a1cc0cf5dbb0e3bbf8f2e85d17930cf6ca9ab36fac36303",
                "configs": [
                    "macos-appearance",
                    "terminal-profile",
                    "ghostty-colors",
                ],
            },
            "osaka-jade-night": {
                "theme": "osaka-jade",
                "wallpaper": "wallpapers/desktop.jpg",
                "theme_wallpaper": "themes/osaka-jade/wallpapers/1-osaka-jade-bg.jpg",
                "configs": ["macos-appearance", "terminal-profile"],
            },
            "osaka-jade-desktop": {
                "theme": "osaka-jade",
                "wallpaper": "wallpapers/desktop.jpg",
                "theme_wallpaper": "themes/osaka-jade/wallpapers/1-osaka-jade-bg.jpg",
                "configs": [
                    "macos-appearance",
                    "terminal-profile",
                    "sketchybar-colors",
                    "jankyborders-colors",
                ],
            },
        }

        for slug, contract in expected.items():
            rice_dir = root / "rices" / slug
            rice = release_content.load_toml(rice_dir / "rice.toml")
            self.assertEqual(rice["slug"], slug)
            self.assertEqual(rice["theme"], contract["theme"])
            self.assertEqual(rice["wallpaper"], contract["wallpaper"])
            self.assertEqual(rice["configs"], contract["configs"])
            self.assertEqual(
                rice["configs"][:2], ["macos-appearance", "terminal-profile"]
            )
            self.assertGreaterEqual(len(rice["screenshots"]), 1)

            wallpaper = rice_dir / rice["wallpaper"]
            self.assertTrue(wallpaper.is_file())
            self.assertFalse(wallpaper.is_symlink())
            digest = hashlib.sha256(wallpaper.read_bytes()).hexdigest()
            if "theme_wallpaper" in contract:
                theme_wallpaper = root / contract["theme_wallpaper"]
                self.assertEqual(
                    digest, hashlib.sha256(theme_wallpaper.read_bytes()).hexdigest()
                )
            else:
                self.assertEqual(digest, contract["wallpaper_sha256"])
            for screenshot_path in rice["screenshots"]:
                screenshot = rice_dir / screenshot_path
                self.assertTrue(screenshot.is_file())
                self.assertFalse(screenshot.is_symlink())

        appearance = release_content.load_toml(
            root / "templates/macos-appearance/config.toml"
        )
        self.assertNotIn("target", appearance)
        self.assertEqual(
            appearance["native_target"]["macos"],
            {
                "backend": "appearance",
                "sync_light_dark": True,
                "sync_accent_color": True,
                "sync_highlight_color": False,
            },
        )

        terminal = release_content.load_toml(
            root / "templates/terminal-profile/config.toml"
        )
        self.assertNotIn("target", terminal)
        self.assertEqual(
            terminal["native_target"]["macos"],
            {"backend": "terminal_profile"},
        )

        manifest = release_content.manifest_data(
            root, "2.19700101.1", 2, "1970-01-01T00:00:00Z"
        )
        self.assertEqual(manifest["rices"], sorted([*expected, *PROVISIONAL_RICES]))
        self.assertIn("macos-appearance", manifest["configs"])
        self.assertIn("terminal-profile", manifest["configs"])


class DesktopToolTemplateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.bin_dir = self.root / "bin"
        self.state_dir = self.root / "state"
        self.home = self.root / "home"
        self.bin_dir.mkdir()
        self.state_dir.mkdir()
        self.home.mkdir()
        # The fake pgrep answers AeroSpace lookups from a pid file and keeps the
        # JankyBorders readiness contract for every other process name.
        self._write_executable(
            self.bin_dir / "pgrep",
            """#!/bin/sh
for last; do :; done
if [ "$last" = AeroSpace ]; then
  test -f "$FAKE_TOOL_STATE/aerospace-pid" || exit 1
  cat "$FAKE_TOOL_STATE/aerospace-pid"
  exit 0
fi
test -f "$FAKE_TOOL_STATE/ready"
""",
        )
        self._write_executable(
            self.bin_dir / "launchctl",
            "#!/bin/sh\ntest -f \"$FAKE_TOOL_STATE/service\" || exit 1\nprintf '\\t\"git.felix.borders\" = {\\n'\n",
        )

    def tearDown(self) -> None:
        daemon_pid = self.state_dir / "daemon-pid"
        if daemon_pid.is_file():
            try:
                pid = int(daemon_pid.read_text())
                os.kill(pid, 15)
                for _ in range(20):
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        break
                    time.sleep(0.01)
                else:
                    os.kill(pid, 9)
            except (ProcessLookupError, ValueError):
                pass
        self.temp.cleanup()

    def _write_executable(self, path: Path, content: str) -> None:
        path.write_text(content)
        path.chmod(0o755)

    def _environment(self, override: str, binary: Path) -> dict[str, str]:
        return {
            **os.environ,
            "HOME": str(self.home),
            "PATH": f"{self.bin_dir}:/usr/bin:/bin",
            "FAKE_TOOL_STATE": str(self.state_dir),
            "XDG_STATE_HOME": str(self.home / ".local/state"),
            # Never reach a real AeroSpace from tests; menu bar sync tests
            # override this with a fake.
            "RICEKIT_AEROSPACE_BIN": str(self.bin_dir / "missing-aerospace"),
            override: str(binary),
        }

    def _run(self, script: Path, environment: dict[str, str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["/bin/sh", str(script)],
            env=environment,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    def test_sketchybar_starter_only_sources_ricekit_files(self) -> None:
        manifest = release_content.load_toml(
            MODULE_PATH.parent.parent / "templates/sketchybar-colors/config.toml"
        )
        starter = manifest["setup"]["actions"][0]["content"]
        commands = [
            line
            for line in starter.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        # The bar lives in ricekit-bar.sh, which RiceKit rewrites on every
        # apply, so bar updates reach users without another setup step.
        self.assertEqual(
            commands,
            [
                'CONFIG_DIR="${CONFIG_DIR:-$HOME/.config/sketchybar}"',
                '. "$CONFIG_DIR/colors.sh"',
                '. "$CONFIG_DIR/ricekit-bar.sh"',
            ],
        )

    def test_sketchybar_item_label_color_is_readable_on_every_theme(self) -> None:
        root = MODULE_PATH.parent.parent
        colors = (root / "templates/sketchybar-colors/templates/colors.sh").read_text()
        self.assertIn('ITEM_BG_COLOR=$(hex "{{accent}}")', colors)
        self.assertIn('ITEM_LABEL_COLOR=$(hex "{{contrast(accent)}}")', colors)

        def luminance(hex_color: str) -> float:
            channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
            linear = [
                c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                for c in channels
            ]
            return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

        def ratio(a: float, b: float) -> float:
            lighter, darker = max(a, b), min(a, b)
            return (lighter + 0.05) / (darker + 0.05)

        theme_files = sorted((root / "themes").glob("*/theme.toml"))
        self.assertGreater(len(theme_files), 0)
        for theme_file in theme_files:
            theme = release_content.load_toml(theme_file)
            # RiceKit derives a missing accent from the ANSI colors; every
            # shipped theme pins it so this check sees the rendered value.
            accent = theme["colors"]["semantic"]["accent"]
            # Mirrors ricekit_color::contrast(): black above luminance 0.179,
            # otherwise white.
            accent_luminance = luminance(accent)
            text_luminance = 0.0 if accent_luminance > 0.179 else 1.0
            with self.subTest(theme=theme_file.parent.name, accent=accent):
                self.assertGreaterEqual(ratio(accent_luminance, text_luminance), 4.5)

    def test_sketchybar_bar_leaves_the_menu_bar_reachable(self) -> None:
        import re
        import tomllib

        root = MODULE_PATH.parent.parent
        starter = (root / "templates/sketchybar-colors/templates/ricekit-bar.sh").read_text()
        bar = starter.split("sb --bar \\\n", 1)[1].split("\n\n", 1)[0]
        # topmost=on raises the bar above the visible macOS menu bar and hides
        # app menus; topmost=off makes SketchyBar place it below the menu bar.
        self.assertIn("  topmost=off", bar)
        self.assertNotIn("topmost=on", starter)
        self.assertNotIn("topmost=window", starter)
        self.assertIn("  position=top", bar)
        self.assertNotIn("y_offset", starter)
        # Omarchy's bar: transparent and 26pt, with no bar padding: the end
        # items carry the 7.5pt edge margins, as Omarchy's icon slots do.
        self.assertIn("  color=0x00000000", bar)
        self.assertIn("  padding_left=0", bar)
        self.assertIn("  padding_right=0", bar)
        (height,) = re.findall(r"^  height=(\d+) \\$", bar, re.MULTILINE)
        self.assertEqual(height, "26")

        aerospace = release_content.load_toml(
            root / "templates/aerospace-colors/config.toml"
        )
        (aerospace_starter,) = [
            action["content"]
            for action in aerospace["setup"]["actions"]
            if action["type"] == "create_missing_default_config"
        ]
        gaps = tomllib.loads(aerospace_starter)["gaps"]
        # AeroSpace already excludes the menu bar, so the top gap is the bar
        # height plus the same gap used between windows.
        self.assertEqual(gaps["outer"]["top"], int(height) + gaps["inner"]["vertical"])

    BAR_PLACEHOLDERS = {
        "{{foreground}}": "#e0def4",
        "{{background}}": "#191724",
        "{{argb(background, 0.9)}}": "0xe6191724",
        "{{argb(background, 0.7)}}": "0xb3191724",
        "{{argb(foreground, 0.5)}}": "0x80e0def4",
        "{{argb(foreground, 1.0)}}": "0xffe0def4",
    }

    def _render_bar_templates(self) -> Path:
        """Render the bar templates the way RiceKit does, into a config dir."""
        import re

        source = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates"
        config_dir = self.home / ".config/sketchybar"
        config_dir.mkdir(parents=True, exist_ok=True)
        for path in sorted(source.glob("ricekit-bar*")):
            text = path.read_text()
            for placeholder, value in self.BAR_PLACEHOLDERS.items():
                text = text.replace(placeholder, value)
            self.assertNotIn("{{", text, path.name)
            self.assertIsNone(re.search(r"\{\{|\}\}", text), path.name)
            (config_dir / path.name).write_text(text)
        return config_dir

    def test_sketchybar_bar_templates_use_only_palette_expressions(self) -> None:
        import re

        source = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates"
        names = sorted(path.name for path in source.glob("ricekit-bar*"))
        self.assertEqual(
            names,
            [
                "ricekit-bar-backdrop.js",
                "ricekit-bar-icons.js",
                "ricekit-bar-plugin.sh",
                "ricekit-bar-recolor.sh",
                "ricekit-bar-theme.sh",
                "ricekit-bar.sh",
            ],
        )
        for name in names:
            text = (source / name).read_text()
            with self.subTest(template=name):
                # RiceKit renders every {{...}}; anything else would fail the
                # apply. The JavaScript helpers take colors as arguments.
                expressions = set(re.findall(r"\{\{[^}]*\}\}", text))
                self.assertLessEqual(expressions, set(self.BAR_PLACEHOLDERS))
                if name.endswith(".js"):
                    self.assertEqual(expressions, set())
                # Only the theme file may change with the theme: the layout's
                # checksum decides whether a theme switch can recolor in place.
                if name != "ricekit-bar-theme.sh":
                    self.assertEqual(expressions, set())
        self._render_bar_templates()

    def _fake_bar_tools(self, focused: str, occupied: list[str], layout: str) -> dict[str, str]:
        log = self.state_dir / "sketchybar.log"
        sketchybar = self.bin_dir / "fake-sketchybar"
        self._write_executable(
            sketchybar,
            '#!/bin/sh\nprintf \'%s\\n\' "$*" >> "$FAKE_TOOL_STATE/sketchybar.log"\n',
        )
        aerospace = self.bin_dir / "fake-aerospace"
        self._write_executable(
            aerospace,
            f"""#!/bin/sh
case "$*" in
  "list-workspaces --focused") echo {focused} ;;
  "list-workspaces --monitor all --empty no") printf '%s\\n' {" ".join(occupied)} ;;
  list-windows*) echo {layout} ;;
  *) printf '%s\\n' "$*" >> "$FAKE_TOOL_STATE/aerospace.log" ;;
esac
""",
        )
        log.touch()
        return {
            **os.environ,
            "HOME": str(self.home),
            "PATH": f"{self.bin_dir}:/usr/bin:/bin",
            "FAKE_TOOL_STATE": str(self.state_dir),
            "XDG_STATE_HOME": str(self.home / ".local/state"),
            "XDG_CACHE_HOME": str(self.home / ".cache"),
            "RICEKIT_SKETCHYBAR_BIN": str(sketchybar),
            "RICEKIT_AEROSPACE_BIN": str(aerospace),
        }

    def _run_plugin(self, environment: dict[str, str], **event: str) -> None:
        config_dir = self._render_bar_templates()
        result = subprocess.run(
            ["/bin/bash", str(config_dir / "ricekit-bar-plugin.sh")],
            env={**environment, "CONFIG_DIR": str(config_dir), **event},
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_sketchybar_workspaces_follow_omarchy_rules(self) -> None:
        environment = self._fake_bar_tools("3", ["1", "3", "7"], "h_accordion")

        self._run_plugin(environment, NAME="ricekit.spaces", SENDER="aerospace_workspace_change")

        sets = (self.state_dir / "sketchybar.log").read_text().split("--set ")
        styles = {part.split()[0]: part for part in sets[1:]}
        # The focused workspace shows its layout glyph instead of its number.
        self.assertIn("label.drawing=off", styles["ricekit.space.3"])
        self.assertIn("layout-accordion.png", styles["ricekit.space.3"])
        # Occupied ones at full opacity, empty 1-5 at half, empty 6-9 hidden.
        self.assertIn("label.color=0xffe0def4", styles["ricekit.space.1"])
        self.assertIn("label.color=0x80e0def4", styles["ricekit.space.2"])
        self.assertIn("drawing=on", styles["ricekit.space.5"])
        self.assertIn("drawing=off", styles["ricekit.space.6"])
        self.assertIn("label.color=0xffe0def4", styles["ricekit.space.7"])
        self.assertIn("drawing=off", styles["ricekit.space.9"])

    def test_sketchybar_workspace_scroll_moves_along_the_shown_row(self) -> None:
        cases = [
            ("3", "-1", "workspace 4"),
            ("5", "-3", "workspace 7"),  # 6 is empty and hidden
            ("7", "2", "workspace 5"),
            ("7", "-1", None),  # stops at the end
            ("1", "1", None),  # stops at the start
        ]
        for focused, delta, expected in cases:
            with self.subTest(focused=focused, delta=delta):
                stamp = self.home / ".local/state/ricekit/sketchybar-space-scroll"
                stamp.unlink(missing_ok=True)
                aerospace_log = self.state_dir / "aerospace.log"
                aerospace_log.unlink(missing_ok=True)
                environment = self._fake_bar_tools(focused, ["1", focused, "7"], "h_tiles")
                self._run_plugin(
                    environment,
                    NAME="ricekit.space.2",
                    SENDER="mouse.scrolled",
                    SCROLL_DELTA=delta,
                )
                moved = aerospace_log.read_text().strip() if aerospace_log.exists() else None
                self.assertEqual(moved, expected)

    def test_sketchybar_workspace_click_focuses_or_cycles_layout(self) -> None:
        environment = self._fake_bar_tools("3", ["3"], "h_tiles")
        self._run_plugin(environment, NAME="ricekit.space.2", SENDER="mouse.clicked", BUTTON="left")
        self._run_plugin(environment, NAME="ricekit.space.3", SENDER="mouse.clicked", BUTTON="left")
        self.assertEqual(
            (self.state_dir / "aerospace.log").read_text().splitlines(),
            ["workspace 2", "layout tiles accordion"],
        )

    def test_sketchybar_clock_right_click_toggles_the_alternate_format(self) -> None:
        import re

        environment = self._fake_bar_tools("1", ["1"], "h_tiles")
        log = self.state_dir / "sketchybar.log"

        self._run_plugin(environment, NAME="ricekit.clock", SENDER="routine")
        self._run_plugin(environment, NAME="ricekit.clock", SENDER="mouse.clicked", BUTTON="right")
        self._run_plugin(environment, NAME="ricekit.clock", SENDER="mouse.clicked", BUTTON="right")

        labels = re.findall(r"label=(.*)", log.read_text())
        # "Sunday 14:05", then "20 December W51 2026", then back.
        self.assertRegex(labels[0], r"^[A-Z][a-z]+day \d\d:\d\d$")
        self.assertRegex(labels[1], r"^\d{1,2} [A-Z][a-z]+ W\d\d \d{4}$")
        self.assertEqual(re.sub(r"\d", "0", labels[2]), re.sub(r"\d", "0", labels[0]))

    def test_sketchybar_bar_starter_requires_its_menu_item(self) -> None:
        fake = self.bin_dir / "sketchybar"
        self._write_executable(
            fake,
            """#!/bin/sh
case "${1:-}" in
  --query)
    printf '%s\n' "${2:-bar}" >> "$FAKE_TOOL_STATE/queries"
    test -f "$FAKE_TOOL_STATE/ready" || exit 1
    test "${2:-}" = "bar" || exit 1
    printf '{"name":"bar"}\n'
    ;;
  *)
    touch "$FAKE_TOOL_STATE/ready"
    printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
    exec sleep 30
    ;;
esac
""",
        )
        manifest = release_content.load_toml(
            MODULE_PATH.parent.parent / "templates/sketchybar-colors/config.toml"
        )
        config_dir = self.home / ".config/sketchybar"
        config_dir.mkdir(parents=True)
        (config_dir / "sketchybarrc").write_text(manifest["setup"]["actions"][0]["content"])
        script = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates/ricekit-start.sh"
        environment = self._environment("RICEKIT_SKETCHYBAR_BIN", fake)

        result = self._run(script, environment)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("did not become queryable", result.stderr)
        self.assertIn("ricekit.menu", (self.state_dir / "queries").read_text())

    def test_felixkratz_install_hints_trust_the_formula_first(self) -> None:
        import re

        root = MODULE_PATH.parent.parent
        install = re.compile(r"brew install FelixKratz/formulae/(sketchybar|borders)")
        checked = 0
        for path in sorted((root / "templates").glob("*/**/*")):
            if not path.is_file() or path.suffix not in {".toml", ".sh", ".md"}:
                continue
            lines = path.read_text().splitlines()
            for index, line in enumerate(lines):
                for match in install.finditer(line):
                    checked += 1
                    before = line[: match.start()]
                    previous = lines[index - 1] if index else ""
                    with self.subTest(path=str(path.relative_to(root)), line=index + 1):
                        # Homebrew 7 refuses untrusted formulae; older Homebrew
                        # has no `brew trust`, so its error is silenced.
                        trust = f"brew trust --formula felixkratz/formulae/{match.group(1)} 2>/dev/null"
                        self.assertTrue(
                            trust in before or previous.strip() == trust,
                            line,
                        )
        self.assertGreaterEqual(checked, 8)

    def test_sketchybar_starts_then_verifies_and_reloads(self) -> None:
        fake = self.bin_dir / "sketchybar"
        self._write_executable(
            fake,
            """#!/bin/sh
case "${1:-}" in
  --query)
    test -f "$FAKE_TOOL_STATE/ready" || exit 1
    printf '{"name":"%s"}\n' "${2:-bar}"
    ;;
  --reload)
    printf '%s\n' "${2:-}" > "$FAKE_TOOL_STATE/reload-path"
    touch "$FAKE_TOOL_STATE/reloaded"
    ;;
  *)
    touch "$FAKE_TOOL_STATE/ready"
    printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
    exec sleep 30
    ;;
esac
""",
        )
        script = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates/ricekit-start.sh"
        environment = self._environment("RICEKIT_SKETCHYBAR_BIN", fake)
        config_dir = self.home / ".config/sketchybar"
        config_dir.mkdir(parents=True)
        (config_dir / "sketchybarrc").write_text(
            '"$SKETCHYBAR_BIN" --add item ricekit.brand left\n'
        )

        started = self._run(script, environment)
        self.assertEqual(started.returncode, 0, started.stderr)
        self.assertTrue((self.state_dir / "ready").is_file())

        reloaded = self._run(script, environment)
        self.assertEqual(reloaded.returncode, 0, reloaded.stderr)
        self.assertTrue((self.state_dir / "reloaded").is_file())
        self.assertEqual(
            (self.state_dir / "reload-path").read_text().strip(),
            str(config_dir / "sketchybarrc"),
        )

    def test_sketchybar_custom_config_requires_only_a_responsive_bar(self) -> None:
        fake = self.bin_dir / "sketchybar"
        self._write_executable(
            fake,
            """#!/bin/sh
case "${1:-}" in
  --query)
    printf '%s\n' "${2:-bar}" >> "$FAKE_TOOL_STATE/queries"
    test "${2:-}" = "bar" || exit 1
    test -f "$FAKE_TOOL_STATE/ready" || exit 1
    printf '{"name":"bar"}\n'
    ;;
  *)
    touch "$FAKE_TOOL_STATE/ready"
    printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
    exec sleep 30
    ;;
esac
""",
        )
        config_dir = self.home / ".config/sketchybar"
        config_dir.mkdir(parents=True)
        (config_dir / "sketchybarrc").write_text("#!/usr/bin/env lua\n")
        script = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates/ricekit-start.sh"
        environment = self._environment("RICEKIT_SKETCHYBAR_BIN", fake)

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("ricekit.brand", (self.state_dir / "queries").read_text())

    def test_sketchybar_running_custom_config_keeps_its_current_reload_path(self) -> None:
        fake = self.bin_dir / "sketchybar"
        self._write_executable(
            fake,
            """#!/bin/sh
case "${1:-}" in
  --query)
    test "${2:-}" = "bar" || exit 1
    printf '{"name":"bar"}\n'
    ;;
  --reload) printf '%s\n' "${2:-}" > "$FAKE_TOOL_STATE/reload-path" ;;
  *) exit 1 ;;
esac
""",
        )
        (self.state_dir / "ready").touch()
        config_dir = self.home / ".config/sketchybar"
        config_dir.mkdir(parents=True)
        (config_dir / "sketchybarrc").write_text("#!/usr/bin/env lua\n")
        script = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates/ricekit-start.sh"
        environment = self._environment("RICEKIT_SKETCHYBAR_BIN", fake)

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.state_dir / "reload-path").read_text(), "\n")

    def test_sketchybar_starter_requires_its_brand_item(self) -> None:
        fake = self.bin_dir / "sketchybar"
        self._write_executable(
            fake,
            """#!/bin/sh
case "${1:-}" in
  --query)
    test -f "$FAKE_TOOL_STATE/ready" || exit 1
    test "${2:-}" = "bar" || exit 0
    printf '{"name":"bar"}\n'
    ;;
  *)
    touch "$FAKE_TOOL_STATE/ready"
    printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
    exec sleep 30
    ;;
esac
""",
        )
        config_dir = self.home / ".config/sketchybar"
        config_dir.mkdir(parents=True)
        (config_dir / "sketchybarrc").write_text(
            '"$SKETCHYBAR_BIN" --add item ricekit.brand left\n'
        )
        script = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates/ricekit-start.sh"
        environment = self._environment("RICEKIT_SKETCHYBAR_BIN", fake)

        result = self._run(script, environment)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("did not become queryable", result.stderr)

    def test_sketchybar_does_not_accept_an_empty_successful_query(self) -> None:
        fake = self.bin_dir / "sketchybar"
        self._write_executable(
            fake,
            """#!/bin/sh
case "${1:-}" in
  --query|--reload) exit 0 ;;
  *) touch "$FAKE_TOOL_STATE/started"; touch "$FAKE_TOOL_STATE/ready" ;;
esac
""",
        )
        script = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates/ricekit-start.sh"
        environment = self._environment("RICEKIT_SKETCHYBAR_BIN", fake)

        result = self._run(script, environment)

        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.state_dir / "started").is_file())
        self.assertIn("exited before its bar became queryable", result.stderr)

    def test_sketchybar_bounds_a_hung_query(self) -> None:
        fake = self.bin_dir / "sketchybar"
        self._write_executable(
            fake,
            """#!/bin/sh
if [ "${1:-}" = "--query" ]; then
  exec sleep 30
fi
  touch "$FAKE_TOOL_STATE/ready"
  printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
  exec sleep 30
""",
        )
        script = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates/ricekit-start.sh"
        environment = self._environment("RICEKIT_SKETCHYBAR_BIN", fake)

        result = self._run(script, environment)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("did not become queryable", result.stderr)

    def test_sketchybar_rejects_an_unavailable_explicit_binary(self) -> None:
        script = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates/ricekit-start.sh"
        environment = self._environment(
            "RICEKIT_SKETCHYBAR_BIN", self.bin_dir / "missing-sketchybar"
        )

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 127)
        self.assertIn("SketchyBar is unavailable", result.stderr)

    RECOLOR_FAKE_SKETCHYBAR = """#!/bin/sh
printf '%s\\n' "$*" >> "$FAKE_TOOL_STATE/sketchybar.log"
case "${1:-}" in
  --query)
    if [ "${2:-}" = ricekit.layout ]; then
      test -f "$FAKE_TOOL_STATE/layout" || exit 1
      printf '{"name":"ricekit.layout","label":{"value":"%s"}}\\n' "$(cat "$FAKE_TOOL_STATE/layout")"
    else
      printf '{"name":"%s"}\\n' "${2:-bar}"
    fi
    ;;
  --reload) touch "$FAKE_TOOL_STATE/reloaded" ;;
  *) test -f "$FAKE_TOOL_STATE/fail-set" && exit 1; exit 0 ;;
esac
"""

    def _running_ricekit_bar(self, starter_extra: str = "") -> dict[str, str]:
        """A running bar built from the rendered ricekit-bar.sh by the starter."""
        fake = self.bin_dir / "sketchybar"
        self._write_executable(fake, self.RECOLOR_FAKE_SKETCHYBAR)
        (self.state_dir / "ready").touch()
        config_dir = self._render_bar_templates()
        manifest = release_content.load_toml(
            MODULE_PATH.parent.parent / "templates/sketchybar-colors/config.toml"
        )
        (config_dir / "sketchybarrc").write_text(
            manifest["setup"]["actions"][0]["content"] + starter_extra
        )
        crc, size = subprocess.run(
            ["cksum"],
            stdin=(config_dir / "ricekit-bar.sh").open("rb"),
            capture_output=True,
            text=True,
            check=True,
        ).stdout.split()
        (self.state_dir / "layout").write_text(f"ricekit-layout-{crc}-{size}")
        # Icons for these colors are already cached, so no osascript runs.
        icons = self.home / ".cache/ricekit/sketchybar-icons/v2-e0def4191724"
        icons.mkdir(parents=True)
        (icons / ".complete").touch()
        return self._environment("RICEKIT_SKETCHYBAR_BIN", fake)

    def _run_start(self, environment: dict[str, str]) -> subprocess.CompletedProcess[str]:
        script = MODULE_PATH.parent.parent / "templates/sketchybar-colors/templates/ricekit-start.sh"
        return self._run(script, environment)

    def test_sketchybar_theme_switch_recolors_the_running_bar_in_place(self) -> None:
        environment = self._running_ricekit_bar()

        result = self._run_start(environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.state_dir / "reloaded").exists())
        (recolor,) = [
            line
            for line in (self.state_dir / "sketchybar.log").read_text().splitlines()
            if line.startswith("--default")
        ]
        self.assertIn("--set ricekit.menu label.color=0xffe0def4 label.shadow.color=0xe6191724", recolor)
        self.assertIn("--set ricekit.space.9 label.shadow.color=0xe6191724", recolor)
        self.assertIn("--set ricekit.right.backdrop background.color=0xb3191724", recolor)
        # The plugin redraws icons and workspace highlighting with the theme.
        self.assertTrue(recolor.endswith(" --update"), recolor)

    def test_sketchybar_reloads_a_bar_built_from_another_layout(self) -> None:
        environment = self._running_ricekit_bar()
        (self.state_dir / "layout").write_text("ricekit-layout-1-2")

        result = self._run_start(environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.state_dir / "reloaded").is_file())
        self.assertNotIn("--default", (self.state_dir / "sketchybar.log").read_text())

    def test_sketchybar_reloads_a_starter_with_items_of_its_own(self) -> None:
        # Items of the user's own may use colors.sh: only a reload recolors them.
        environment = self._running_ricekit_bar(
            '"$SKETCHYBAR_BIN" --add item mine right --set mine label.color="$LABEL_COLOR"\n'
        )

        result = self._run_start(environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.state_dir / "reloaded").is_file())

    def test_sketchybar_reloads_when_the_recolor_fails(self) -> None:
        environment = self._running_ricekit_bar()
        (self.state_dir / "fail-set").touch()

        result = self._run_start(environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--default", (self.state_dir / "sketchybar.log").read_text())
        self.assertTrue((self.state_dir / "reloaded").is_file())

    def test_jankyborders_starts_then_updates_without_killing(self) -> None:
        fake = self.bin_dir / "borders"
        self._write_executable(
            fake,
            """#!/bin/sh
if [ ! -f "$FAKE_TOOL_STATE/ready" ]; then
  touch "$FAKE_TOOL_STATE/ready"
  touch "$FAKE_TOOL_STATE/service"
  printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
  exec sleep 30
fi
touch "$FAKE_TOOL_STATE/invoked"
""",
        )
        script = MODULE_PATH.parent.parent / "templates/jankyborders-colors/templates/borders.sh"
        environment = self._environment("RICEKIT_BORDERS_BIN", fake)

        started = self._run(script, environment)
        self.assertEqual(started.returncode, 0, started.stderr)
        self.assertTrue((self.state_dir / "ready").is_file())

        updated = self._run(script, environment)
        self.assertEqual(updated.returncode, 0, updated.stderr)
        self.assertTrue((self.state_dir / "invoked").is_file())
        self.assertNotIn("pkill", script.read_text())

    def test_jankyborders_rejects_a_process_without_a_responsive_server(self) -> None:
        fake = self.bin_dir / "borders"
        self._write_executable(
            fake,
            """#!/bin/sh
touch "$FAKE_TOOL_STATE/ready"
printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
exec sleep 30
""",
        )
        script = MODULE_PATH.parent.parent / "templates/jankyborders-colors/templates/borders.sh"
        environment = self._environment("RICEKIT_BORDERS_BIN", fake)

        result = self._run(script, environment)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("did not register its update endpoint", result.stderr)

    def test_jankyborders_waits_for_delayed_endpoint_registration(self) -> None:
        fake = self.bin_dir / "borders"
        self._write_executable(
            fake,
            """#!/bin/sh
if [ ! -f "$FAKE_TOOL_STATE/ready" ]; then
  touch "$FAKE_TOOL_STATE/ready"
  printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
  (sleep 0.6; touch "$FAKE_TOOL_STATE/service") &
  exec sleep 30
fi
touch "$FAKE_TOOL_STATE/invoked"
""",
        )
        script = MODULE_PATH.parent.parent / "templates/jankyborders-colors/templates/borders.sh"
        environment = self._environment("RICEKIT_BORDERS_BIN", fake)

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.state_dir / "invoked").is_file())

    def test_jankyborders_bounds_a_hung_update_after_endpoint_registration(self) -> None:
        fake = self.bin_dir / "borders"
        self._write_executable(
            fake,
            """#!/bin/sh
if [ ! -f "$FAKE_TOOL_STATE/ready" ]; then
  touch "$FAKE_TOOL_STATE/ready"
  touch "$FAKE_TOOL_STATE/service"
  printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
  exec sleep 30
fi
exec sleep 30
""",
        )
        script = MODULE_PATH.parent.parent / "templates/jankyborders-colors/templates/borders.sh"
        environment = self._environment("RICEKIT_BORDERS_BIN", fake)

        started_at = time.monotonic()
        result = self._run(script, environment)
        elapsed = time.monotonic() - started_at

        self.assertNotEqual(result.returncode, 0)
        self.assertLess(elapsed, 5)
        self.assertIn("did not accept the color update", result.stderr)

    def test_jankyborders_rejects_an_unavailable_explicit_binary(self) -> None:
        script = MODULE_PATH.parent.parent / "templates/jankyborders-colors/templates/borders.sh"
        environment = self._environment(
            "RICEKIT_BORDERS_BIN", self.bin_dir / "missing-borders"
        )

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 127)
        self.assertIn("JankyBorders is unavailable", result.stderr)

    def test_aerospace_borders_starts_then_updates_without_killing(self) -> None:
        fake = self.bin_dir / "borders"
        self._write_executable(
            fake,
            """#!/bin/sh
if [ ! -f "$FAKE_TOOL_STATE/ready" ]; then
  touch "$FAKE_TOOL_STATE/ready"
  touch "$FAKE_TOOL_STATE/service"
  printf '%s\n' "$$" > "$FAKE_TOOL_STATE/daemon-pid"
  exec sleep 30
fi
touch "$FAKE_TOOL_STATE/invoked"
""",
        )
        script = MODULE_PATH.parent.parent / "templates/aerospace-colors/templates/ricekit-borders.sh"
        environment = self._environment("RICEKIT_BORDERS_BIN", fake)

        started = self._run(script, environment)
        self.assertEqual(started.returncode, 0, started.stderr)
        self.assertTrue((self.state_dir / "ready").is_file())

        # A second run (or jankyborders-colors in the same Rice) live-updates
        # the running instance rather than restarting it.
        updated = self._run(script, environment)
        self.assertEqual(updated.returncode, 0, updated.stderr)
        self.assertTrue((self.state_dir / "invoked").is_file())
        self.assertNotIn("pkill", script.read_text())

    def test_aerospace_borders_are_optional(self) -> None:
        script = MODULE_PATH.parent.parent / "templates/aerospace-colors/templates/ricekit-borders.sh"
        environment = self._environment(
            "RICEKIT_BORDERS_BIN", self.bin_dir / "missing-borders"
        )

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("JankyBorders is not installed", result.stdout)

    def _fake_menu_bar_desktop(self, *, hidden: bool, aerospace_pid: str | None) -> dict[str, str]:
        """Fakes AeroSpace, its CLI, and the macOS tools the menu bar sync uses."""
        if hidden:
            (self.state_dir / "hide-menu-bar").write_text("1\n")
        if aerospace_pid is not None:
            (self.state_dir / "aerospace-pid").write_text(f"{aerospace_pid}\n")
        self._write_executable(
            self.bin_dir / "defaults",
            """#!/bin/sh
[ "$1 $2 $3" = "read -g _HIHideMenuBar" ] || exit 1
test -f "$FAKE_TOOL_STATE/hide-menu-bar" || exit 1
cat "$FAKE_TOOL_STATE/hide-menu-bar"
""",
        )
        self._write_executable(
            self.bin_dir / "osascript",
            """#!/bin/sh
printf 'osascript %s\\n' "$*" >> "$FAKE_TOOL_STATE/log"
rm -f "$FAKE_TOOL_STATE/aerospace-pid"
""",
        )
        self._write_executable(
            self.bin_dir / "open",
            """#!/bin/sh
printf 'open %s\\n' "$*" >> "$FAKE_TOOL_STATE/log"
echo 2222 > "$FAKE_TOOL_STATE/aerospace-pid"
""",
        )
        aerospace = self.bin_dir / "aerospace"
        self._write_executable(
            aerospace,
            """#!/bin/sh
case "$1" in
  list-windows) printf '101 1\\n202 2\\n303 2\\n' ;;
  list-workspaces) echo 2 ;;
  *) printf 'aerospace %s\\n' "$*" >> "$FAKE_TOOL_STATE/log" ;;
esac
""",
        )
        environment = self._environment(
            "RICEKIT_BORDERS_BIN", self.bin_dir / "missing-borders"
        )
        environment["RICEKIT_AEROSPACE_BIN"] = str(aerospace)
        return environment

    def _menu_bar_stamp(self) -> Path:
        return self.home / ".local/state/ricekit/aerospace-menu-bar"

    def _tool_log(self) -> str:
        log = self.state_dir / "log"
        return log.read_text() if log.is_file() else ""

    def test_menu_bar_sync_relaunches_aerospace_and_keeps_workspaces(self) -> None:
        script = MODULE_PATH.parent.parent / "templates/aerospace-colors/templates/ricekit-borders.sh"
        environment = self._fake_menu_bar_desktop(hidden=True, aerospace_pid="1111")
        stamp = self._menu_bar_stamp()
        stamp.parent.mkdir(parents=True)
        # AeroSpace 1111 launched while the menu bar was visible.
        stamp.write_text("1111 visible\n")

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        log = self._tool_log()
        self.assertIn('osascript -e quit app "AeroSpace"', log)
        self.assertIn("open -g -a AeroSpace", log)
        self.assertIn("aerospace move-node-to-workspace --window-id 101 1", log)
        self.assertIn("aerospace move-node-to-workspace --window-id 202 2", log)
        self.assertIn("aerospace move-node-to-workspace --window-id 303 2", log)
        self.assertTrue(log.rstrip().endswith("aerospace workspace 2"), log)
        self.assertEqual(stamp.read_text(), "2222 hidden\n")

    def test_menu_bar_sync_is_a_no_op_when_aerospace_matches(self) -> None:
        script = MODULE_PATH.parent.parent / "templates/aerospace-colors/templates/ricekit-borders.sh"
        environment = self._fake_menu_bar_desktop(hidden=True, aerospace_pid="1111")
        stamp = self._menu_bar_stamp()
        stamp.parent.mkdir(parents=True)
        stamp.write_text("1111 hidden\n")

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self._tool_log(), "")
        self.assertEqual(stamp.read_text(), "1111 hidden\n")

    def test_menu_bar_sync_relaunches_when_the_menu_bar_returns(self) -> None:
        script = MODULE_PATH.parent.parent / "templates/aerospace-colors/templates/ricekit-borders.sh"
        environment = self._fake_menu_bar_desktop(hidden=False, aerospace_pid="1111")
        stamp = self._menu_bar_stamp()
        stamp.parent.mkdir(parents=True)
        stamp.write_text("1111 hidden\n")

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("open -g -a AeroSpace", self._tool_log())
        self.assertEqual(stamp.read_text(), "2222 visible\n")

    def test_menu_bar_sync_records_an_unknown_aerospace_with_a_visible_menu_bar(self) -> None:
        script = MODULE_PATH.parent.parent / "templates/aerospace-colors/templates/ricekit-borders.sh"
        environment = self._fake_menu_bar_desktop(hidden=False, aerospace_pid="1111")

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self._tool_log(), "")
        self.assertEqual(self._menu_bar_stamp().read_text(), "1111 visible\n")

    def test_menu_bar_sync_skips_when_aerospace_is_not_running(self) -> None:
        script = MODULE_PATH.parent.parent / "templates/aerospace-colors/templates/ricekit-borders.sh"
        environment = self._fake_menu_bar_desktop(hidden=True, aerospace_pid=None)

        result = self._run(script, environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self._tool_log(), "")
        self.assertFalse(self._menu_bar_stamp().exists())

if __name__ == "__main__":
    unittest.main()
