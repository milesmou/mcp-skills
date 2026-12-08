# Code MCP Skills

面向编码工作的技能集合，覆盖工程工具管理和跨 Agent 任务接续。

## agent-install-root

[agent-install-root](agent-install-root/SKILL.md) 将 Skill 默认安装到用户级 `~/.agents/skills/`。每个 MCP 默认在 `~/.agents/mcp/<server-name>/` 保存一份原件或远程连接说明，并在本机可用的 Codex、Claude Code、Antigravity 和 DeepSeek Harness 中分别注册和验证。明确要求项目级时使用项目根目录的 `.agent/` 存放原件。本项目通过 [AGENTS.md](AGENTS.md) 引入该约定。

## agent-handoff

[agent-handoff](agent-handoff/SKILL.md) 从当前项目的 Codex、Claude Code、Antigravity 和 DeepSeek Harness 本地记录中提取最后一轮，核对工作区后继续未完成的任务。也可指定会话 ID、本地日志或 Markdown、纯文本导出。

## toolbox-skill

[toolbox-skill](toolbox-skill/SKILL.md) 把所有便携式命令行工具集中安装到一个共享目录，先用先查、缺失再下载，多个工程复用同一份可执行文件，避免每个工程各自往临时目录下载一份缓存；同时支持本机应用位置缓存（不自动下载，询问时先校验缓存路径，失效或未缓存则自动在本机寻找并更新缓存）。附带 `toolbox` 命令行工具、内置 recipe 与项目清单同步。
