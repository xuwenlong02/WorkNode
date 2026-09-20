"""测试 schedule_parser 的标题归一化和内容获取功能"""

import sys
sys.path.insert(0, r'E:\work\RN\WorkNode')

from core.project.schedule_parser import parse_schedule, find_step_by_title, get_step_content_text

# 解析测试文件
root = parse_schedule(r'E:\work\RN\WorkNode\tests\schedule.md')

if not root:
    print("解析失败！")
    sys.exit(1)

print("=" * 60)
print("测试标题归一化和内容获取功能")
print("=" * 60)

# 打印所有标题（查看实际解析结果）
print("\n【所有解析到的标题】")
def print_titles(step, indent=0):
    if step.level > 0:
        print(f"{'  ' * indent}Level {step.level}: {repr(step.title)}")
    for child in step.children:
        print_titles(child, indent + 1)

print_titles(root)

# 测试查找和内容获取功能
print("\n【测试查找和内容获取功能】")

test_cases = [
    # (查找标题, 期望内容中包含的关键字)
    ("4. 结论处理", None),  # 一级标题，无内容
    ("4.1 问题单：DTS2026061837001", "pull-to-refresh"),  # 二级标题
    ("4.2 问题单： DTS2026061834910", "react-native-nfc-manager"),  # 二级标题
    ("4.3 问题单：  DTS2026051517284", "react-native-ble-plx"),  # 二级标题
    ("4.4 问题单： DTS2026061828736", "react-native-camera-kit"),  # 二级标题
]

all_passed = True
for title, expected_keyword in test_cases:
    print(f"\n查找: {repr(title)}")
    step = find_step_by_title(root, title)
    if not step:
        print(f"  [FAIL] 未找到标题")
        all_passed = False
        continue

    print(f"  [OK] 找到！Level={step.level}, Title={repr(step.title)}")
    content = get_step_content_text(step)

    if expected_keyword:
        if expected_keyword in content:
            print(f"  [OK] 内容中包含关键字 '{expected_keyword}'")
        else:
            print(f"  [FAIL] 内容中未找到关键字 '{expected_keyword}'")
            print(f"  实际内容: {repr(content[:200])}")
            all_passed = False
    else:
        print(f"  内容: {content[:100] if content else '(空)'}...")

print("\n" + "=" * 60)
if all_passed:
    print("所有测试通过！")
else:
    print("部分测试失败！")
print("=" * 60)
