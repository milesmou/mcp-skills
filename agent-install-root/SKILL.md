---
name: agent-install-root
description: 安装或更新 Skill 时默认使用用户级 ~/.agents/skills/，MCP 原件或连接说明默认放在 ~/.agents/mcp/。按目标 Agent 注册并验证。
---

# 安装 Skill 和 MCP

未指定作用域时，所有 Skill（包括本 Skill）默认安装到用户级 `~/.agents/skills/`，MCP 原件或连接说明默认放在 `~/.agents/mcp/`。Windows 的 `~` 指当前账户的用户配置文件目录。只有用户明确要求项目级安装时，才使用下表中的项目级目录。用户明确指定其他安装路径时，以指定路径为准。

| 安装对象 | 用户级原件 | 明确指定项目级时 |
| --- | --- | --- |
| Skill | `~/.agents/skills/<skill-name>/` | `<project>/.agent/skills/<skill-name>/` |
| 本地 MCP | `~/.agents/mcp/<server-name>/` | `<project>/.agent/mcp/<server-name>/` |
| 远程 MCP 连接说明或模板 | `~/.agents/mcp/<server-name>/` | `<project>/.agent/mcp/<server-name>/` |

## 安装 Skill

1. 按 Skill 的 frontmatter 确认名称。把整个 Skill 安装到上表对应目录，保留脚本与资源的相对路径。用 `skill-installer` 做用户级安装时，显式传入 `--dest`，值为 `~/.agents/skills/` 展开后的绝对路径。更新时保留已有本地修改，并核对现有目录链接的实际目标。若用户级入口仍指向旧位置，把原件迁入新的默认目录，并保留其他客户端正在使用的发现入口。安装后检查 `SKILL.md` 和引用的资源。
2. 目标 Agent 若已能直接发现原件，使用同一目录。否则注册自定义目录，或在客户端原生发现目录下为该 Skill 建立指向原件的目录链接。Windows 可用 Junction，其他平台可用相对符号链接。已有同名路径时先核对目标，避免覆盖其他安装。Junction 的绝对目标仅限本机使用。
3. 验证 Agent 能列出并加载该 Skill。若客户端版本无法识别链接，优先改用其自定义目录；仍无法发现时保留原件，并说明可按完整路径加载 `SKILL.md`。

## 安装 MCP

1. 按上表选择 MCP 目录。本地服务使用支持指定目录的安装方式，把服务文件和专用依赖放入该目录，通过现有系统或共享的 Node、Python 等运行时启动。远程服务在该目录记录来源、传输方式和非敏感地址。凭据使用客户端支持的环境变量引用或凭据存储。
2. 在目标 Agent 的原生配置中合并这一条注册，保留其他服务和设置。本地服务的启动入口指向实际安装目录里的文件。填写路径前确认该客户端如何解析相对路径和工作目录。原生配置留在客户端实际读取的位置。
3. 从目标 Agent 验证服务在指定作用域已注册，并在可访问时验证连接和工具清单。区分文件已就位、已注册和已连通。受版本、权限或作用域限制时，报告具体状态。

## 客户端发现和注册

| 客户端 | Skill 发现方式 | MCP 注册方式 |
| --- | --- | --- |
| Codex | 用户级直接读取 `~/.agents/skills/`，项目级用 `<project>/.agents/skills/`，每项链接至原件 | 用户级用 `~/.codex/config.toml`，项目级用受信项目的 `.codex/config.toml`，使用 `mcp_servers`。 [Skill](https://learn.chatgpt.com/docs/build-skills) · [配置](https://learn.chatgpt.com/docs/config-file/config-basic) |
| Claude Code | 用户级用 `~/.claude/skills/`，项目级用 `<project>/.claude/skills/`，每项链接至原件 | 用户级用 `claude mcp add --scope user`；项目级用项目根目录的 `.mcp.json`。 [Skill](https://code.claude.com/docs/en/skills) · [MCP](https://code.claude.com/docs/en/mcp#project-scope) |
| Antigravity | 在 `~/.gemini/config/skills.json` 的 `entries` 中加入 `~/.agents/skills/` 的绝对路径。项目级先验证原生兼容的 `.agent/skills/`，需要时用项目的 `.agents/skills.json` 指向原件 | 用户级用 `~/.gemini/config/mcp_config.json`，项目级用 `.agents/mcp_config.json`。 [Skill](https://antigravity.google/docs/customization-discovery/#discovery-manifests) · [MCP](https://antigravity.google/docs/mcp) |
| DeepSeek Harness | 用户级可复用 `~/.agents/skills/`，项目级用 `.dsh/skills/` 或 `.agents/skills/`。也可通过 Skill 文件系统提供器的 `customSkillDirs` 指向原件目录 | 通过 MCP 客户端插件在目标 profile 注册。要求项目隔离时核对该 profile 的应用范围。 [Skill](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills) · [MCP](https://deepseek-harness.github.io/deepseek-harness/en/develop/practice/dynamic-cordis) |

其他 Agent 先确认其当前版本支持的发现和注册机制，再应用相同的目录约定。
