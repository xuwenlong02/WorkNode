"""No Qt or shell launches: profile identity, discovery, WSL bounds and config."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.terminal import profiles as mod


class TerminalProfilesTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.environment = {
            "PATH": "merged machine and user path", "WINDIR": str(self.root / "Windows"),
            "PROGRAMFILES": str(self.root / "Program Files"),
            "PROGRAMDATA": str(self.root / "ProgramData"),
            "USERPROFILE": str(self.root / "用户"),
            "LOCALAPPDATA": str(self.root / "用户" / "AppData" / "Local"),
            "HOMEDRIVE": str(self.root),
        }
        self.which = {}

    def file(self, relative):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        return str(path)

    def discover(self, custom=None, *, distros=(), default=None):
        def which(name, path=None):
            self.assertEqual(path, self.environment["PATH"])
            return self.which.get(name)
        with patch.object(mod, "_WINDOWS", True), \
                patch.object(mod, "build_environment", return_value=dict(self.environment)), \
                patch.object(mod.shutil, "which", side_effect=which), \
                patch.object(mod, "_registry_git_roots", return_value=[]), \
                patch.object(mod, "_wsl_distributions", return_value=list(distros)), \
                patch.object(mod, "_default_wsl_distribution", return_value=default):
            return mod.discover_profiles(custom)

    def test_default_environments_are_independent(self):
        a = mod.TerminalProfile("a", "A", "a")
        b = mod.TerminalProfile("b", "B", "b")
        a.env["A"] = "1"
        self.assertEqual(b.env, {})

    def test_pwsh_never_matches_windows_powershell_or_arbitrary_alias(self):
        p = mod.TerminalProfile("powerShell", "Windows PS", r"C:\Windows\powershell.exe", aliases=("ps", "pwsh"))
        self.assertTrue(p.matches("POWERSHELL"))
        self.assertTrue(p.matches("ps"))
        self.assertFalse(p.matches("pwsh"))
        p = mod.TerminalProfile("pwsh", "PowerShell 7", r"D:\Tools\pwsh.exe", aliases=("pwsh.exe",))
        self.assertTrue(p.matches(" PWSH "))
        self.assertTrue(p.matches("pwsh.exe"))
        self.assertFalse(p.matches(None))

    def test_custom_profile_round_trip_preserves_arguments_and_env_removal(self):
        program = self.file("my tools/custom shell.exe")
        value = {"name": "自定义", "path": program, "args": ["--init", "a b;$()"],
                 "env": {"REMOVE_ME": None, "TEXT": " 中文 "}, "aliases": ["mine"]}
        with patch.object(mod.subprocess, "run", side_effect=AssertionError("must not execute")):
            profile = mod.profile_from_dict(value, environment=self.environment)
        self.assertEqual(profile.args, ("--init", "a b;$()"))
        self.assertEqual(profile.env, value["env"])
        self.assertTrue(profile.matches("mine"))
        payload = json.loads(json.dumps(mod.profile_to_dict(profile)))
        self.assertEqual(mod.profile_from_dict(payload, environment=self.environment), profile)

    def test_custom_expands_environment_without_using_stale_process_environment(self):
        program = self.file("用户/shell.exe")
        for value in ("%USERPROFILE%/shell.exe", "${env:USERPROFILE}/shell.exe", "~/shell.exe"):
            p = mod.profile_from_dict({"path": value}, environment=self.environment)
            self.assertEqual(Path(p.program), Path(program))

    def test_windows_environment_keys_are_case_insensitive_in_public_parsers(self):
        program = self.file("用户/shell.exe")
        environment = {"Path": "merged-path", "UserProfile": self.environment["USERPROFILE"]}
        with patch.object(mod, "_WINDOWS", True), \
                patch.object(mod.shutil, "which", return_value=program) as which:
            p = mod.profile_from_dict({"path": "shell.exe"}, environment=environment)
        self.assertEqual(p.program, program)
        self.assertEqual(which.call_args.kwargs["path"], "merged-path")

    def test_custom_environment_path_is_used_for_resolution(self):
        program = self.file("用户/shell.exe")
        with patch.object(mod.shutil, "which", return_value=program) as which:
            mod.profile_from_dict({"path": "shell.exe", "env": {"Path": "custom-path"}}, environment={"PATH": "old-path"})
        self.assertEqual(which.call_args.kwargs["path"], "custom-path")

    def test_invalid_configuration_is_rejected_without_executing(self):
        program = self.file("cmd.exe")
        for update in ({"args": "-x"}, {"aliases": "alias"}, {"env": {"A": 2}},
                       {"env": {"A=B": "x"}}, {"family": []}, {"family": "unknown"},
                       {"key": ""}, {"name": ""}, {"source": None}, {"args": ["a\0b"]}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                mod.profile_from_dict({"path": program, **update}, environment=self.environment)
        with self.assertRaises(ValueError):
            mod.profile_from_dict({"path": str(self.root / "missing.exe")}, environment=self.environment)

    def test_empty_machine_has_no_fake_unavailable_profiles(self):
        self.assertEqual(self.discover(), [])

    def test_windows_powershell_and_cmd_known_paths_without_path(self):
        self.file("Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
        self.file("Windows/System32/cmd.exe")
        found = self.discover()
        self.assertEqual({p.key for p in found}, {"powerShell", "cmd"})
        self.assertTrue(next(p for p in found if p.key == "powerShell").matches("ps"))

    def test_ps7_and_ps51_are_independent_and_path_duplicates_merge(self):
        ps7 = self.file("Program Files/PowerShell/7/pwsh.exe")
        self.file("Program Files/PowerShell/8-preview/pwsh.exe")
        self.file("Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
        self.which["pwsh.exe"] = ps7
        found = self.discover()
        self.assertEqual(len(found), 3)
        self.assertEqual(sum(p.program == ps7 for p in found), 1)
        self.assertEqual(sum(p.matches("pwsh") for p in found), 1)
        self.assertTrue(next(p for p in found if p.matches("ps")).program.endswith("powershell.exe"))

    def test_highest_stable_powershell_without_path_gets_pwsh_alias(self):
        self.file("Program Files/PowerShell/6/pwsh.exe")
        chosen = self.file("Program Files/PowerShell/7/pwsh.exe")
        self.file("Program Files/PowerShell/8-preview/pwsh.exe")
        found = self.discover()
        self.assertEqual(next(p.program for p in found if p.matches("pwsh")), chosen)

    def test_git_bash_does_not_use_system32_wsl_launcher(self):
        shim = self.file("Windows/System32/bash.exe")
        real = self.file("ProgramData/Git/bin/bash.exe")
        self.file("ProgramData/Git/usr/bin/bash.exe")
        git = self.file("ProgramData/Git/cmd/git.exe")
        self.which.update({"git.exe": git, "bash.exe": shim})
        found = self.discover()
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].key, "gitbash")
        self.assertEqual(found[0].program, real)
        self.assertEqual(found[0].args, ("--login", "-i"))
        self.assertTrue(found[0].matches("bash"))

    def test_system32_bash_alone_is_not_a_git_installation(self):
        self.which["bash.exe"] = self.file("Windows/System32/bash.exe")
        self.assertEqual(self.discover(), [])

    def test_git_usr_bin_on_path_still_prefers_installation_bin_wrapper(self):
        self.which["git.exe"] = self.file("custom/Git/usr/bin/git.exe")
        self.which["bash.exe"] = self.file("custom/Git/usr/bin/bash.exe")
        wrapper = self.file("custom/Git/bin/bash.exe")
        found = self.discover()
        self.assertEqual([p.program for p in found], [wrapper])

    def test_public_git_lookup_never_enumerates_wsl_or_runs_any_process(self):
        shim = self.file("Windows/System32/bash.exe")
        real = self.file("ProgramData/Git/bin/bash.exe")
        with patch.object(mod.shutil, "which", return_value=shim), \
                patch.object(mod, "_registry_git_roots", return_value=[]), \
                patch.object(mod.subprocess, "run", side_effect=AssertionError("no subprocess")):
            self.assertEqual(mod.find_git_bash(self.environment), real)

    def test_public_git_lookup_missing_is_none_not_legacy_wsl_bash(self):
        shim = self.file("Windows/System32/bash.exe")
        with patch.object(mod.shutil, "which", return_value=shim), \
                patch.object(mod, "_registry_git_roots", return_value=[]), \
                patch.object(mod.subprocess, "run", side_effect=AssertionError("no subprocess")):
            self.assertIsNone(mod.find_git_bash(self.environment))

    def test_two_git_installations_remain_distinct_but_wrappers_deduplicate(self):
        self.file("ProgramData/Git/bin/bash.exe")
        self.file("ProgramData/Git/usr/bin/bash.exe")
        self.file("Program Files/Git/bin/bash.exe")
        found = self.discover()
        self.assertEqual(len(found), 2)
        self.assertEqual(len({p.key for p in found}), 2)
        self.assertEqual(sum(p.matches("bash") for p in found), 1)

    def test_git_registry_path_is_used_without_path_or_common_install(self):
        root = self.root / "custom install" / "Git"
        program = self.file("custom install/Git/bin/bash.exe")
        with patch.object(mod, "_registry_git_roots", return_value=[root]), \
                patch.object(mod.shutil, "which", return_value=None):
            found = list(mod._git_bash(self.environment))
        self.assertEqual([p.program for p in found], [program])

    def test_wsl_profiles_keep_distributions_and_default_binding(self):
        self.which["wsl.exe"] = self.file("Windows/System32/wsl.exe")
        found = self.discover(distros=["Ubuntu-24.04", "Debian"], default="debian")
        self.assertEqual(len(found), 2)
        self.assertEqual(next(p.args for p in found if p.matches("wsl")), ("-d", "Debian"))
        other = next(p for p in found if p.key != "wsl")
        again = self.discover(distros=["Debian", "Ubuntu-24.04"], default="Debian")
        self.assertIn(other.key, {p.key for p in again})

    def test_wsl_default_is_not_guessed_from_list_order(self):
        self.which["wsl.exe"] = self.file("Windows/System32/wsl.exe")
        found = self.discover(distros=["Ubuntu", "Debian"])
        self.assertEqual(len(found), 3)
        self.assertEqual(next(p.args for p in found if p.key == "wsl"), ())
        single = self.discover(distros=["Ubuntu"])
        self.assertEqual(len(single), 1)
        self.assertEqual(single[0].key, "wsl")

    def test_wsl_list_is_hidden_bounded_and_never_launches_a_distribution(self):
        result = subprocess.CompletedProcess([], 0, "Ubuntu-24.04\r\nubuntu-24.04\r\nDebian\r\n".encode("utf-16le"), b"")
        with patch.object(mod.subprocess, "run", return_value=result) as run:
            found = mod._wsl_distributions("wsl.exe", self.environment)
        self.assertEqual([s.casefold() for s in found], ["ubuntu-24.04", "debian"])
        argv = run.call_args.args[0]
        self.assertEqual(argv, ["wsl.exe", "--list", "--quiet"])
        options = run.call_args.kwargs
        self.assertEqual(options["timeout"], 1.5)
        self.assertEqual(options["env"]["WSL_UTF8"], "0")
        self.assertEqual(options["creationflags"], getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def test_wsl_failure_or_no_distributions_does_not_advertise_unusable_launcher(self):
        for outcome in (subprocess.TimeoutExpired("wsl", 1.5), OSError("missing")):
            with patch.object(mod.subprocess, "run", side_effect=outcome):
                self.assertEqual(mod._wsl_distributions("wsl.exe", {}), [])
        result = subprocess.CompletedProcess([], 1, b"error stdout", b"error stderr")
        with patch.object(mod.subprocess, "run", return_value=result):
            self.assertEqual(mod._wsl_distributions("wsl.exe", {}), [])
        self.which["wsl.exe"] = self.file("Windows/System32/wsl.exe")
        found = self.discover()
        self.assertEqual(found, [])

    def test_custom_duplicate_replaces_label_preserving_legacy_aliases(self):
        real = self.file("ProgramData/Git/bin/bash.exe")
        found = self.discover([{"key": "my-git", "name": "我的 Git", "path": real, "args": ["--login", "-i"]}])
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].key, "my-git")
        self.assertTrue(found[0].matches("gitbash"))
        self.assertTrue(found[0].matches("bash"))

    def test_custom_variants_do_not_merge_distinct_argv_or_env(self):
        real = self.file("shell.exe")
        found = self.discover([{"path": real, "args": ["-a"]}, {"path": real, "args": ["-b"]},
                               {"path": real, "args": ["-a"], "env": {"A": "1"}},
                               {"path": real, "args": ["-a"], "env": {"A": None}}])
        self.assertEqual(len(found), 4)
        self.assertEqual(len({p.key for p in found}), 4)

    def test_windows_duplicate_environment_key_case_uses_last_value_for_identity(self):
        real = self.file("shell.exe")
        found = self.discover([{"path": real, "env": {"Name": "first", "NAME": None}},
                               {"path": real, "env": {"name": None}}])
        self.assertEqual(len(found), 1)

    def test_invalid_custom_entries_do_not_break_discovery(self):
        good = self.file("my shell.exe")
        found = self.discover([None, {"path": "missing.exe"}, {"path": good, "args": "--bad"}, {"path": good}])
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].program, good)

    def test_same_custom_key_intentionally_replaces_builtin(self):
        self.file("Windows/System32/cmd.exe")
        real = self.file("new cmd.exe")
        found = self.discover([{"key": "cmd", "path": real, "name": "Configured cmd"}])
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].program, real)


if __name__ == "__main__":
    unittest.main()
