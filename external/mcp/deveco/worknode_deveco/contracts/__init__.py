"""Versioned structural contracts, independent of the upstream source checkout."""
import json
from pathlib import Path


def verify(schema, version):
    path = Path(__file__).with_name('deveco-0.2.4.json')
    contract = json.loads(path.read_text('utf-8'))
    if version not in contract['versions']:
        raise RuntimeError('DevEco 版本尚未验证：' + str(version))
    for route, method in contract['operations']:
        if method not in schema.get('paths', {}).get(route, {}):
            raise RuntimeError('DevEco 协议缺少接口：' + method.upper() + ' ' + route)
    for item in contract.get('request_bodies', []):
        actual = schema['paths'][item['path']][item['method']].get('requestBody')
        if actual != item['schema']:
            raise RuntimeError('DevEco 请求协议发生变化：' + item['path'])
    for name, expected in contract['schemas'].items():
        if schema.get('components', {}).get('schemas', {}).get(name) != expected:
            raise RuntimeError('DevEco 协议发生变化：' + name + '；请验证后升级适配包。')
