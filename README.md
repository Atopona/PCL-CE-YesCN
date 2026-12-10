**简体中文** | [English](README-EN.md) | [繁體中文](README-ZH_TW.md)

<div align="center">

<img src="PCL.Launcher/Assets/Images/icon.svg" alt="Logo" width="80" height="80">

# PCL CE (YesCN)

![GitHub Release](https://img.shields.io/github/v/release/Atopona/PCL-CE-YesCN?label=release&logo=github&style=for-the-badge)
![Build (CI)](https://img.shields.io/github/actions/workflow/status/Atopona/PCL-CE-YesCN/build-test.yml?branch=dev&label=build&style=for-the-badge)
![Fork Region Guard](https://img.shields.io/github/actions/workflow/status/Atopona/PCL-CE-YesCN/fork-region-guard.yml?branch=dev&label=region%20guard&style=for-the-badge)
![GitHub Downloads](https://img.shields.io/github/downloads/Atopona/PCL-CE-YesCN/total?style=for-the-badge)

[下载最新版本](https://github.com/Atopona/PCL-CE-YesCN/releases/latest) |
[上游分支 (PCL-Community/PCL-CE)](https://github.com/PCL-Community/PCL-CE)

</div>

本仓库（`Atopona/PCL-CE-YesCN`）是基于 [PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE) 维护的衍生分支，旨在确保 **中国大陆地区用户能够正常使用 PCL CE 的全部功能**，并与上游保持长期同步。

> [!WARNING]
> **微软（正版）账号登录当前不可用**
>
> 本分支的构建使用自有的 Microsoft Entra 应用作为 OAuth 客户端，该应用**尚未通过 Minecraft 官方 App ID 审核**。审核通过之前，微软登录会在最后一步调用 `api.minecraftservices.com/authentication/login_with_xbox` 时返回 `403 Forbidden`（`Invalid app registration`），表现为「网页登录成功」之后立刻提示「登录失败」。
>
> - 审核期间请使用**离线登录**或**第三方登录（Authlib-Injector）**启动游戏，其余功能（下载、安装、补全、启动、整合包等）不受影响；
> - 确需正版登录时，请暂时改用已通过审核的启动器，例如 [官方 PCL CE](https://github.com/PCL-Community/PCL-CE)；
> - 审核通过后无需更换启动器，重新登录一次即可恢复正常。审核入口：<https://aka.ms/mce-reviewappid>。

## ✨ 分支特性

- **移除中国大陆地区功能限制**：完整恢复 Minecraft 游戏下载与安装、模组加载器安装、资源补全/修复、实例重置、客户端另存以及本地/在线/自动整合包安装功能。
- **跨平台中国时区兼容**：补齐 macOS / Linux 下中国大陆 IANA 时区支持，与 Windows 行为保持一致。
- **自动同步与防回退审计**：通过 GitHub Actions 定时同步上游 `PCL-Community/PCL-CE` 的最新提交，并在每次同步和构建前自动审计，防止限制逻辑回流。
- **保护本地分支不被覆盖**：默认关闭启动器内置自动更新，避免上游正式版覆盖本无限制版本。
- **修复发布构建弹窗与报错显示**：在 `Release` / `Beta` 中按预期关闭 `TRACE` 宏以消除内部警告弹窗，并在启动失败弹窗中直接展示具体异常信息。

> 本分支与上游 [PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE) 相互独立，请勿向原版 PCL 或 PCL-CE 上游仓库反馈本分支相关问题。

## 📦 Windows 版本选择指南

在 [Releases](https://github.com/Atopona/PCL-CE-YesCN/releases/latest) 页面中，每个版本默认提供三种形态（支持 `x64` 与 `ARM64`）：

| 文件后缀 | 运行库要求 | 说明 |
| --- | --- | --- |
| `*_WithRuntime.exe` | **免安装**（已内置 .NET 10） | **推荐绝大多数 Windows 用户下载**，单文件 EXE 双击即用 |
| `*_x64.exe` / `*_ARM64.exe` | 需本机已装 [.NET 10 Desktop Runtime](https://get.dot.net/10) | 单文件 EXE，体积更小 |
| `*_windows_*.zip` | 需本机已装 [.NET 10 Desktop Runtime](https://get.dot.net/10) | 绿色压缩包，须完整解压整个文件夹后运行 `PCL.Launcher.exe` |

## 💻 支持平台

### Windows

| 版本 | 架构 | 支持情况 | 环境要求 |
|---|---|---|---|
| Windows 11 24H2 (E) / 25H2 或以上 | x64、ARM64 | ✅ 完整支持 | [.NET 10 Runtime](https://get.dot.net/10)（`WithRuntime.exe` 已内置） |
| Windows 10 21H2 / 22H2 | x64、ARM64 | ✅ 完整支持 | [.NET 10 Runtime](https://get.dot.net/10)（`WithRuntime.exe` 已内置） |
| Windows Server 2022 (20348) 或以上 | x64、ARM64 | ✅ 完整支持 | [.NET 10 Runtime](https://get.dot.net/10)（`WithRuntime.exe` 已内置） |
| Windows 10 1607 (E) / 1809 (E) | x64 | ⚠️ 有限支持 | [.NET 10 Runtime](https://get.dot.net/10)（`WithRuntime.exe` 已内置） |
| 其他 Windows 11 / 10 / Windows Server、Windows 8.x、7 或更低版本 | / | ❌ 不支持 | / |

<small>`(E)` 指 Enterprise LTSC / ESU / Server 版本。</small>

### Linux

| 发行版 | 架构 | 支持情况 | 环境要求 |
|---|---|---|---|
| 常见 glibc 桌面发行版<br>（Ubuntu 22.04 及以上、Fedora 43 及以上、Arch Linux 等） | x64 | ✅ 支持 | [.NET 10 Runtime](https://get.dot.net/10)、X11、Wayland 实验 |
| 同上 | ARM64 | ✅ 支持 | [.NET 10 Runtime](https://get.dot.net/10)、X11 |
| 其他 glibc 桌面发行版 | x64、ARM64 | ⚠️ 有限支持 | 需要 glibc 2.27 及以上，并能使用 X11 桌面 |
| Alpine 等 musl 发行版 | x64、ARM64 | ❌ 不支持 | 当前产物尚未在 musl 环境验证 |

<small>默认使用 X11。设置 `PCL_USE_WAYLAND=1` 可以尝试原生 Wayland。如果初始化失败，会自动回退到 X11。使用 Wayland 还需要安装 `libwayland-client` 和 `libxkbcommon`。</small>

### macOS

| 版本 | 架构 | 支持情况 | 环境要求 |
|---|---|---|---|
| macOS 15 Sequoia 或以上 | Apple Silicon (ARM64)、Intel (x64) | ✅ 支持 | [.NET 10 Runtime](https://get.dot.net/10) |
| macOS 12 Monterey ~ 14 Sonoma | Apple Silicon (ARM64)、Intel (x64) | ⚠️ 有限支持 | [.NET 10 Runtime](https://get.dot.net/10) |
| macOS 11 Big Sur 或更低版本 | / | ❌ 不支持 | / |

## 🔒 许可证

- `PCL.Launcher/` 和 `PCL.Launcher.Core/` 使用 [自定义许可证](PCL.Launcher.Core/LICENCE)
- `其余所有目录` 使用 [Apache License 2.0](LICENSE)
- 上游项目：[PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE)
