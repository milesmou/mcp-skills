---
name: agent-install-root
description: 安装或更新 Skill 和 MCP 时默认使用用户主目录的 .agent。明确要求项目级时使用项目根目录的 .agent。按目标 Agent 注册并验证。
---

# 安装 Skill 和 MCP

未指定作用域时，使用用户级安装，原件统一放在 `~/.agent/`。Windows 的 `~` 指当前账户的用户配置文件目录。只有用户明确要求项目级安装时，才用目标项目根目录下的 `.agent/`。用户明确指定其他安装路径时以该路径为准。安装当前技能也遵循同一约定。

| 安装对象 | 用户级原件 | 明确指定项目级时 |
| --- | --- | --- |
| Skill | `~/.agent/skills/<skill-name>/` | `<project>/.agent/skills/<skill-name>/` |
| 本地 MCP | `~/.agent/mcp/<server-name>/` | `<project>/.agent/mcp/<server-name>/` |
| 远程 MCP 连接说明或模板 | `~/.agent/mcp/<server-name>/` | `<project>/.agent/mcp/<server-name>/` |

## 安装 Skill

1. 按 Skill 的 frontmatter 确认名称。用支持自定义目标路径的安装方式，将整个 Skill 放进约定的 `.agent/skills/<skill-name>/`，保留脚本与资源的相对路径。调用安装器时显式传入目标，避免落入客户端默认目录。更新时保留已有本地修改。安装后检查 `SKILL.md` 和引用的资源。
2. 需要出现在 Agent 技能列表时，先用其支持的自定义目录或原生发现路径。需要桥接时，只在原生目录下为这一项 Skill 建立指向 `.agent` 原件的目录链接。Windows 可用 Junction，其他平台可用相对符号链接。已有同名路径时先核对目标，避免覆盖其他安装。Junction 的绝对目标仅限本机使用。
3. 验证 Agent 能列出并加载该 Skill。若客户端版本无法识别链接，优先改用其自定义目录；仍无法发现时保留原件，并说明可按完整路径加载 `SKILL.md`。

## 安装 MCP

1. 本地服务使用支持指定目录的安装方式，把服务文件和专用依赖留在对应的 `.agent/mcp/<server-name>/`。通过现有系统或共享的 Node、Python 等运行时启动。远程服务记录来源、传输方式和非敏感地址。凭据使用客户端支持的环境变量引用或凭据存储。
2. 在目标 Agent 的原生配置中合并这一条注册，保留其他服务和设置。本地服务的启动入口指向 `.agent` 里的文件。填写路径前确认该客户端如何解析相对路径和工作目录。原生配置留在客户端实际读取的位置。
3. 从目标 Agent 验证服务在指定作用域已注册，并在可访问时验证连接和工具清单。区分文件已就位、已注册和已连通。受版本、权限或作用域限制时，报告具体状态。

## 客户端发现和注册

| 客户端 | Skill 发现方式 | MCP 注册方式 |
| --- | --- | --- |
| Codex | 用户级用 `~/.agents/skills/`，项目级用 `<project>/.agents/skills/`，每项链接至原件 | 用户级用 `~/.codex/config.toml`，项目级用受信项目的 `.codex/config.toml`，使用 `mcp_servers`。 [Skill](https://learn.chatgpt.com/docs/build-skills) · [配置](https://learn.chatgpt.com/docs/config-file/config-basic) |
| Claude Code | 用户级用 `~/.claude/skills/`，项目级用 `<project>/.claude/skills/`，每项链接至原件 | 用户级用 `claude mcp add --scope user`；项目级用项目根目录的 `.mcp.json`。 [Skill](https://code.claude.com/docs/en/skills) · [MCP](https://code.claude.com/docs/en/mcp#project-scope) |
| Antigravity | 在 `~/.gemini/config/skills.json` 的 `entries` 中加入 `~/.agent/skills/` 的绝对路径。项目级先验证原生兼容的 `.agent/skills/`，需要时用项目的 `.agents/skills.json` 指向原件 | 用户级用 `~/.gemini/config/mcp_config.json`，项目级用 `.agents/mcp_config.json`。 [Skill](https://antigravity.google/docs/customization-discovery/#discovery-manifests) · [MCP](https://antigravity.google/docs/mcp) |
| DeepSeek Harness | 用户级可复用 `~/.agents/skills/` 的逐项链接，项目级用 `.dsh/skills/` 或 `.agents/skills/`。也可通过 Skill 文件系统提供器的 `customSkillDirs` 指向原件目录 | 通过 MCP 客户端插件在目标 profile 注册。要求项目隔离时核对该 profile 的应用范围。 [Skill](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills) · [MCP](https://deepseek-harness.github.io/deepseek-harness/en/develop/practice/dynamic-cordis) |

其他 Agent 先确认其当前版本支持的发现和注册机制，再应用相同的目录约定。
