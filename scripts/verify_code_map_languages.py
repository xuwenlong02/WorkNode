"""Exercise real language services on one Python/C/C++/JS/TS/ArkTS project.

First use installs the isolated language runtimes. No model calls or user project writes.
"""
import json
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from core.code_map.languages import coverage_rows
from core.code_map.service import build_map


def main():
    root = ROOT/'.worknode/validation/products-map/mixed-fixture'
    for directory in ('python','web','native','arkts'):
        (root/directory).mkdir(parents=True,exist_ok=True)
    sources = {
        'python/app.py':'class Calculator:\n    def value(self):\n        return 42\n\ndef run():\n    return Calculator().value()\n',
        'web/model.ts':'export class Calculator { value(): number { return 42; } }\n',
        'web/main.ts':'import { Calculator } from "./model";\nexport function run() { return new Calculator().value(); }\n',
        'web/common.js':'export function jsValue() { return 1; }\n',
        'native/calc.h':'#pragma once\nstruct Calculator { int value() { return 42; } };\n',
        'native/main.cpp':'#include "calc.h"\nint run() { Calculator calc; return calc.value(); }\n',
        'native/extra.c':'struct Counter { int value; };\nint c_value(struct Counter *counter) { return counter->value; }\n',
        'arkts/Helper.ets':'export class Helper { value(): number { return 42; } }\n',
        'web/Shared.ts':'export function extra(): number { return 1; }\n',
        'arkts/Page.ets':'import { Helper } from "./Helper";\nimport { extra } from "../web/Shared";\n'
            '@Entry\n@Component\nstruct Page {\n  @State message: string = "hello";\n'
            '  answer(): number { return new Helper().value() + extra(); }\n'
            '  build() { Column() { Text(this.message) } }\n}\n',
    }
    for relative,source in sources.items():
        (root/relative).write_text(source,encoding='utf-8')
    (root/'arkts'/'Shared.ts').unlink(missing_ok=True)  # Remove the obsolete fixture created by the earlier smoke check.
    (root/'tsconfig.json').write_text(json.dumps({'compilerOptions': {'target': 'ES2020','module': 'commonjs','allowJs': True},
        'include': ['web','arkts/*.ts']}),encoding='utf-8')
    (root/'compile_commands.json').write_text(json.dumps([
        {'directory': str(root),'file': str(root/relative),'arguments': [compiler,flag,'-I'+str(root/'native'),'-c',str(root/relative)]}
        for relative,compiler,flag in [('native/main.cpp','clang++','-std=c++17'),('native/extra.c','clang','-std=c11')]
    ]),encoding='utf-8')
    snapshot = build_map(str(root),threading.Event(),lambda message:print(message,flush=True))
    assert not snapshot['diagnostics'],snapshot['diagnostics']
    rows = coverage_rows(snapshot)
    assert {row['language'] for row in rows}=={'python','cpp','typescript','arkts'}
    assert all(row['status']=='已分析' and row['indexed_files']==row['files'] for row in rows)
    assert any(node['label']=='Page' and node['kind']=='struct' for node in snapshot['nodes'])
    assert any(node['label']=='message' and node.get('language')=='arkts' for node in snapshot['nodes'])
    assert any(edge['src'].startswith('ark:') and edge['dst'].startswith('ark:') for edge in snapshot['edges'])
    assert any(edge['src'].startswith('ark:') and edge['dst'].startswith('file:') for edge in snapshot['edges'])
    evidence = {'files': snapshot['files'],'symbols': snapshot['symbols'],'edges': len(snapshot['edges']),'coverage': rows}
    (root.parent/'mixed-language-validation.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(evidence,ensure_ascii=False,indent=2))
    print('OK: real Python/C/C++/JS/TS/ArkTS analysis, source structs/fields, calls and verified ArkTS-to-TS boundary')


if __name__=='__main__':
    main()
