---
name: toolbox
description: 命令行工具（CLI）与本机应用定位的统一入口。凡是查找、确认是否已安装、下载、安装、升级、运行或定位任何外部命令行工具，或定位本机桌面应用（如 Photoshop、Spine、CocosDashboard、Chrome、Blender 等），都必须先使用本技能。CLI 工具规则：先查工程根目录 .env.local，没有或不可用再 toolbox list/find/path，仍缺失再 ensure/get，外部找到后写回 .env.local；不要先扫 PATH、项目目录或往临时目录下载。本机应用规则：绝不自动下载，只通过 toolbox app path 校验缓存路径，有效直接返回，失效或未缓存则自动在本机寻找并更新缓存。哪个工程用到本技能，就在该工程根目录 AGENTS.md 自动补上工具查找规范。
---

# Toolbox — 工程工具共享目录

把所有独立命令行工具集中到**同一个共享目录**：用时先查找，缺失再下载。多个工程复用同一份可执行文件，不再各自往临时目录或 `node_modules` 里放一份。
同时统一缓存**本机应用**（桌面软件/GUI 程序）的安装位置：**不自动下载**，只记录路径；每次询问先校验缓存路径是否有效，有效直接返回，失效或未缓存则自动在本机寻找并更新缓存。

## 触发条件（命中任一，必须先加载并查询工具箱）

- 用户提到**任何外部命令行工具/命令名**，或问它有没有装、版本多少、在哪、怎么用。
- 需要查找、启动或确认**本机已安装应用**的位置（如 `CocosDashboard`、`Photoshop`、`Spine`、`Blender`、`Chrome` 等）。
- 出现 `command not found`、`不是内部或外部命令`、`找不到命令`、`PATH` 里没有等报错或说法。
- 需要下载、安装、升级、卸载工具，或往项目里引入新的 CLI。
- 构建、打包、测试、反编译等流程需要 `apktool`、`jadx`、`rg`、`jq`、`protoc` 这类工具。
- 你准备直接在 PATH、项目目录、临时目录里找工具或下载工具。

固定执行顺序：先补工程根目录 `AGENTS.md` → 读该工程 `.env.local` → `list` → `find` → `path`（已有，缺失时自动回退系统 PATH）→ `ensure` / `get`（toolbox 与系统 PATH 都没有时才装）→ 把找到的路径写回 `.env.local`。**不要凭印象跳过工具箱检查；系统 PATH 中已有的工具不会再重复装入 toolbox，除非显式指定版本或加 `--force`。**

本机应用执行顺序：直接调用 `toolbox app path <应用名>`（或 `toolbox --json app path <应用名>`）→ 先校验 `index.json` 中的缓存路径 → 路径有效直接返回；路径失效或尚未缓存时自动在本机寻找并写回缓存；若本机未找到则提示用户或由 `toolbox app add <应用名> <路径>` 手动登记，**绝不自动下载应用**。

不适用：只是修改业务代码、完全不涉及外部命令时，不必加载。

## 工程根目录 Agents 文档（触发即补充）

哪个工程用到了 toolbox，就在**该工程根目录**的 Agents 文档里补上依赖工具规范。这是查找或安装工具之前的必做步骤，不要只把规范留在本技能里。

1. 文档固定为工程根目录的 `AGENTS.md`。已有则在原文件上补充；没有则创建。不要写到子目录，也不要另起一个不同文件名。
2. 文中还没有标题 `依赖工具（.env.local）` 时，在文末原样追加下面这一节，不改已有内容，也不重复追加。
3. 确认根目录 `.gitignore` 包含 `.env.local`。已有 `.gitignore` 则只追加缺失的这一行；没有则新建只含这一行的 `.gitignore`。`.env.local` 不提交版本库。

追加内容：

```markdown
## 依赖工具（.env.local）

本工程维护一份根目录 `.env.local`，且不提交版本库。寻找依赖工具时优先查看 `.env.local`；没有记录，或记录的路径不存在、不可执行时，才去外部查找。外部查找成功后，把可用的绝对路径写回 `.env.local` 缓存，供下次优先使用。
```

