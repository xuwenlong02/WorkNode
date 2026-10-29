"""Local dependency diagnostics only; this entry point never connects a device."""
import argparse
import json

from .harmony import probe_harmony


def main():
    parser = argparse.ArgumentParser(description='WorkNode HarmonyOS 投屏本机依赖检查（不连接设备）')
    parser.add_argument('--deveco-home', default='')
    parser.add_argument('--java-path', default='')
    args = parser.parse_args()
    result = probe_harmony(options=vars(args))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
