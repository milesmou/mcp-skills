---
name: agent-install-root
description: 安装或更新 Skill、MCP 时使用。Skill 默认放在 ~/.agents/skills/，MCP 原件默认放在 ~/.agents/mcp/ 并为 Codex、Claude Code、Antigravity、DeepSeek Harness 注册同一份服务。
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

1. 每个 MCP 只保留一份共享原件，默认使用 `~/.agents/mcp/<server-name>/`。本地服务按上游支持的方式把源码或发行包、启动入口及专用依赖装到该目录，可复用现有 Node、Python 等运行时。npm、Python 等包使用该目录下的本地安装或独立环境。远程服务在该目录记录来源、传输方式和非敏感端点。凭据使用各客户端支持的环境变量引用或凭据存储。
2. 用户未限定 Agent 时，在同一次安装中为本机已安装或已配置的 Codex、Claude Code、Antigravity、DeepSeek Harness 分别注册。用户明确限定 Agent 或作用域时按其要求执行。各客户端使用各自的原生配置，本地服务的 `command` 或 `args` 使用共享安装入口的绝对路径，远程服务复用同一个端点。服务需要固定工作目录时，用客户端支持的 `cwd`，或者通过共享目录里的启动脚本设置工作目录。有既有注册时按名称和来源核对后合并或更新，保留其他服务及设置。
3. 按客户端逐一验证注册，再检查连接和工具发现。遇到缺少客户端、profile、认证或传输支持时，继续处理其他客户端，并逐一说明原件位置、注册与连接状态以及待处理原因。

## 客户端发现和注册

| 客户端 | Skill 发现方式 | MCP 注册方式 |
| --- | --- | --- |
| Codex | 用户级直接读取 `~/.agents/skills/`，项目级用 `<project>/.agents/skills/`，每项链接至原件 | 用户级在 `~/.codex/config.toml`（设置 `CODEX_HOME` 时以实际目录为准）合并 `[mcp_servers.<name>]`。stdio 用 `command` 和 `args`，Streamable HTTP 用 `url`。项目级写入受信项目的 `.codex/config.toml`。用 `codex mcp list` 核对，再在会话中检查工具。 [Skill](https://learn.chatgpt.com/docs/build-skills) · [MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) |
| Claude Code | 用户级用 `~/.claude/skills/`，项目级用 `<project>/.claude/skills/`，每项链接至原件 | stdio 用 `claude mcp add --scope user --transport stdio <name> -- <command> [args...]`，Streamable HTTP 用 `claude mcp add --scope user --transport http <name> <url>`。项目级用项目根目录的 `.mcp.json`。用 `claude mcp get <name>` 或 `/mcp` 检查。 [Skill](https://code.claude.com/docs/en/skills) · [MCP](https://code.claude.com/docs/en/mcp) |
| Antigravity | 在 `~/.gemini/config/skills.json` 的 `entries` 中加入 `~/.agents/skills/` 的绝对路径。项目级先验证原生兼容的 `.agent/skills/`，需要时用项目的 `.agents/skills.json` 指向原件 | 在用户级 `~/.gemini/config/mcp_config.json` 的 `mcpServers` 下合并服务，stdio 用 `command` 和 `args`，Streamable HTTP 用 `serverUrl`。项目级用 `.agents/mcp_config.json`。IDE 可通过 `MCP Servers → Manage MCP Servers → View raw config` 确认实际路径，注册后在管理界面或 CLI 的 `/mcp` 检查连接与工具。 [Skill](https://antigravity.google/docs/customization-discovery/#discovery-manifests) · [MCP](https://antigravity.google/docs/mcp/) |
| DeepSeek Harness | 用户级可复用 `~/.agents/skills/`，项目级用 `.dsh/skills/` 或 `.agents/skills/`。也可通过 Skill 文件系统提供器的 `customSkillDirs` 指向原件目录 | 在用户实际使用的 profile 中持久化注册。已有 MCP Manager 时，通过 Settings 增加单条服务。否则使用 profile 的插件配置注册 `@deepseek-ai/dsh-mcp-client`，设置 `serverName` 及 `transport`，stdio 配 `command`、`args`，`streamable-http` 配 `url`。确认该 profile 的作用范围，再检查 `mcp__<name>__<tool>` 是否可用。 [Skill](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills) · [MCP Manager](https://github.com/deepseek-ai/deepseek-harness/tree/master/packages/mcp/mcp-manager) · [MCP Client](https://github.com/deepseek-ai/deepseek-harness/tree/master/packages/mcp/mcp-client) |

其他 Agent 先确认其当前版本支持的发现和注册机制，再应用相同的目录约定。