## 依赖工具查找顺序

在已触发 toolbox 的工程里定位命令行工具时按此顺序，不要跳过 `.env.local`：

1. 读工程根目录 `.env.local`。键为工具名（只用字母、数字和下划线，建议大写），值为可执行文件绝对路径，例如 `RG=D:\toolbox\ripgrep-15.0.0\rg.exe`。路径存在且可执行则直接使用。
2. 没有该键，或路径缺失、不可执行时，才外部查找：`list` → `find` → `path`（含系统 PATH 回退）→ `ensure` / `get`。
3. 外部查找成功后，把 `工具名=绝对路径` 写回 `.env.local`（同名键则更新）。二进制仍只放在共享目录，不放进工程。

## 核心规则

1. 所有工具只装到共享目录 `TOOLBOX_HOME`：
   - **Windows（默认）**：`D:\toolbox`（仅当 D 盘存在且为本地硬盘时）。D 盘不存在，或不是硬盘（可移动盘、光驱、网络盘等）时，改用 `%USERPROFILE%\.toolbox`。
   - macOS / Linux：`~/.local/share/toolbox`
   - 可用环境变量 `TOOLBOX_HOME` 或命令行 `--home` 覆盖；设成 `TOOLBOX_HOME=auto` 可强制按当前机器自动解析（同样优先 `D:\toolbox`，否则用户主目录）。
2. **绝不要**把工具下载或解压到工程目录、`node_modules`、`.venv`、`tmp`、`%TEMP%` 等工程/临时目录。
3. 用工具前先查工程根目录 `.env.local`；没有或不可用时再 `list` / `find` / `path`；仍然缺失才 `ensure` / `get`。外部找到后把绝对路径写回 `.env.local`。
4. 项目里只保留一份工具清单（如 `.toolbox`），**不放二进制**；二进制统一在共享目录。
5. **系统 PATH 去重**：安装前先用 `shutil.which` 探测系统 PATH（含 recipe 的 exe 别名，如 `ripgrep`→`rg`）。命中则默认**跳过安装**并提示，避免与系统版本重复；加 `--force` 可强制装入。`toolbox path` 在 toolbox 中未命中时会自动回退返回系统 PATH 中的路径；显式指定版本（如 `ensure protoc@25.1`）时不跳过，尊重精确版本请求。
6. **未登记工具自动收编**：`list` / `find` / `path` / `doctor`（以及 `gc` / `repair`）扫描工具目录时，一旦发现磁盘上存在但 `index.json` 未登记的工具，会**立即写入索引完成登记**（`source: (discovered)`，并计算 `exe_sha256`），不再需要手动 `repair`；仅在目录内有多个候选、无法确定可执行文件时才会跳过（避免误认 SDK/大目录）。

## 目录结构

```text
<TOOLBOX_HOME>/
  <名称>-<版本>/  # 独立工具按版本分目录（如 gradle-8.13、protoc-25.1）；同一工具可保留多个版本
  AndroidSdk/    # 工具集/SDK 类，整体一个目录，不带版本号
  index.json     # 索引：名称、版本、路径、sha256、来源
  recipes.json   # 可选：用户自定义 recipe，覆盖内置
```

独立工具目录一律带版本号（`<名称>-<版本>`），便于同一工具多版本共存；工具集/SDK 类目录（如 `AndroidSdk`）不带版本号，整体保留。

不生成 `bin` 启动器；`path` 只返回可执行文件绝对路径，由调用方直接执行。

允许下载到共享目录的 `downloads/`，但**每次安装结束（成功或失败）必须立即清除**，正常情况下不会残留；进程中断留下的残留在下次 `gc` 时清空。

## 查找顺序

`list` / `find` / `path` 解析工具时按以下顺序：

1. `index.json` 中的登记；
2. 扫描 `<TOOLBOX_HOME>/<名称>-<版本>/` 下的实际文件（**索引缺失或损坏也能找到**；兼容旧 `<名称>/` 与 `store/` 布局）；
3. `<TOOLBOX_HOME>` 下直接投放的 `<名称>[.exe]`。

