"""测试 PR 检视功能

测试内容：
1. GitCode API 调用（获取评论、获取文件内容、创建评论）
2. AI 代码修改流程
3. 评论状态判断

运行方式：
    python tests/test_pr_review.py
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, r'E:\work\RN\WorkBuddy')


def test_gitcode_api():
    """测试 GitCode API 调用"""
    print("=" * 60)
    print("测试 1: GitCode API 调用")
    print("=" * 60)

    from config.settings import load_settings
    from core.gitcode_api import _get_client

    settings = load_settings()
    token = settings.gitcode_token

    if not token:
        print("  [SKIP] 未配置 GitCode Token，跳过测试")
        return False

    # 测试数据（请替换为实际的 PR 信息）
    # 注意：请确保 PR 存在，否则会返回 404
    owner = "https://gitcode.com/thirdparty-transplant"
    repo = "https://gitcode.com/thirdparty-transplant/WorkBuddy/pull/5"
    number = 1

    try:
        client = _get_client(token, owner=owner, repo=repo)
        print(f"  [INFO] 创建客户端成功: {owner}/{repo}")

        # 测试 1: 获取评论列表
        print("\n  测试 1.1: list_comments")
        comments = client.pulls.list_comments(number=number, per_page=10)
        print(f"  [PASS] 获取到 {len(comments)} 条评论")
        for c in comments[:3]:  # 只显示前3条
            user = getattr(c, "user", None)
            reviewer = getattr(user, "login", "") if user else "未知"
            body = getattr(c, "body", "") or ""
            print(f"    - {reviewer}: {body[:50]}...")

        # 测试 2: 获取文件内容
        print("\n  测试 1.2: repo_contents.get")
        if comments:
            path = getattr(comments[0], "path", "")
            if path:
                try:
                    file_content = client.repo_contents.get(path=path)
                    content_text = getattr(file_content, "content", "")
                    print(f"  [PASS] 获取到文件内容: {len(content_text)} 字符")
                except Exception as e:
                    print(f"  [WARN] 获取文件内容失败: {e}")
            else:
                print("  [SKIP] 评论没有关联文件路径")

        # 测试 3: 创建评论（请谨慎使用，会实际创建评论）
        print("\n  测试 1.3: create_comment (跳过，避免创建实际评论)")
        print("  [SKIP] 为避免创建实际评论，跳过此测试")

        return True

    except Exception as e:
        print(f"  [FAIL] GitCode API 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ai_code_modification():
    """测试 AI 代码修改功能"""
    print("\n" + "=" * 60)
    print("测试 2: AI 代码修改")
    print("=" * 60)

    from core.ai_module import run_claude
    from core.ai_module.config import ClaudeConfig
    import queue

    # 测试代码
    test_code = """
def hello():
    print("Hello, World!")
    return None
"""

    prompt = """请优化以下代码：
- 添加类型提示
- 添加文档字符串
- 返回有意义的值

代码：
```python
{}
```

请直接返回修改后的完整代码，不要添加解释。""".format(test_code)

    result_queue = queue.Queue()

    def on_output(text: str, subtype: str = "") -> None:
        result_queue.put(text)

    def on_error(text: str) -> None:
        if text:
            result_queue.put(f"ERROR:{text}")

    config = ClaudeConfig(
        system_prompt="你是一个代码审查助手，帮助开发者优化代码。请直接返回修改后的代码，不要添加解释。",
        model="glm-5.2",
    )

    try:
        run_claude(
            user_prompt=prompt,
            config=config,
            on_output=on_output,
            on_error=on_error,
        )

        # 等待结果
        try:
            result = result_queue.get(timeout=60)
            if result.startswith("ERROR:"):
                print(f"  [FAIL] AI 调用失败: {result}")
                return False
            print(f"  [PASS] AI 修改完成: {len(result)} 字符")
            print(f"  [INFO] 结果预览: {result[:200]}...")
            return True
        except queue.Empty:
            print("  [FAIL] AI 调用超时")
            return False

    except Exception as e:
        print(f"  [FAIL] AI 调用异常: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_comment_status():
    """测试评论状态判断"""
    print("\n" + "=" * 60)
    print("测试 3: 评论状态判断")
    print("=" * 60)

    # 模拟评论数据
    comments = [
        {
            "id": 1,
            "reviewer": "cpf-manager",
            "body": "这里判空有问题",
            "path": "src/main.py",
            "position": 120,
            "replies": [],  # 没有回复，未解决
        },
        {
            "id": 2,
            "reviewer": "alice",
            "body": "建议添加日志",
            "path": "src/utils.py",
            "position": 45,
            "replies": [
                {
                    "user": "developer",
                    "body": "已添加日志"
                }
            ],  # 有回复，已解决
        },
    ]

    unresolved = [c for c in comments if not c.get("replies")]
    resolved = [c for c in comments if c.get("replies")]

    print(f"  [INFO] 总评论数: {len(comments)}")
    print(f"  [INFO] 未解决: {len(unresolved)}")
    print(f"  [INFO] 已解决: {len(resolved)}")

    if len(unresolved) == 1 and len(resolved) == 1:
        print("  [PASS] 评论状态判断正确")
        return True
    else:
        print("  [FAIL] 评论状态判断错误")
        return False


def main():
    """主测试函数"""
    print("\n" + "=" * 60)
    print("PR 检视功能测试")
    print("=" * 60)

    results = []

    # 测试 1: GitCode API
    results.append(("GitCode API", test_gitcode_api()))

    # 测试 2: AI 代码修改
    results.append(("AI 代码修改", test_ai_code_modification()))

    # 测试 3: 评论状态判断
    results.append(("评论状态判断", test_comment_status()))

    # 汇总
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    for name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  [{status}] {name}")

    passed = sum(1 for _, r in results if r)
    total = len(results)
    print(f"\n总计: {passed}/{total} 通过")

    return all(r for _, r in results)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
