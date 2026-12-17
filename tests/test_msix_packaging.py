"""MSIX metadata and logos can be checked without SDK tools or a private key."""
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from xml.etree import ElementTree

from PIL import Image

from tools.packaging.build import ROOT, default_exe_report, mobile_version, release_settings
from tools.packaging.msix import package_version, write_manifest


class MsixPackagingTests(unittest.TestCase):
    def test_windows_installers_follow_the_android_version_name(self):
        line = next(s for s in (ROOT/'mobile/pubspec.yaml').read_text(encoding='utf-8').splitlines()
                    if s.startswith('version:'))
        version = line.split()[1].split('+')[0]
        for app, product in [('worknode', 'WorkNode'), ('mirror', 'WorkNodeMirror')]:
            args = SimpleNamespace(app=app, format='exe', version=None, index_url=None)
            self.assertEqual(release_settings(args)['version'], version)
            self.assertEqual(default_exe_report(product).name, f'{product}-Setup-{version}-windows-x64.exe.json')

    def test_store_version_and_product_are_checked_before_packaging(self):
        self.assertEqual(package_version('1.2.3', store=True), '1.2.3.0')
        self.assertEqual(package_version('0.4.1', store=True), '0.4.1.0')
        with self.assertRaises(ValueError):
            package_version('1.2.3.4', store=True)
        for app, fmt in [('mirror', 'msix'), ('worknode', 'exe')]:
            args = SimpleNamespace(app=app, format=fmt, store=True, version=None)
            with self.assertRaisesRegex(ValueError, '--store'):
                release_settings(args)

    def test_local_and_store_builds_keep_their_own_settings(self):
        args = SimpleNamespace(app='worknode', format='msix', store=False, version=None, index_url=None)
        self.assertNotIn('store', release_settings(args))
        self.assertEqual(release_settings(args)['version'], mobile_version() + '.0')
        args.store = True
        self.assertEqual(release_settings(args)['version'], mobile_version() + '.0')
        args.version = '2.3.4'
        self.assertEqual(release_settings(args)['version'], '2.3.4.0')
        args.version = '0.4.1.9'
        with self.assertRaises(ValueError):
            release_settings(args)

    def test_store_manifest_uses_the_registered_worknode_identity(self):
        release = release_settings(SimpleNamespace(app='worknode', format='msix', store=True,
                                                   version=None, index_url=None))
        with tempfile.TemporaryDirectory() as directory:
            payload = Path(directory)
            (payload/'app/assets').mkdir(parents=True)
            shutil.copyfile(ROOT/'assets/logo.png', payload/'app/assets/logo.png')
            with self.assertRaisesRegex(ValueError, 'Publisher'):
                write_manifest(payload, release, 'CN=WorkNode Local Test')
            publisher = 'CN=A72B71B3-7F36-41ED-8846-C6C6BD9A0678'
            write_manifest(payload, release, publisher)
            manifest = ElementTree.parse(payload/'AppxManifest.xml')
            identity = manifest.find('{*}Identity')
            self.assertEqual(identity.get('Name'), 'Picker.WorkNode')
            self.assertEqual(identity.get('Publisher'), publisher)
            self.assertEqual(manifest.findtext('.//{*}PublisherDisplayName'), 'Picker')
            self.assertEqual(manifest.findtext('.//{*}DisplayName'), 'WorkNode')
            self.assertEqual(manifest.find('.//{*}Application').get('Executable'), 'WorkNode.exe')
            self.assertEqual(manifest.find('.//{*}Capability').get('Name'), 'runFullTrust')

    def test_version_preserves_upgrade_order(self):
        self.assertEqual(package_version('0.1.0'), '0.1.0.0')
        self.assertEqual(package_version('0.1.0.1'), '0.1.0.1')
        for invalid in ('1.0', '1.2.-3', '1.2.3.65536', '1.2.3.4.5'):
            with self.subTest(version=invalid), self.assertRaises(ValueError):
                package_version(invalid)

    def test_full_trust_manifest_matches_launcher_publisher_and_logo_sizes(self):
        with tempfile.TemporaryDirectory() as directory:
            payload = Path(directory)
            (payload/'app/assets').mkdir(parents=True)
            shutil.copyfile(ROOT/'assets/logo.png', payload/'app/assets/logo.png')
            publisher = 'CN="Tests & Tools", O=WorkNode'
            write_manifest(payload, dict(product='WorkNode', version='0.1.0.1'), publisher)
            manifest = ElementTree.parse(payload/'AppxManifest.xml')
            identity = manifest.find('{*}Identity')
            self.assertEqual(identity.get('Name'), 'WorkNode.Desktop')
            self.assertEqual(identity.get('Publisher'), publisher)
            self.assertEqual(identity.get('Version'), '0.1.0.1')
            app = manifest.find('.//{*}Application')
            self.assertEqual(app.get('Executable'), 'WorkNode.exe')
            self.assertEqual(app.get('EntryPoint'), 'Windows.FullTrustApplication')
            self.assertEqual(manifest.find('.//{*}Capability').get('Name'), 'runFullTrust')
            visuals = app.find('{*}VisualElements')
            for size, path in ((50, manifest.findtext('.//{*}Logo')), (44, visuals.get('Square44x44Logo')),
                               (150, visuals.get('Square150x150Logo'))):
                with Image.open(payload/path.replace('\\', '/')) as icon:
                    self.assertEqual(icon.size, (size, size))
