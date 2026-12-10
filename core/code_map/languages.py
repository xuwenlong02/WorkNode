"""One language catalog shared by source discovery and user-facing coverage."""
from collections import defaultdict
from pathlib import Path

SPECS = {
    'python': ('Python', 'Jedi', ('.py','.pyw'), 'Python 服务随独立环境安装。'),
    'typescript': ('JavaScript / TypeScript', 'TypeScript Language Server', ('.js','.jsx','.mjs','.cjs','.ts','.tsx','.mts','.cts'), '需要 Node.js 和 npm。'),
    'cpp': ('C / C++', 'clangd', ('.c','.cc','.cpp','.cxx','.h','.hh','.hpp','.hxx'), '建议在项目根提供 compile_commands.json，以解析编译选项与头文件路径。'),
    'java': ('Java', 'Eclipse JDTLS', ('.java',), '需要兼容的 JDK；按项目 Maven / Gradle 配置解析依赖。'),
    'csharp': ('C#', 'OmniSharp', ('.cs',), '需要项目所需的 .NET SDK 和 .sln / .csproj。'),
    'go': ('Go', 'gopls', ('.go',), '需要 Go 工具链与项目 go.mod。'),
    'rust': ('Rust', 'rust-analyzer', ('.rs',), '需要 Rust / Cargo 工具链与 Cargo.toml。'),
    'ruby': ('Ruby', 'Solargraph', ('.rb',), '需要 Ruby 和项目 gems。'),
    'dart': ('Dart', 'Dart Analysis Server', ('.dart',), '需要 Dart / Flutter SDK 和项目 pubspec.yaml。'),
    'kotlin': ('Kotlin', 'Kotlin Language Server', ('.kt','.kts'), '需要兼容的 Java 工具链与项目构建依赖。'),
    'php': ('PHP', 'Intelephense', ('.php','.phtml'), '需要 Node.js / npm；部分服务能力取决于上游许可。'),
    'elixir': ('Elixir', 'ElixirLS', ('.ex','.exs'), '需要 Elixir / Erlang 和 Mix 项目，首次可能构建语言服务。'),
    'arkts': ('ArkTS', 'ArkAnalyzer', ('.ets',), '需要 Node.js / npm；SDK 与框架的动态回调仍有静态分析边界。'),
}
LANGUAGES = {extension: language for language, (_,_,extensions,_) in SPECS.items() for extension in extensions}
UNSUPPORTED = {'.arkts','.swift','.scala','.vue','.svelte','.m','.mm','.lua','.sh','.bash','.zsh','.ps1','.r','.sql','.groovy','.f','.f90','.vb'}


def coverage_rows(snapshot):
    """Aggregate multiple roots of one language without overwriting their counts."""
    result = defaultdict(lambda:{'files': 0,'indexed_files': 0,'symbols': 0,'failed_queries': 0,'states': set(),'messages': []})
    for group in snapshot.get('coverage',[]):
        row = result[group['language']]
        for field in ('files','indexed_files','symbols','failed_queries'):
            row[field] += group.get(field,0)
        row['states'].add(group['status'])
        if group.get('error'):
            row['messages'].append(group['error'])
    for file in snapshot.get('unsupported',[]):
        row = result['unsupported:'+Path(file).suffix.lower()]
        row['files'] += 1
        row['states'].add('unsupported')
    rows = []
    for language,row in sorted(result.items()):
        if row['states']=={'indexed'}:
            status = '已分析'
        elif row['states']=={'failed'}:
            status = '服务失败'
        elif 'unsupported' in row['states']:
            status = '未支持'
        else:
            status = '有缺口'
        label,engine,_,hint = SPECS.get(language,(language.removeprefix('unsupported:'),'—',(), '此类源码当前没有接入分析服务。'))
        rows.append(dict(language=language,label=label,engine=engine,status=status,hint=hint,
                         **{key:value for key,value in row.items() if key!='states'}))
    return rows
