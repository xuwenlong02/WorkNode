"""每项目 AI 配置（`<项目>/.worknode/settings.yaml`）纯逻辑模块。

零 Qt/WebEngine 依赖，可被 REST/UI/CLI 复用。职责：
- 配置数据模型 ``AIProjectConfig``（P0+P1 字段，全部带应用级默认值）。
- YAML 持久化：``load_config`` / ``save_config`` / ``reset_to_default``。
- 默认值 + 项目文件深合并（``merge_config``），保证新增字段自动补齐默认。
- 预设管理（应用级共享 ``.worknode/ai_presets.yaml``）。
- 连接状态监测辅助（``resolve_endpoint`` / ``ping_endpoint``）。

约定：
- 文件缺失/损坏 → 返回基默认 ``default_config()``；保存时写**完整已解析配置**
  （自包含），加载仍走「默认 + 文件」合并以向前兼容。
- ``allowed_tools`` 是具体列表（默认为 ``DEFAULT_ALLOWED_TOOLS``）；
  ``disallowed_tools`` 默认为空（``strict`` 时 options_builder 再补默认
  ``["WebSearch","WebFetch"]``）。``strict`` 保留给旧逻辑。
- ``max_turns``：0/None = 无限（不写入 SDK）；>0 才生效。
- ``build_ai_config_extra`` 只返回 run_ai 里**尚缺**的 ClaudeConfig 新字段
  （不包含 run_ai 已显式透传的 model/allowed_tools/max_turns 等，避免重复键）。
"""

from __future__ import annotations

import os
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Any

import yaml

from core.ai_module.constants import DEFAULT_ALLOWED_TOOLS

# 每项目配置文件名（放在 <项目>/.worknode/ 下）
PROJECT_CONFIG_FILENAME = "settings.yaml"
# 应用级共享预设文件名（放共享 .worknode/，对齐 Key Design Decision #5）
PRESETS_FILENAME = "ai_presets.yaml"

# 应用级默认模型（与 core.ai_module.config.ClaudeConfig().model 对齐）
DEFAULT_MODEL = "glm-5.2"

# 敏感环境变量键（UI 中默认密码框显示）
_SENSITIVE_ENV_KEY_RE = re.compile(r"(TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|AUTH)", re.I)


