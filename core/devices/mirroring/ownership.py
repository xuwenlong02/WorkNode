"""Parse actual UITest daemons for startup diagnostics and owned cleanup."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class UitestDaemon:
    pid: str
    command: str

    def owned_by(self, extension):
        args=self.command.split()
        if len(args)<3 or args[2]!='singleness':
            return False
        if '--extension-name' in args:
            index=args.index('--extension-name')+1
            return index<len(args) and args[index]==extension
        return True

    @property
    def description(self):
        args=self.command.split()
        token=args[2] if len(args)>2 else ''
        if '@' in token:
            return f'应用 {token.split("@",1)[0]} 的自动化测试（UITest PID {self.pid}）'
        if '--extension-name' in args and args.index('--extension-name')+1<len(args):
            name=args[args.index('--extension-name')+1]
            return f'UITest 扩展 {name}（PID {self.pid}）'
        return f'DevEco 投屏或 Hypium/uitest 会话（PID {self.pid}）'


def uitest_daemons(output):
    result=[]
    for line in output.splitlines():
        columns=line.strip().split(None,7)
        if len(columns)!=8 or not columns[1].isdigit():
            continue
        command=columns[7]
        if not re.match(r'^(?:\S*/)?uitest\s+start-daemon(?:\s|$)',command):
            continue
        # Normalize only the executable path. Keep exact arguments so a reused
        # PID with a different command is never treated as an owned process.
        command=re.sub(r'^\S+','uitest',command,count=1).strip()
        result.append(UitestDaemon(columns[1],command))
    return tuple(result)
