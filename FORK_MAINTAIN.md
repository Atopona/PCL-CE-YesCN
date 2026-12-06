# PCL-CE Fork 维护指南（中国大陆无限制版）

本仓库（`Atopona/PCL-CE`）是上游 [PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE) 的 Fork，目标是：

1. **移除中国大陆地区功能限制**，确保 Minecraft 安装、加载器安装、文件补全/修复、实例重置、客户端另存以及本地/在线/自动整合包安装在中国大陆的 `Release` / `Beta` / `CI` / `Debug` 构建中全部正常可用；
2. **保证长期可维护性**，每次同步上游 `dev` 新提交时，均可自动合并并确保地区限制被清除且不会出现静默回退；
3. **绝不向上游提交任何内容**，所有改动与推送均严格限制在本 Fork（`origin`）内。

---

## 一、与上游的最小化差异清单

为避免每次同步上游时与业务页面、语言文件产生大量合并冲突，本 Fork **不修改任何页面调用点（11 处 `RestrictedFeatures.Check/ThrowIfRestricted`）及 `.axaml` 语言字典**，仅在以下 6 个架构收口点做最小改动：

| 文件 | 修改说明 |
| --- | --- |
| `PCL.Core/App/Region/RegionPolicy.cs` | 保留全部公开类型与方法签名；将 `RegionAssessment.IsRestricted` 固定为 `false`，`Evaluate(...)` 始终返回 `RegionClassification.Other`（`region-restriction-disabled`）。 |
| `PCL.Launcher/UI/Bridges/RestrictedFeaturesBridge.cs` | 实现 `IRestrictedFeatures` 始终放行（`IsRestricted => false`、`Check => true`、`ThrowIfRestricted` 空操作），不再读取系统地理/时区信号，也不再区分 Debug/Release。 |
| `PCL.Launcher.Core/Ui/LogFilter.cs` | 仅修改 `RestrictedFeatures` 静态门面为始终放行，消除服务缺失或异常时的“失败关闭（fail-closed）”回退；保留 `ILogFilter`、`LogFilter` 和 `IRestrictedFeatures` 原样不变。 |
| `PCL.Core/App/Localization/Lang.cs` | 在 `_UnrestrictedTimeZones` 中补充 macOS / Linux 中国大陆 IANA 时区（`Asia/Shanghai`、`Asia/Urumqi`、`PRC`），修复跨平台下中国大陆时区行为与 Windows 不一致的问题。 |
| `PCL.Core/App/Config.cs` | 将 `SystemSystemUpdate`（`Config.Update.UpdateMode`）默认值改为 `LauncherAutoUpdateBehavior.Disable`，避免启动器自动下载上游官方版本覆盖本无限制版本。 |
| `PCL.Core.Test/RegionPolicyTest.cs` | 改为回归防线测试：断言中国大陆/其他地区/缺失信号均不受限，并校验 `RestrictedFeatures` 与 `RestrictedFeaturesBridge` 始终放行。 |

新增的 Fork 独立维护文件（均不与上游文件冲突）：

- `scripts/fork/apply_fork_patches.py`：幂等应用上述 6 处补丁（`--apply`）+ 全局限制审计扫描（`--check`）
- `scripts/fork/sync_upstream.py` / `scripts/fork/sync-upstream.ps1`：一键同步上游 `upstream/dev`
- `.github/workflows/sync-upstream.yml`：每 6 小时自动同步上游、重应用补丁、在 .NET 11 CI 环境下编译测试通过后才推送到本 Fork
- `.github/workflows/fork-region-guard.yml`：每次 Push / PR 自动运行全局限制审计
- `.github/workflows/fork-release.yml`：Fork 专用发布工作流，一次性构建 Windows 3 种形态（单 EXE、`WithRuntime` 内置 .NET 10 单 EXE、ZIP 压缩包）并生成简洁版 Release 说明（不依赖 macOS 构建机、不触发 MirrorChyan 上传）

---

## 二、远程安全配置（防止误推上游）

本地已配置只读上游远程：

```bash
git remote -v
# origin    https://github.com/Atopona/PCL-CE.git (fetch)
# origin    https://github.com/Atopona/PCL-CE.git (push)
# upstream  https://github.com/PCL-Community/PCL-CE.git (fetch)
# upstream  no_push (push)
```