@dataclass
class AIProjectConfig:
    """每项目 AI 配置（P0+P1）。所有字段有应用级默认值。"""

    # ——— 模型 ———
    model: str = DEFAULT_MODEL
    fallback_model: str = ""
    tier_models: dict[str, str] = field(default_factory=lambda: {
        "opus": "", "haiku": "", "sonnet": "", "fable": "",
    })

    # ——— 工具权限 ———
    allowed_tools: list[str] = field(default_factory=lambda: list(DEFAULT_ALLOWED_TOOLS))
    disallowed_tools: list[str] = field(default_factory=list)
    strict: bool = False
    permission_mode: str = "acceptEdits"  # acceptEdits / acceptAll / rejectAll / bypassPermissions
    permission_prompt_tool_name: str = ""

    # ——— 技能 ———
    # 本项目需注入的技能名清单（对应 core.ai_module.skills.SkillRegistry，
    # 从 settings.skill_path 的 <skill_name>/SKILL.md 注册）。勾选后 AI 调用时把
    # 技能模板（含 # 简述）拼到 user_prompt 前部，告诉 AI 该技能的用途。
    skills: list[str] = field(default_factory=list)
    # 技能「注释」覆写：{skill_name: 自定义简述}。对话框中用户编辑技能两行展示的第二行，
    # 保存后 build_prompt 用它替代 SKILL.md 自带简述（key=技能名，未列出的技能用自带简述）。
    skill_descriptions: dict[str, str] = field(default_factory=dict)

    # ——— 系统提示词 ———
    system_prompt_preset: str = "claude_code"  # claude_code / claude_think / claude_write / claude_vision
    system_prompt_append: str = ""

    # ——— 项目规格 ———
    # 项目的规格要求与约束（编码规范/架构约束/禁止事项/验收标准等，Markdown 自由文本）。
    # AI 执行时作为「项目规格」章节注入系统提示词，用于规范本项目。
    project_spec: str = ""
    predefined_tasks: str = ""  # 项目共享的命名 flowchart / tasklist 定义（Markdown）

    # ——— MCP 服务器 ———
    mcp_servers: list[dict] = field(default_factory=list)  # [{name,type,command|url,env}]
    # 内建 hypium 进程内 MCP（mcp__hypium__* 鸿蒙 UI 自动化）：默认开；
    # 宿主机没装 hypium/hdc 时 client.py 自动跳过，不注册。
    enable_hypium: bool = True
    # 内建 user 进程内 MCP（mcp__user__confirm 非阻塞确认）：默认开。
    enable_user_tool: bool = True
    # 每项目覆写的「MCP 工具提示词」：{mcp名: 提示词}。未列出/空 = 用软件默认
    # （config/mcp_prompt_defaults.yaml）。**只存与默认不同的项**，保持 yaml 干净。
    mcp_prompts: dict[str, str] = field(default_factory=dict)

    # ——— 附加目录 ———
    # AI 可额外访问的目录（注入 SDK 的 add_dirs），不限于项目根下。
    add_dirs: list[str] = field(default_factory=list)
    # 附加目录的注释（一行自由文本，随配置保存，供用户记录用途）。
    add_dirs_note: str = ""
    # 被禁用的【默认目录】种类（path_attr 名：knowledge_path / skill_path / lesson_path）。
    # 默认空 = 全部默认目录都加入上下文（旧行为）；用户取消勾选哪个，哪个就列在这里，AI 不再注入它。
    default_dirs_disabled: list[str] = field(default_factory=list)

    # ——— 环境变量 ———
    env_vars: list[dict] = field(default_factory=list)  # [{key,value}]

    # ——— 模型单价（USD/百万 token）———
    # 网关上报的 total_cost_usd 是按网关自己定价算的（常按 Claude 价或加倍率），
    # 对自有便宜模型（如 glm）数字虚高。配置这几项后，应用按【真实单价】自算费用，
    # 显示更可信；不配置（None）则回退网关注。
    price_input_per_m: float | None = None      # 百万输入 token 价
    price_output_per_m: float | None = None     # 百万输出 token 价
    price_cache_read_per_m: float | None = None  # 百万缓存命中 token 价
    price_cache_write_per_m: float | None = None # 百万缓存写入 token 价

    # ——— 会话控制 ———
    max_turns: int | None = None  # None/0 = 无限；>0 生效
    max_budget_usd: float | None = None
    continue_conversation: bool = False
    max_thinking_tokens: int | None = None
    thinking: bool = False
    effort: str = "medium"  # low / medium / high
    output_format: str = "stream-json"  # text / json / stream-json
    enable_session_store: bool = True
    session_store_flush: str = "batched"  # batched / immediate


def default_config() -> AIProjectConfig:
    """返回一份全新的基默认配置（每次独立，避免共享可变容器）。"""
    return AIProjectConfig()


def _base_defaults() -> dict:
    """基默认的字典形式（用于深合并）。"""
    return asdict(default_config())


# ———— 深合并 / 转换 ————
def merge_config(base: dict, override: dict) -> dict:
    """深合并：dict 递归、list/标量覆盖（list 不拼接）。返回新 dict，不改入参。"""
    out = dict(base)
    for k, v in (override or {}).items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = merge_config(out[k], v)
        else:
            out[k] = v
    return out


def _normalize(d: dict) -> dict:
    """把 yaml 读到的字典规范化成 AIProjectConfig 可接受的形态。"""
    allowed = DEFAULT_ALLOWED_TOOLS
    if not d.get("allowed_tools"):
        d["allowed_tools"] = list(allowed)
    if d.get("allowed_tools") is True or not isinstance(d.get("allowed_tools"), list):
        d["allowed_tools"] = list(allowed)
    for k in ("env_vars", "mcp_servers", "disallowed_tools", "add_dirs", "default_dirs_disabled"):
        if not isinstance(d.get(k), list):
            d[k] = []
    for k in ("tier_models", "skill_descriptions", "mcp_prompts"):
        if not isinstance(d.get(k), dict):
            d[k] = default_config().__getattribute__(k)
    # max_turns：0 -> None（无限）
    if d.get("max_turns") == 0:
        d["max_turns"] = None
    return d


