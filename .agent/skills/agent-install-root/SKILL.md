---
name: agent-install-root
description: 为项目安装或更新 Skill 和 MCP 时，将 Skill 文件、项目专用 MCP 服务及来源记录统一放入项目根目录的 .agent，并按目标 Agent 注册和验证。
---

# 项目内安装 Skill 和 MCP

先定位用户要安装的项目根目录。以下路径均相对于该项目。用户明确指定其他安装位置或作用域时，遵循用户指定的位置和作用域。

| 安装对象 | 项目内位置 |
| --- | --- |
| Skill | `.agent/skills/<skill-name>/SKILL.md`，随附脚本和资源保留原目录结构 |
| 本地 MCP | `.agent/mcp/<server-name>/`，存放项目专用的服务文件、锁文件或启动入口 |
| 远程 MCP | `.agent/mcp/<server-name>/`，存放不含凭据的连接说明或配置模板 |

## 安装 Skill

1. 按 Skill 的 frontmatter 确认名称。用支持自定义目标路径的安装方式将整个 Skill 放进 `.agent/skills/<skill-name>/`。更新时保留已有本地修改。安装后检查 `SKILL.md` 和引用的资源。
2. 需要出现在 Agent 技能列表时，先用其支持的自定义目录或原生发现路径。需要桥接时，只在原生目录下为这一项 Skill 建立指向 `.agent` 原件的目录链接。Windows 可用 Junction，其他平台可用相对符号链接。已有同名路径时先核对目标，避免覆盖其他安装。Junction 的绝对目标仅限本机使用。
3. 验证 Agent 能列出并加载该 Skill。若客户端版本无法识别链接，保留原件，从项目规则中指引 Agent 按路径读 `SKILL.md`，并如实报告使用方式。

## 安装 MCP

1. 本地服务使用支持项目目录的安装方式，把项目专用文件和依赖留在对应的 `.agent/mcp/<server-name>/`。通过现有系统或共享的 Node、Python 等运行时启动。远程服务记录源、传输方式和非敏感地址。凭据使用客户端支持的环境变量引用或凭据存储。
2. 在目标 Agent 的原生配置中合并这一条注册，保留其他服务和设置。本地服务的启动入口指向 `.agent` 里的文件。填写路径前确认该客户端如何解析相对路径和工作目录。原生配置留在客户端实际读取的位置。
3. 从目标项目验证服务已注册，并在可访问时验证连接和工具清单。区分文件已就位、已注册和已连通。受版本、权限或作用域限制时，报告具体状态。

## 客户端发现和注册

| 客户端 | Skill 发现位置 | MCP 注册位置 |
| --- | --- | --- |
| Codex | `.agents/skills/<skill-name>/` | 受信项目的 `.codex/config.toml`，使用 `mcp_servers`。 [Skill](https://developers.openai.com/api/reference/cli) · [项目配置](https://learn.chatgpt.com/docs/config-file/config-basic) |
| Claude Code | `.claude/skills/<skill-name>/` | 项目根目录的 `.mcp.json`，使用 `mcpServers`。 [Skill](https://code.claude.com/docs/en/skills) · [MCP](https://code.claude.com/docs/en/mcp#project-scope) |
| Antigravity | 先验证原生兼容的 `.agent/skills/`。需要桥接时用 `.agents/skills/` | 项目的 `.agents/mcp_config.json`。 [Skill](https://antigravity.google/docs/ide/skills/) · [MCP](https://antigravity.google/docs/mcp) |
| DeepSeek Harness | 项目的 `.dsh/skills/`、`.agents/skills/`，或配置 Skill 文件系统提供器的 `customSkillDirs` | 通过当前 profile 的 MCP 客户端插件注册。安装包可留在 `.agent/mcp/`，启用前核对 profile 是否隔离，因为注册可能影响同 profile 的其他会话。 [Skill](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills) · [MCP](https://deepseek-harness.github.io/deepseek-harness/en/develop/practice/dynamic-cordis) |

其他 Agent 先确认其当前版本支持的发现和注册机制，再应用相同的项目目录约定。