目录里有、`index.json` 没有的工具会显示为「未登记」；`toolbox repair` 可把它收编进索引，`gc` 也不会误删这类目录。

手动放入的工具（如 `D:\toolbox\jadx-1.5.6\`、`D:\toolbox\apktool\`）只要目录名与可执行文件/启动器对得上，也会被扫描识别；识别不了的复杂 SDK 目录会原样保留，不会删除。

## 标准流程

脚本路径：`<技能根目录>/scripts/toolbox.py`。以下用 `$TB` 代指：

```powershell
$TB = "<技能根目录>/scripts/toolbox.py"
python -X utf8 $TB list
```

### 1. 先查共享目录

```text
python -X utf8 <TB> list                 # 已安装了哪些、在哪个路径、占多大
python -X utf8 <TB> find rg              # 按名字查已安装或可下载的工具
python -X utf8 <TB> path ripgrep         # 直接拿到可执行文件绝对路径
```

### 2. 缺失再下载

```text
python -X utf8 <TB> ensure ripgrep       # 用内置 recipe 下载最新版到共享目录
python -X utf8 <TB> ensure fd@10.5.1     # 固定版本
python -X utf8 <TB> ensure rg jq fd      # 一次装多个
```

没有内置 recipe 的工具，用直链或 GitHub Release 安装：

```text
python -X utf8 <TB> get https://example.com/tool.zip --name mytool --exe mytool.exe
python -X utf8 <TB> get github:owner/repo@v1.2.3 --asset "tool-*-windows-amd64.zip" --name mytool
python -X utf8 <TB> get github:jqlang/jq --name jq     # 省略 --asset 时按当前平台自动匹配
```

### 3. 使用工具（只返回路径）

```text
python -X utf8 <TB> path ripgrep                 # 返回可执行文件绝对路径
```

拿到路径后由当前 shell 直接执行，例如：

```powershell
& "D:\toolbox\ripgrep\rg.exe" --version
```

`.bat` / `.cmd` 在 PowerShell 里同样用 `&` 调用；不生成 `bin`，也不提供执行封装。

### 3.5 本机应用位置缓存与定位（不自动下载）

桌面软件 / GUI 应用不会放进共享目录，也不会自动下载；`toolbox` 只在 `index.json` 的 `apps` 字段中缓存其绝对路径：

```text
python -X utf8 <TB> app path CocosDashboard      # 先校验缓存；有效直接返回，失效或未缓存则自动在本机寻找并更新缓存
python -X utf8 <TB> app list                     # 列出所有已缓存的本机应用及校验状态（ok / MISSING）
python -X utf8 <TB> app add photoshop "C:\Program Files\Adobe\Adobe Photoshop\Photoshop.exe" --alias ps
python -X utf8 <TB> app find spine --scan        # 搜索已缓存及本机候选应用
python -X utf8 <TB> app verify --fix             # 批量校验所有缓存应用，失效的自动重新寻找
python -X utf8 <TB> app remove photoshop         # 仅移除缓存记录，绝不删除本机应用文件
```

查找顺序（仅当缓存缺失或路径失效时触发）：原缓存路径附近/兄弟版本目录 → 系统 `PATH` → Windows 注册表（`App Paths` / `Uninstall`）→ 开始菜单与桌面快捷方式（`.lnk`）→ 常见应用安装目录（有深度与时间上限，避免全盘慢扫）；macOS 支持 `/Applications` 与 Spotlight，Linux 支持 `.desktop` 与 `/opt`。

### 4. 项目清单同步（推荐）

在项目根放一个 `.toolbox`（纯文本，一行一个工具，`#` 注释）或 `.toolbox.json`，然后：

```text
python -X utf8 <TB> sync                 # 读取 ./.toolbox 或 ./.toolbox.json
python -X utf8 <TB> sync --file tools.txt
```

`.toolbox` 示例：

```text
# 本项目需要的命令行工具
ripgrep
jq
protoc@36.2
```