def from_dict(d: dict | None) -> AIProjectConfig:
    """从字典构造配置（字段缺失用默认值）。"""
    merged = merge_config(_base_defaults(), _normalize(dict(d or {})))
    known = {f for f in AIProjectConfig.__dataclass_fields__}
    return AIProjectConfig(**{k: v for k, v in merged.items() if k in known})


def to_dict(cfg: AIProjectConfig) -> dict:
    """配置 → 可序列化字典（dataclasses.asdict）。"""
    return asdict(cfg)


# ———— 持久化 ————
def project_config_path(project_dir: str) -> str:
    """返回 <项目>/.worknode/settings.yaml 的绝对路径。"""
    return os.path.join(project_dir, ".worknode", PROJECT_CONFIG_FILENAME)


def load_config(project_dir: str) -> AIProjectConfig:
    """加载项目配置。文件缺失/损坏 → 基默认。"""
    path = project_config_path(project_dir)
    if not os.path.exists(path):
        return default_config()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return from_dict(data)
    except Exception:
        return default_config()


def save_config(project_dir: str, cfg: AIProjectConfig) -> str:
    """原子写配置到 <项目>/.worknode/settings.yaml，返回写入路径。"""
    path = project_config_path(project_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        yaml.safe_dump(to_dict(cfg), f, allow_unicode=True, sort_keys=False)
    os.replace(tmp, path)
    return path


def reset_to_default(project_dir: str) -> str:
    """把项目配置写回基默认（等价于「恢复默认」）。"""
    return save_config(project_dir, default_config())


def read_project_session_id(project_dir: str) -> str:
    """读取 <项目>/.worknode/session_id.txt（只读展示用）。"""
    try:
        path = os.path.join(project_dir, ".worknode", "session_id.txt")
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


# ———— 内建 MCP 工具提示词（默认值在软件配置文件，勿写进代码） ————
# 文件结构：{mcp名: {label, applies, prompt}}，见 config/mcp_prompt_defaults.yaml。
MCP_PROMPT_DEFAULTS_FILENAME = "mcp_prompt_defaults.yaml"

# mtime 缓存：(mtime, 解析结果)；文件未变不重复读盘
_mcp_prompt_defaults_cache: tuple[float, dict] | None = None


def mcp_prompt_defaults_path() -> str:
    """软件自带的 MCP 提示词默认文件路径（repo 根 config/ 下）。"""
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(repo_root, "config", MCP_PROMPT_DEFAULTS_FILENAME)


def load_mcp_prompt_defaults() -> dict[str, dict]:
    """读 config/mcp_prompt_defaults.yaml → ``{mcp名: {label, applies, prompt}}``。

    失败/缺文件返回 ``{}``（调用方各自兜底，如 user_tool 的 FALLBACK 描述）。
    按 mtime 缓存，文件改动后下次调用即生效。
    """
    global _mcp_prompt_defaults_cache
    path = mcp_prompt_defaults_path()
    try:
        mtime = os.path.getmtime(path)
    except Exception:
        return {}
    if _mcp_prompt_defaults_cache is not None and _mcp_prompt_defaults_cache[0] == mtime:
        return _mcp_prompt_defaults_cache[1]
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except Exception:
        return {}
    out: dict[str, dict] = {}
    if isinstance(data, dict):
        for name, item in data.items():
            if isinstance(item, dict) and isinstance(item.get("prompt"), str):
                out[str(name)] = {
                    "label": str(item.get("label") or name),
                    "applies": str(item.get("applies") or ""),
                    "prompt": item["prompt"],
                }
    _mcp_prompt_defaults_cache = (mtime, out)
    return out


def resolve_mcp_prompt(name: str, cfg: AIProjectConfig | None = None) -> str:
    """某内建 MCP 的生效提示词：每项目覆写（settings.yaml ``mcp_prompts``）优先，
    否则软件默认（config/mcp_prompt_defaults.yaml）。两者皆空返回空串。"""
    override = ""
    if cfg is not None:
        prompts = getattr(cfg, "mcp_prompts", None)
        if isinstance(prompts, dict):
            v = prompts.get(name)
            if isinstance(v, str):
                override = v.strip()
    if override:
        return override
    entry = load_mcp_prompt_defaults().get(name) or {}
    return str(entry.get("prompt") or "").strip()


def resolved_mcp_prompts(cfg: AIProjectConfig | None = None) -> dict[str, str]:
    """全部内建 MCP 的生效提示词（覆写 > 默认；空文本剔除）。

    键序 = 默认文件的声明序 + 仅存在于覆写里的名字追加在后，供系统提示词按稳定
    顺序注入。「user」的文本由 client.py 作为 confirm 工具描述消费（不进系统
    提示词），但此处一并返回，ClaudeConfig.mcp_prompts 统一携带。
    """
    names: list[str] = list(load_mcp_prompt_defaults().keys())
    for extra_name in (getattr(cfg, "mcp_prompts", None) or {}):
        if extra_name not in names:
            names.append(extra_name)
    out: dict[str, str] = {}
    for n in names:
        text = resolve_mcp_prompt(n, cfg)
        if text:
            out[n] = text
    return out


# ———— 预设管理 ————
# 内置预设：各自是「字段子集」覆盖值（作用于当前配置上）
BUILTIN_PRESETS: dict[str, dict] = {
    "claude_code": {
        "permission_mode": "acceptEdits",
        "strict": True,
        "allowed_tools": list(DEFAULT_ALLOWED_TOOLS),
        "effort": "medium",
    },
    "claude_think": {
        "model": "sonnet",
        "thinking": True,
        "max_thinking_tokens": 8192,
        "effort": "high",
        "allowed_tools": list(DEFAULT_ALLOWED_TOOLS),
    },
    "claude_write": {
        "permission_mode": "bypassPermissions",
        "strict": True,
        "thinking": False,
        "allowed_tools": list(DEFAULT_ALLOWED_TOOLS),
    },
    "claude_vision": {
        "model": "sonnet",
        "allowed_tools": ["Read", "Write", "Edit", "Glob", "Grep", "WebFetch", "WebSearch"],
    },
}


def _shared_dir() -> str:
    """共享 .worknode/ 目录（repo 根，对齐 Key Design Decision #5）。"""
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(repo_root, ".worknode")


def presets_path() -> str:
    """应用级共享预设文件路径。"""
    return os.path.join(_shared_dir(), PRESETS_FILENAME)


def load_presets() -> dict:
    """加载全部预设（内置 + 用户定义）。内置永不丢失，用户定义可覆盖同名。"""
    presets = dict(BUILTIN_PRESETS)
    path = presets_path()
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                user = yaml.safe_load(f) or {}
            if isinstance(user, dict):
                presets.update(user)
    except Exception:
        pass
    return presets


def save_presets(presets: dict) -> str:
    """保存用户自定义预设（只写内置之外的，内置由代码维护）。写回完整清单亦可。"""
    path = presets_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    user_only = {k: v for k, v in presets.items() if k not in BUILTIN_PRESETS}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        yaml.safe_dump(user_only, f, allow_unicode=True, sort_keys=False)
    os.replace(tmp, path)
    return path


def list_presets() -> list[str]:
    """按名称列出全部预设（内置 + 用户）。"""
    return list(load_presets().keys())


def apply_preset(name: str, cfg: AIProjectConfig | None = None) -> AIProjectConfig:
    """把预设覆盖到（当前或新的基默认）配置上，返回新配置。"""
    base = cfg if cfg is not None else default_config()
    preset = load_presets().get(name)
    if not preset:
        return base
    return from_dict(merge_config(asdict(base), preset))


def save_as_preset(name: str, cfg: AIProjectConfig) -> str:
    """把当前配置存为命名预设（合并到现有清单）。"""
    presets = load_presets()
    presets[name] = to_dict(cfg)
    return save_presets(presets)


# ———— 环境变量辅助 ————
def is_sensitive_env_key(key: str) -> bool:
    """键名含 TOKEN/SECRET/PASSWORD/API_KEY/AUTH → 敏感，UI 默认密码框。"""
    return bool(_SENSITIVE_ENV_KEY_RE.search(key or ""))


def env_dict(cfg: AIProjectConfig) -> dict[str, str]:
    """配置 env_vars → {key: value}（合并重复 key，后者覆盖）。"""
    out: dict[str, str] = {}
    for item in cfg.env_vars or []:
        if isinstance(item, dict) and item.get("key"):
            out[str(item["key"])] = str(item.get("value", ""))
    return out


def compute_cost(usage: dict, cfg: AIProjectConfig | None = None, fallback: float | None = None) -> float | None:
    """按配置的单价计算 usage 费用（USD）。

    usage 键：input_tokens / output_tokens / cache_read_tokens / cache_creation_tokens。
    cfg 任一单价字段皆未配置 → 返回 fallback（网关上报的 total_cost_usd）；
    配置了哪怕一项，就按配置逐项累加（未配置的项按 0 计，不混用网关数据）。
    """
    if cfg is None or all(
        p is None
        for p in (cfg.price_input_per_m, cfg.price_output_per_m,
                  cfg.price_cache_read_per_m, cfg.price_cache_write_per_m)
    ):
        return fallback
    inp = usage.get("input_tokens", 0) or 0
    out = usage.get("output_tokens", 0) or 0
    cr = usage.get("cache_read_tokens", 0) or 0
    cc = usage.get("cache_creation_tokens", 0) or 0
    cost = 0.0
    if cfg.price_input_per_m is not None:
        cost += inp * cfg.price_input_per_m / 1e6
    if cfg.price_output_per_m is not None:
        cost += out * cfg.price_output_per_m / 1e6
    if cfg.price_cache_read_per_m is not None:
        cost += cr * cfg.price_cache_read_per_m / 1e6
    if cfg.price_cache_write_per_m is not None:
        cost += cc * cfg.price_cache_write_per_m / 1e6
    return cost


# ———— 技能辅助 ————
def _clean_skill_desc(desc: str) -> str:
    """把 SKILL.md 里取到的描述清理成一行简述（去标题/块引用/首尾引号/尾部列表符）。"""
    import re
    d = (desc or "").strip()
    if not d:
        return "（无描述）"
    d = re.sub(r"^\s*#{1,6}\s*", "", d)   # 前导 Markdown 标题
    d = re.sub(r"^\s*>\s*", "", d)        # 块引用
    d = re.sub(r"\s*-\s*$", "", d)        # 尾部列表符
    d = d.strip('"\'，。,. ')             # 首尾引号与中文标点
    return d[:120] or "（无描述）"


def ensure_skills_registered(skill_path: str) -> None:
    """把 skill_path 下的技能注册到全局 SkillRegistry（供 client.py 注入提示词）。

    main.py 启动时调用一次即可；可重复调用（同名覆盖、幂等）。skill_path 缺失/
    目录不存在则静默跳过，不影响现有调用。
    """
    from core.ai_module.skills import get_skill_registry
    try:
        if skill_path and os.path.isdir(skill_path):
            get_skill_registry().register_dir(skill_path)
    except Exception:
        pass


def get_skill_catalog(skill_path: str) -> list[dict]:
    """列出 skill_path 下全部技能的 {name, description, source} 目录。

    与 ensure_skills_registered 用同一套注册逻辑（register_dir 读 SKILL.md
    frontmatter/首行做简述），保证「列出的技能」=「真正能注入提示词的技能」。
    """
    from core.ai_module.skills import SkillRegistry
    reg = SkillRegistry()
    try:
        if skill_path and os.path.isdir(skill_path):
            reg.register_dir(skill_path)
    except Exception:
        pass
    return [
        {"name": s["name"], "description": _clean_skill_desc(s.get("description")), "source": s.get("source")}
        for s in reg.list_skills()
    ]


# ———— 连接状态监测 ————
def resolve_endpoint(cfg: AIProjectConfig, default: str | None = None) -> str:
    """从配置 env 或系统 settings.json env 解析 ANTHROPIC_BASE_URL。

    优先级：项目配置 env_vars → 系统 ~/.claude/settings.json 的 env 块 → default。
    """
    from core.ai_module.options_builder import _user_settings_env

    project_env = env_dict(cfg)
    endpoint = project_env.get("ANTHROPIC_BASE_URL")
    if endpoint:
        return endpoint
    system_env = _user_settings_env()
    endpoint = system_env.get("ANTHROPIC_BASE_URL")
    if endpoint:
        return endpoint
    return default or ""


def ping_endpoint(base_url: str, timeout: float = 3.0) -> tuple[bool, float, str]:
    """探测端点可达性，返回 (ok, latency_ms, detail)。

    ok=True 表示网络可达（即使返回 401/403/404 也算可达——网关在响应）；
    只有连接错误/超时才算不可达。延时按响应耗时估计。

    证书说明（勿回退）：内部/自建网关（如 ``https://webapp.hoperun.com:9015``）常用
    内网 CA 或自签证书，系统标准信任库验不过 → ``requests.get`` 抛
    ``SSLCertVerificationError`` 被误判成「不可达」（服务器明明在）。可达性探测只在
    「服务器有没有任何 HTTP 响应」，不校验证书——故传 ``verify=False`` 并抑制
    InsecureRequestWarning。**仅影响本探测**（真实 SDK 流量仍走各自 TLS 配置），
    不会因探测宽容而把 AI 流量放进非 TLS 环境。
    """
    import warnings

    import requests

    base_url = (base_url or "").strip().rstrip("/")
    if not base_url:
        return False, 0.0, "未配置 ANTHROPIC_BASE_URL"
    try:
        start = time.monotonic()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # 抑制 verify=False 的 InsecureRequestWarning
            resp = requests.get(base_url + "/", timeout=timeout, allow_redirects=True, verify=False)
        ms = (time.monotonic() - start) * 1000
        return True, ms, f"HTTP {resp.status_code}"
    except Exception as e:  # noqa: BLE001
        return False, 0.0, str(e)[:160]


# ———— 映射到 run_ai 的 ClaudeConfig 新增字段 ————
def build_ai_config_extra(cfg: AIProjectConfig) -> dict:
    """生成 run_ai 需要的 ClaudeConfig **新增**字段 kwargs。

    只返回 run_ai 目前显式透传之外的新字段（model/allowed_tools/max_turns/
    permission_mode/strict 由 run_ai 现有参数传递，避免重复键冲突）。
    """
    return {
        "fallback_model": cfg.fallback_model or None,
        "tier_models": cfg.tier_models or None,
        "disallowed_tools": cfg.disallowed_tools or None,
        "permission_prompt_tool_name": cfg.permission_prompt_tool_name or None,
        "system_prompt_preset": cfg.system_prompt_preset,
        "skills": cfg.skills or None,
        "skill_descriptions": cfg.skill_descriptions or None,
        "mcp_servers": cfg.mcp_servers or None,
        "enable_hypium": cfg.enable_hypium,
        "enable_user_tool": cfg.enable_user_tool,
        "mcp_prompts": cfg.mcp_prompts or None,
        "add_dirs": cfg.add_dirs or None,
        "add_dirs_note": cfg.add_dirs_note or None,
        "env_vars": cfg.env_vars or None,
        "max_budget_usd": cfg.max_budget_usd,
        "continue_conversation": cfg.continue_conversation,
        "max_thinking_tokens": cfg.max_thinking_tokens,
        "thinking": cfg.thinking,
        "effort": cfg.effort or None,
        "session_store_flush": cfg.session_store_flush or None,
        "output_format": cfg.output_format,
    }
