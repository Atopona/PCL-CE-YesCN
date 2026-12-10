[简体中文](README.md) | **English** | [繁體中文](README-ZH_TW.md)

<div align="center">

<img src="PCL.Launcher/Assets/Images/icon.svg" alt="Logo" width="80" height="80">

# PCL CE (YesCN)

![GitHub Release](https://img.shields.io/github/v/release/Atopona/PCL-CE-YesCN?label=release&logo=github&style=for-the-badge)
![Build (CI)](https://img.shields.io/github/actions/workflow/status/Atopona/PCL-CE-YesCN/build-test.yml?branch=dev&label=build&style=for-the-badge)
![Fork Region Guard](https://img.shields.io/github/actions/workflow/status/Atopona/PCL-CE-YesCN/fork-region-guard.yml?branch=dev&label=region%20guard&style=for-the-badge)
![GitHub Downloads](https://img.shields.io/github/downloads/Atopona/PCL-CE-YesCN/total?style=for-the-badge)

[Download Latest Release](https://github.com/Atopona/PCL-CE-YesCN/releases/latest) |
[Upstream Repo (PCL-Community/PCL-CE)](https://github.com/PCL-Community/PCL-CE)

</div>

This repository (`Atopona/PCL-CE-YesCN`) is a maintained fork of [PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE) designed to ensure **all PCL CE features work normally in Mainland China** while staying continuously synchronized with upstream updates.

> [!WARNING]
> **Microsoft (premium) account sign-in is currently unavailable**
>
> This fork's builds use their own Microsoft Entra application as the OAuth client, which has **not yet passed Minecraft's App ID review**. Until it is approved, sign-in fails at the last step — `api.minecraftservices.com/authentication/login_with_xbox` returns `403 Forbidden` (`Invalid app registration`), so the browser sign-in appears to succeed and the launcher then immediately reports a login failure.
>
> - In the meantime, use **offline sign-in** or **third-party sign-in (Authlib-Injector)**; all other features (downloads, installation, file repair, launching, modpacks, etc.) work normally;
> - If you need premium sign-in, temporarily use a launcher that has already been approved, such as [upstream PCL CE](https://github.com/PCL-Community/PCL-CE);
> - No new build will be needed once the application is approved — just sign in again. Review portal: <https://aka.ms/mce-reviewappid>.

## ✨ Fork Highlights

- **Mainland China Restrictions Removed**: Restores full access to Minecraft downloads/installations, mod loader installation, file repair/reset, client saving, and local/online/automatic modpack installation in Mainland China.
- **Cross-Platform China Timezone Parity**: Adds Mainland China IANA timezones (`Asia/Shanghai`, `Asia/Urumqi`, `PRC`) for macOS and Linux to match Windows behavior.
- **Automated Upstream Sync & Guard**: Periodically syncs commits from `PCL-Community/PCL-CE` via GitHub Actions and runs an automated policy audit on every sync and push to prevent region restrictions from creeping back in.
- **Auto-Update Disabled by Default**: Prevents official upstream builds from overwriting this unrestricted fork automatically.
- **Release Diagnostics Fixes**: Properly disables `TRACE` in `Release`/`Beta` builds to suppress internal warning popups and surfaces full exception details in launch failure dialogs.

> This fork is maintained independently from [PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE). Please do not report issues from this fork to the upstream PCL-CE or original PCL repositories.

## 📦 Choosing a Windows Download

Each release on [Releases](https://github.com/Atopona/PCL-CE-YesCN/releases/latest) provides three Windows packaging variants (for both `x64` and `ARM64`):

| File Pattern | Runtime Requirement | Description |
| --- | --- | --- |
| `*_WithRuntime.exe` | **None** (.NET 10 bundled) | **Recommended for most Windows users** — single-file EXE, run directly |
| `*_x64.exe` / `*_ARM64.exe` | Requires [.NET 10 Desktop Runtime](https://get.dot.net/10) | Single-file EXE with smaller download size |
| `*_windows_*.zip` | Requires [.NET 10 Desktop Runtime](https://get.dot.net/10) | Portable archive; extract all files before running `PCL.Launcher.exe` |

## 💻 Supported Platforms

### Windows

| Version | Architecture | Support | Requirements |
|---|---|---|---|
| Windows 11 24H2 (E) / 25H2 or later | x64, ARM64 | ✅ Fully supported | [.NET 10 Runtime](https://get.dot.net/10) (bundled in `WithRuntime.exe`) |
| Windows 10 21H2 / 22H2 | x64, ARM64 | ✅ Fully supported | [.NET 10 Runtime](https://get.dot.net/10) (bundled in `WithRuntime.exe`) |
| Windows Server 2022 (20348) or later | x64, ARM64 | ✅ Fully supported | [.NET 10 Runtime](https://get.dot.net/10) (bundled in `WithRuntime.exe`) |
| Windows 10 1607 (E) / 1809 (E) | x64 | ⚠️ Limited Support | [.NET 10 Runtime](https://get.dot.net/10) (bundled in `WithRuntime.exe`) |
| Other Windows 11 / 10 / Windows Server, Windows 8.x, 7 or earlier | / | ❌ Not supported | / |

<small>`(E)` means Enterprise LTSC / ESU / Server editions.</small>

### Linux

| Distribution | Architecture | Support | Requirements |
|---|---|---|---|
| Common glibc desktop distributions<br>(Ubuntu 22.04 or later, Fedora 43 or later, Arch Linux, etc.) | x64 | ✅ Supported | [.NET 10 Runtime](https://get.dot.net/10), X11, Wayland experimental |
| Same as above | ARM64 | ✅ Supported | [.NET 10 Runtime](https://get.dot.net/10), X11 |
| Other glibc desktop distributions | x64, ARM64 | ⚠️ Limited Support | Requires glibc 2.27 or later and a working X11 desktop |
| Alpine and other musl distributions | x64, ARM64 | ❌ Not supported | Current artifacts have not been tested on musl |

<small>X11 is used by default. Set `PCL_USE_WAYLAND=1` to try native Wayland. If initialization fails, it falls back to X11 automatically. Wayland also requires `libwayland-client` and `libxkbcommon`.</small>

### macOS

| Version | Architecture | Support | Requirements |
|---|---|---|---|
| macOS 15 Sequoia or later | Apple Silicon (ARM64), Intel (x64) | ✅ Supported | [.NET 10 Runtime](https://get.dot.net/10) |
| macOS 12 Monterey ~ 14 Sonoma | Apple Silicon (ARM64), Intel (x64) | ⚠️ Limited support | [.NET 10 Runtime](https://get.dot.net/10) |
| macOS 11 Big Sur or earlier | / | ❌ Not supported | / |

## 🔒 License

- `PCL.Launcher/` and `PCL.Launcher.Core/` use [Custom License](PCL.Launcher.Core/LICENCE)
- `All other directories` use [Apache License 2.0](LICENSE)
- Upstream repository: [PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE)