若在新机器上重新克隆本仓库，首次运行同步脚本时会自动添加 `upstream` 并锁定其 push 地址为 `no_push`。

---

## 三、如何同步上游提交

### 方式 A：本地一键同步（推荐人工确认后推送）

Windows PowerShell：

```powershell
# 1. 拉取上游 dev、合并、自动重应用去限制补丁并执行全局审计（仅本地提交，不推送）
.\scripts\fork\sync-upstream.ps1

# 2. 确认 git log / git diff 无误后，推送到你自己的 Fork（origin）
git push origin dev
```

或者直接用 Python（Windows / Linux / macOS 通用）：

```bash
python scripts/fork/sync_upstream.py
# 如需同步后直接推送到 origin：
python scripts/fork/sync_upstream.py --push
```

### 方式 B：GitHub Actions 自动同步

1. 将本地 `dev` 推送到 `Atopona/PCL-CE` 后，`.github/workflows/sync-upstream.yml` 会每 6 小时自动运行，也可在 GitHub 的 **Actions → Sync Upstream** 页面点击 **Run workflow** 手动触发。
2. 工作流执行顺序：
   - 拉取 `PCL-Community/PCL-CE` 的 `dev` 分支；
   - 合并并在受管 6 个文件上自动解决冲突 + 重应用补丁；
   - 运行 `apply_fork_patches.py --check` 全局扫描是否出现上游新增的地区限制机制；
   - 运行完整的 `dotnet test PCL.Core.Test/PCL.Core.Test.csproj -c CI`（启用 `TreatWarningsAsErrors`）；
   - **仅当审计与测试全部通过**后，才推送到本 Fork 的 `dev`。
3. **可选配置 `FORK_SYNC_PAT`**：
   - 使用默认 `GITHUB_TOKEN` 时，若上游某次提交修改了 `.github/workflows/` 下的文件，GitHub 会拒绝默认 Token 推送工作流改动；且默认 Token 的推送不会级联触发 `Build (CI)`。
   - 如希望全自动同步工作流改动并自动触发 `Build (CI)`，可在仓库 **Settings → Secrets and variables → Actions** 中添加名为 `FORK_SYNC_PAT` 的 Personal Access Token（具备 `repo` 与 `workflow` 权限）。若不配置，遇到上游改动工作流文件时在本地执行一次 `.\scripts\fork\sync-upstream.ps1` + `git push origin dev` 即可。

### 方式 C：发布 Windows 3 种形态安装包（GitHub Release）

在 GitHub 仓库页面打开 **Actions → Fork Release (3 Variants) → Run workflow**：

- `configuration`：选择 `Release`（正式版）或 `Beta`（预发布版）；
- `version`：填写版本号（如 `2.15.2` 或 `v2.15.2`，工作流会自动规范化 SemVer，不会触发 `NU1201`）；
- 每次运行默认都会同时构建 Windows x64 与 ARM64 的 3 个版本：
  - `PCL2_CE_<Config>_<x64|ARM64>.exe`：单文件 EXE（需本机已装 .NET 10 Runtime）
  - `PCL2_CE_<Config>_<x64|ARM64>_WithRuntime.exe`：单文件 EXE + 内置 .NET 10 Runtime（免装运行库、开箱即用）
  - `PCL2_CE_<Config>_windows_<x64|ARM64>.zip`：常规绿色文件夹压缩包
- `include_linux` / `include_macos`：默认关闭（约 3 分钟即可完成全套 Windows 发布，不会被 GitHub macOS 机池排队卡住）。

---

## 四、当审计或合并报错时如何处理

- **仅 6 个受管文件或 `README*.md` 冲突**：同步脚本会自动对 6 个受管代码文件取上游版本并重新幂等应用 Fork 补丁，对 `README.md` / `README-EN.md` / `README-ZH_TW.md` 保留本 Fork 版本，无需手动处理。
- **`apply_fork_patches.py --check` 报新限制告警**：说明上游在其他文件中新增了区域检测或限制逻辑（审计输出会直接指出精确文件路径与行号）。审查对应代码并将其一并纳入 `scripts/fork/apply_fork_patches.py` 即可。
- **独立运行审计或重应用补丁**：

```bash
# 仅审计当前代码库是否存在中国大陆限制
python scripts/fork/apply_fork_patches.py --check

# 重新应用补丁并审计
python scripts/fork/apply_fork_patches.py --apply --check
```
