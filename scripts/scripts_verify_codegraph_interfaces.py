"""Verify shallow public interfaces, export boundaries, budgets and evidence."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.context_mirror.codegraph_interfaces import scan_interface_file, analyze_boundaries


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return name

    def test_python_public_signatures_docs_and_no_body_details(self):
        rel = self.write('sdk/client.py', '''__all__ = ['Client', 'send']
class Client:
    def __init__(self, url: str):
        self.secret = "BODY_SECRET"
    def send(self, message: str) -> bool:
        """Submit a message."""
        def nested(): return "NESTED_SECRET"
        return nested()
    def _private(self): pass
def send(message: str) -> bool:
    return True
def invisible(): pass
''')
        entries = scan_interface_file(self.root, rel)['entries']
        self.assertEqual({api['qualified_name'] for api in entries}, {'Client', 'Client.__init__', 'Client.send', 'send'})
        method = next(api for api in entries if api['qualified_name'] == 'Client.send')
        self.assertIn('message: str', method['parameters'])
        self.assertEqual(method['returns'], 'bool')
        self.assertEqual(method['documentation'], 'Submit a message.')
        self.assertNotIn('BODY_SECRET', str(entries))
        self.assertNotIn('NESTED_SECRET', str(entries))

    def test_typescript_exports_and_private_members(self):
        rel = self.write('sdk/index.ts', '''function hidden() { return "BODY_SECRET"; }
export class Client {
  constructor(url: string) {}
  public send(message: string): boolean { return hidden(); }
  private secret(): string { return "PRIVATE_SECRET"; }
}
export const deliver = (message: string): boolean => { return hidden(); };
export const token: string = "TOKEN_SECRET";
''')
        entries = scan_interface_file(self.root, rel)['entries']
        self.assertEqual({api['qualified_name'] for api in entries}, {'Client', 'Client.constructor', 'Client.send', 'deliver', 'token'})
        self.assertNotIn('SECRET', str(entries))
        constructor = next(api for api in entries if api['name'] == 'constructor')
        self.assertEqual(constructor['usage'], 'Client(...)')

    def test_named_exports_do_not_hide_public_declarations(self):
        rel = self.write('sdk/index.ts', 'function visible(x: number) { return x; }\nfunction hidden() {}\nexport { visible };')
        self.assertEqual([api['name'] for api in scan_interface_file(self.root, rel)['entries']], ['visible'])

    def test_manifest_exports_and_multiple_projections_of_same_file(self):
        files = [self.write('sdk/index.ts', "export {first} from './impl';\nexport {second} from './impl';"),
                 self.write('sdk/impl.ts', 'export function first(): void {}\nexport function second(): void {}\nexport function hidden(): void {}'),
                 self.write('sdk/internal.ts', 'export function secret(): void {}')]
        documents = [{'file': 'sdk/package.json', 'text': '{"exports":"./index.ts"}'}]
        descriptions = {'sdk': {'documentation': documents}}
        analyze_boundaries(self.root, descriptions, {rel: 'sdk' for rel in files}, files, {}, [])
        self.assertEqual({api['name'] for api in descriptions['sdk']['interfaces']}, {'first', 'second'})
        self.assertEqual(len(descriptions['sdk']['interface_files']), 2)

    def test_dart_reexports_and_php_private_body_exclusion(self):
        dart = self.write('sdk/api.dart', '''export './model.dart' show Model;
class Client {
  Client(String url);
  bool send(String message) { var fake = "export './secret.dart';"; return true; }
  void _private() {}
}
''')
        result = scan_interface_file(self.root, dart)
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(result['references'], [{'path': './model.dart', 'names': ['Model']}])
        self.assertNotIn('secret.dart', str(result))
        php = self.write('sdk/api.php', '<?php class Client { public function send(string $message): bool { internal(); } private function hidden() {} }')
        apis = scan_interface_file(self.root, php)['entries']
        self.assertEqual({api['qualified_name'] for api in apis}, {'Client', 'Client.send'})
        self.assertNotIn('internal', str(apis))
        self.assertEqual(next(api for api in apis if api['name'] == 'send')['returns'], 'bool')

    def test_dart_barrel_tracks_plain_relative_paths(self):
        files = [self.write('sdk/index.dart', "export 'model.dart' show Model;"),
                 self.write('sdk/model.dart', 'class Model { Model(String name); }\nclass NotExported {}')]
        descriptions = {'sdk': {'documentation': []}}
        analyze_boundaries(self.root, descriptions, {rel: 'sdk' for rel in files}, files, {}, [])
        self.assertEqual({api['name'] for api in descriptions['sdk']['interfaces']}, {'Model'})

    def test_file_and_byte_budgets_are_visible(self):
        files = [self.write('sdk/a.py', 'def first(): pass'), self.write('sdk/b.py', 'def second(): pass')]
        descriptions = {'sdk': {'documentation': []}}
        with patch('core.context_mirror.codegraph_interfaces.MAX_FILES', 1):
            analyze_boundaries(self.root, descriptions, {rel: 'sdk' for rel in files}, files, {}, [])
        self.assertTrue(descriptions['sdk']['interface_truncated'])
        with patch('core.context_mirror.codegraph_interfaces.MAX_FILE_BYTES', 10):
            self.assertTrue(scan_interface_file(self.root, files[0])['truncated'])


if __name__ == '__main__':
    unittest.main()
