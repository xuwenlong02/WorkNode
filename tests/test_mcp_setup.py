"""Setup discovery is configuration parsing, never package installation or execution."""
from copy import deepcopy
import json
import unittest
from unittest.mock import Mock, patch

from core.mcp_setup.github import discover_recipes, resolve_github
from core.mcp_setup.npm import global_install, resolve_npm_install
from core.mcp_setup.sources import github_repository, merge_entries, parse_setup_input


class SetupSourcesTests(unittest.TestCase):
    def test_documented_cli_and_package_commands(self):
        for text in ('npx -y context-mode', 'claude mcp add context-mode -- npx -y context-mode'):
            self.assertEqual(parse_setup_input(text),[dict(name='context-mode',type='stdio',command='npx',args=['-y','context-mode'])])
        self.assertEqual(parse_setup_input('uvx mcp-server-fetch')[0]['args'],['mcp-server-fetch'])
        entry = parse_setup_input('claude mcp add --env TOKEN="a b;c=d" --scope user demo -- python -m example')[0]
        self.assertEqual(entry['env'],{'TOKEN':'a b;c=d'})
        self.assertEqual(entry['args'],['-m','example'])

    def test_windows_paths_unicode_and_explicit_empty_argument(self):
        entry = parse_setup_input('"C:\\Program Files\\Python\\python.exe" "E:\\项目 目录\\server.py" ""')[0]
        self.assertEqual(entry['command'],'C:\\Program Files\\Python\\python.exe')
        self.assertEqual(entry['args'],['E:\\项目 目录\\server.py',''])
        entry = parse_setup_input('C:\\Python\\python.exe E:\\项目\\server.py')[0]
        self.assertEqual(entry['command'],'C:\\Python\\python.exe')
        self.assertEqual(entry['args'],['E:\\项目\\server.py'])
        entry = parse_setup_input(r'npx demo --json "{\"value\":\"a b\"}"')[0]
        self.assertEqual(entry['args'],['demo','--json','{"value":"a b"}'])

    def test_remote_url_and_authorization_header_from_cli(self):
        entry = parse_setup_input('claude mcp add --transport http demo https://example.test/mcp --header "Authorization: Bearer value"')[0]
        self.assertEqual(entry,dict(name='demo',type='http',url='https://example.test/mcp',headers={'Authorization':'Bearer value'}))
        entry = parse_setup_input('https://example.test/mcp?key=value')[0]
        self.assertEqual(entry['url'],'https://example.test/mcp?key=value')
        self.assertEqual(entry['type'],'http')

    def test_import_multi_servers_or_single_config_preserves_arguments_and_environment(self):
        payload = {'mcpServers':{'one':{'command':'python','args':['a b.py','','line\nnext'],
                                       'env':{'PATH':'a;b','TOKEN':' x=y '}},
                               'two':{'type':'sse','url':'https://example.test/sse','headers':{'Authorization':'Bearer x'}}}}
        result = parse_setup_input('```json\n'+json.dumps(payload)+'\n```')
        self.assertEqual(result[0]['args'],['a b.py','','line\nnext'])
        self.assertEqual(result[0]['env'],payload['mcpServers']['one']['env'])
        self.assertEqual(result[1]['headers'],{'Authorization':'Bearer x'})
        self.assertEqual(parse_setup_input('{"command":"npx","args":["-y","demo"]}')[0]['name'],'demo')

    def test_failed_batch_and_duplicate_names_do_not_mutate_existing_config(self):
        existing = parse_setup_input('npx -y first')
        before = deepcopy(existing)
        with self.assertRaises(ValueError):
            merge_entries(existing,[dict(name='first',command='npx'),dict(name='new',command='python')])
        self.assertEqual(existing,before)
        for text in ('npm install -g context-mode', 'git clone https://github.com/a/b',
                     'npx -y a && echo b', '"unclosed',
                     '{"command":"npx","args":[4]}', '{"url":42}',
                     '{"mcpServers":{"harmony_docs":{"command":"npx"}}}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_setup_input(text)

    def test_github_address_validation_and_no_assumed_package(self):
        self.assertEqual(github_repository('https://github.com/mksglu/context-mode.git'),('mksglu','context-mode'))
        for url in ('http://github.com/a/b','https://github.com/a/b/tree/main','https://github.com.evil/a/b','https://u@github.com/a/b'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                github_repository(url)
        with self.assertRaisesRegex(ValueError,'未找到'):
            discover_recipes({'package.json':'{"name":"unpublished","bin":"index.js"}','README.md':'npm install -g unpublished'},'https://github.com/a/b')

    def test_repository_recipes_prefer_documented_npx_and_keep_runtime_requirements(self):
        files = {'README.md':'claude mcp add context-mode -- npx -y context-mode\n'
                 '```json\n{"mcpServers":{"context-mode":{"command":"context-mode"}},"hooks":{"SessionStart":[]}}\n```',
                 'package.json':'{"name":"context-mode","engines":{"node":">=22.5.0"}}',
                 '.mcp.json':'{"mcpServers":{"plugin":{"command":"node","args":["${CLAUDE_PLUGIN_ROOT}/server.js"]}}}'}
        result = discover_recipes(files,'https://github.com/a/b')
        self.assertEqual(len(result['candidates']),2)
        self.assertEqual(result['candidates'][0]['entry']['command'],'npx')
        self.assertEqual(result['candidates'][0]['runtime'],'Node.js >=22.5.0')
        self.assertIn('hooks',result['note'])
        self.assertNotIn('plugin',[item['entry']['name'] for item in result['candidates']])

    def test_public_read_only_fetch_handles_missing_optional_files_and_network_failure(self):
        def reader(owner,repo,path):
            if path=='README.md':
                return 'claude mcp add demo -- npx -y demo'
            raise OSError('not found')
        with patch('subprocess.Popen') as launch:
            result = resolve_github('https://github.com/a/b',reader)
            launch.assert_not_called()
        self.assertEqual(result['candidates'][0]['entry']['name'],'demo')
        with self.assertRaisesRegex(ValueError,'无法读取'):
            resolve_github('https://github.com/a/b',Mock(side_effect=OSError('offline')))

    def test_global_install_is_a_separate_plan_with_exact_scoped_package_and_version(self):
        for text in ('npm install -g @scope/server@1.2.3',
                     '```bash\nnpm install @scope/server@1.2.3 --global\n```',
                     'npm.cmd i --location=global @scope/server@1.2.3'):
            with self.subTest(text=text):
                self.assertEqual(global_install(text), dict(name='@scope/server', version='1.2.3',
                    spec='@scope/server@1.2.3', command='npm install -g @scope/server@1.2.3'))
        self.assertIsNone(global_install('npx -y @scope/server'))
        for text in ('npm install server', 'npm install -g one two', 'npm install -g one && echo two',
                     'npm install -g one --registry=https://private.test', 'npm install -g ./local',
                     'npm install -g server@^1', 'npm install -g server;echo'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                global_install(text)

    def test_global_package_executable_can_differ_from_package_name_and_has_no_installer_in_entry(self):
        reader = Mock(return_value=dict(name='@scope/server', version='1.2.3',
            bin={'mcp-serve':'cli.js','setup-helper':'setup.js'}, engines={'node':'>=22'}))
        with patch('subprocess.Popen') as launch:
            result = resolve_npm_install('npm install -g @scope/server@1.2.3', reader)
            launch.assert_not_called()
        reader.assert_called_once_with('@scope/server','1.2.3')
        self.assertEqual([item['entry']['command'] for item in result['candidates']],['mcp-serve','setup-helper'])
        self.assertEqual(result['candidates'][0]['entry'],dict(name='server',type='stdio',command='mcp-serve',args=[]))
        self.assertEqual(result['candidates'][0]['install_command'],'npm install -g @scope/server@1.2.3')
        self.assertEqual(result['candidates'][0]['runtime'],'Node.js >=22')
        string_bin = resolve_npm_install('npm install -g @scope/server',
            lambda *_:dict(name='@scope/server',bin='./server.js'))
        self.assertEqual(string_bin['candidates'][0]['entry']['command'],'server')

    def test_global_install_does_not_guess_an_executable_or_hide_failed_registry_reads(self):
        for package in (dict(name='demo'), dict(name='other',bin='server.js'),
                        dict(name='demo',bin={'../run':'x','bad name':'x'})):
            with self.subTest(package=package), self.assertRaises(ValueError):
                resolve_npm_install('npm install -g demo',lambda *_:package)
        with self.assertRaisesRegex(ValueError,'手动填写'):
            resolve_npm_install('npm install -g demo',Mock(side_effect=OSError('offline')))

    def test_repository_install_hint_only_attaches_to_matching_documented_global_entry(self):
        files = {'README.md':'npm install -g @scope/package@next\n'
                 'npm install -g unrelated\n'
                 '```json\n{"mcpServers":{"service":{"command":"actual-server"},'
                 '"other":{"command":"other-server"}}}\n```',
                 'package.json':json.dumps(dict(name='@scope/package',bin={'actual-server':'cli.js'}))}
        candidates = discover_recipes(files,'https://github.com/a/b')['candidates']
        self.assertEqual(candidates[0]['install_command'],'npm install -g @scope/package@next')
        self.assertNotIn('install_command',candidates[0]['entry'])
        self.assertNotIn('install_command',candidates[1])


if __name__ == '__main__':
    unittest.main()
