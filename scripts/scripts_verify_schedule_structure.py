"""Regression checks for heading subtree edits (no Qt required)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.project.schedule_edit import edit_schedule, heading_spans


def main():
    original = ('前言\n# 项目甲\n说明\n## 同名\n任务甲\n'
                '```bash\n# 假标题\n## 仍在代码块\n```\n'
                '### 子任务\n全部子任务内容\n## 同名\n任务乙\n'
                '# 项目乙\n保留原样')
    spans = heading_spans(original)
    assert set(spans) == {(), (0,), (0, 0), (0, 0, 0), (0, 1), (1,)}
    added, selected = edit_schedule(original, (0,), 'add', '末尾任务')
    assert selected == (0, 2)
    assert '任务乙\n## 末尾任务 [未开始]\n\n# 项目乙' in added
    inserted, selected = edit_schedule(original, (0, 1), 'insert', '前方任务')
    assert selected == (0, 1)
    assert '全部子任务内容\n## 前方任务 [未开始]\n\n## 同名\n任务乙' in inserted
    deleted, selected = edit_schedule(original, (0, 0), 'delete')
    assert selected == (0,)
    assert deleted == '前言\n# 项目甲\n说明\n## 同名\n任务乙\n# 项目乙\n保留原样'
    deleted, _ = edit_schedule(original, (0, 1), 'delete')
    assert '任务甲' in deleted and '任务乙' not in deleted
    deleted, _ = edit_schedule(original, (0,), 'delete')
    assert deleted == '前言\n# 项目乙\n保留原样'
    added, selected = edit_schedule(original, (), 'add', '新项目')
    assert selected == (2,) and added.endswith('保留原样\n# 新项目 [未开始]\n\n')
    added, selected = edit_schedule('', (), 'add', '首个任务')
    assert selected == (0,) and added == '# 首个任务 [未开始]\n\n'
    added, selected = edit_schedule(original, (0, 0), 'add', '第二个子任务')
    assert selected == (0, 0, 1)
    assert '全部子任务内容\n### 第二个子任务 [未开始]\n\n## 同名' in added
    windows = original.replace('\n', '\r\n')
    added, _ = edit_schedule(windows, (1,), 'insert', '同级')
    assert added.replace('\r\n', '').find('\n') == -1
    assert added.endswith('# 项目乙\r\n保留原样')
    for path, action, title in [((), 'delete', ''), ((), 'insert', 'x'),
                                ((0, 0, 0), 'add', 'x'), ((99,), 'delete', ''),
                                ((0,), 'add', ''), ((0,), 'add', 'a\nb')]:
        try:
            edit_schedule(original, path, action, title)
        except ValueError:
            pass
        else:
            raise AssertionError((path, action, title))
    print('Schedule structure checks passed')


if __name__ == '__main__':
    main()