`.toolbox.json` 示例：

```json
{
  "tools": ["ripgrep", "jq", "protoc@36.2", {"name": "fd", "version": "10.5.1"}]
}
```

## 常用命令

| 命令 | 作用 |
| --- | --- |
| `list` | 列出已安装工具、版本、平台、大小、状态 |
| `find [关键字]` | 查找已安装或 recipe 中可下载的工具 |
| `ensure <名称>[@版本]...` | 按 recipe 确保已安装（缺失才下载） |
| `sync [--file <清单>]` | 按项目清单安装所有缺失工具 |
| `get <url\|github:owner/repo[@tag]>` | 安装列表之外的任意工具 |
| `path <名称>` | 打印可执行文件绝对路径（唯一使用入口） |
| `app path <名称>` | 校验并返回本机应用路径；失效或未缓存时自动寻找并更新缓存（不下载） |
| `app list` | 列出已缓存的本机应用及校验状态 |
| `app add <名称> <路径>` | 手动缓存本机应用路径（支持 `--alias`） |
| `app find [关键字] [--scan]` | 查找已缓存或本机存在的候选应用 |
| `app verify [名称] [--fix]` | 校验缓存应用路径；`--fix` 自动重新寻找失效项 |
| `app remove <名称>` | 仅删除应用缓存记录（不删除本机文件） |
| `remove <名称> [--version] [--all]` | 移除工具 |
| `repair` | 整目录搬迁后校验索引，并收编目录中的工具 |
| `gc [--prune-other-platforms]` | 清空下载临时区、清理旧平台版本；不删除顶层工具目录 |
| `doctor` | 校验索引路径与可执行文件哈希 |
| `where` | 显示共享目录位置与解析来源 |

所有命令支持 `--json`（放在子命令前，如 `toolbox --json list`）便于程序解析。

## 内置 recipe

`ripgrep`、`fd`、`jq`、`yq`、`bat`、`fzf`、`hyperfine`、`shellcheck`、`protoc`、`gitleaks`。

需要新增常用工具时，在 `$TOOLBOX_HOME/recipes.json` 写同结构条目即可覆盖或扩展内置 recipe，格式见 [命令参考](references/commands.md)。

## 换电脑 / 迁移

索引与工具路径都相对共享目录记录，因此**整个共享目录可以直接搬走**。

- **同一系统架构（推荐）**：把整个 `toolbox` 目录复制到新电脑的 `D:\toolbox`（D 盘不存在或不是硬盘时放到 `%USERPROFILE%\.toolbox`），跑一次 `repair` 校验即可。路径不必和旧机器相同。
- **只带项目**：不要复制二进制，只把项目里的 `.toolbox` 清单带到新电脑，运行 `toolbox sync` 重新下载当前平台版本；这最干净，也避免跨系统不兼容。
- **换了系统或 CPU 架构**（如 Windows x64 → macOS/arm64）：旧平台二进制不能运行，`sync` 会按新平台下载；旧平台的残留用 `toolbox gc --prune-other-platforms` 清掉。
- 环境变量：`TOOLBOX_HOME` 一般留空或设为 `auto`。Windows 上优先定位 `D:\toolbox`（D 盘为本地硬盘时），否则使用 `%USERPROFILE%\.toolbox`。

## 维护与排障

```text
python -X utf8 <TB> doctor        # 哈希/路径异常时先跑这个
python -X utf8 <TB> gc            # 空间不足或清理旧版本时
python -X utf8 <TB> remove fd --all
```

- GitHub API 限流时设置 `GITHUB_TOKEN`（或 `GH_TOKEN`）后重试。
- 脚本只用 Python 3.8+ 标准库，无需安装依赖；Windows 也可用 `py -3` 启动。
- 共享目录**不要**放进任何工程的 git 仓库。
- 安装归档损坏或 `doctor` 报哈希不符时：`ensure <名称> --force` 重新下载。

详细参数、清单格式与自定义 recipe 见 [命令参考](references/commands.md)。
