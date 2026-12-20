import importlib.util
import posixpath
from types import SimpleNamespace
from unittest.mock import patch
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("installer", Path(__file__).resolve().parents[1] / "windows_install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallTests(unittest.TestCase):
    def test_round_trip(self):
        old = r"%SystemRoot%;C:\Other;;C:\Tools"
        folder = r"C:\Program Files\AgentRuntime-1.2.0"
        new = installer.edit_path(old, folder)
        self.assertEqual(new, old + ";" + folder)
        self.assertEqual(installer.edit_path(new, folder), new)
        self.assertEqual(installer.edit_path(new, folder, True), old)
        self.assertEqual(installer.edit_path("", folder), folder)

    def test_upgrade_rollback(self):
        old = r"C:\Other;C:\Program Files\AgentRuntime-1.1.0;C:\Tools"
        folder = r"C:\Program Files\AgentRuntime-1.2.0"
        new = installer.edit_path(old, folder)
        self.assertEqual(new.split(";")[1],folder)
        self.assertEqual(installer.edit_path(new,folder,True),old)

    def test_windows_path_on_posix_host(self):
        old = r'C:\Other\AgentRuntime-1.0.0;"c:/PROGRAM FILES/AgentRuntime-1.1.0";;C:\Tools'
        folder = r"C:\Program Files\AgentRuntime-1.2.0"
        with patch.object(installer, "os", SimpleNamespace(path=posixpath)):
            new = installer.edit_path(old, folder)
            self.assertEqual(new, old.replace(';"', ';' + folder + ';"'))
            self.assertEqual(installer.edit_path(new, folder.lower()), new)
            self.assertEqual(installer.edit_path(new, folder, True), old)

    def test_version(self):
        self.assertEqual(installer.VERSION, "1.2.0")
