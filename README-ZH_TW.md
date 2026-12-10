[简体中文](README.md) | [English](README-EN.md) | **繁體中文**

<div align="center">

<img src="PCL.Launcher/Assets/Images/icon.svg" alt="Logo" width="80" height="80">

# PCL CE (YesCN)

![GitHub Release](https://img.shields.io/github/v/release/Atopona/PCL-CE-YesCN?label=release&logo=github&style=for-the-badge)
![Build (CI)](https://img.shields.io/github/actions/workflow/status/Atopona/PCL-CE-YesCN/build-test.yml?branch=dev&label=build&style=for-the-badge)
![Fork Region Guard](https://img.shields.io/github/actions/workflow/status/Atopona/PCL-CE-YesCN/fork-region-guard.yml?branch=dev&label=region%20guard&style=for-the-badge)
![GitHub Downloads](https://img.shields.io/github/downloads/Atopona/PCL-CE-YesCN/total?style=for-the-badge)

[下載最新版本](https://github.com/Atopona/PCL-CE-YesCN/releases/latest) |
[上游儲存庫 (PCL-Community/PCL-CE)](https://github.com/PCL-Community/PCL-CE)

</div>

本儲存庫（`Atopona/PCL-CE-YesCN`）是基於 [PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE) 維護的衍生分支，旨在確保 **中國大陸地區使用者也能正常使用 PCL CE 的全部功能**，並與上游保持長期同步。

> [!WARNING]
> **微軟（正版）帳號登入目前無法使用**
>
> 本分支的建置使用自有的 Microsoft Entra 應用程式作為 OAuth 用戶端，該應用程式**尚未通過 Minecraft 官方 App ID 審核**。審核通過之前，微軟登入會在最後一步呼叫 `api.minecraftservices.com/authentication/login_with_xbox` 時回傳 `403 Forbidden`（`Invalid app registration`），表現為「網頁登入成功」之後立刻提示「登入失敗」。
>
> - 審核期間請使用**離線登入**或**第三方登入（Authlib-Injector）**啟動遊戲，其餘功能（下載、安裝、補全、啟動、整合包等）不受影響；
> - 確需正版登入時，請暫時改用已通過審核的啟動器，例如 [官方 PCL CE](https://github.com/PCL-Community/PCL-CE)；
> - 審核通過後無需更換啟動器，重新登入一次即可恢復正常。審核入口：<https://aka.ms/mce-reviewappid>。

## ✨ 分支特性

- **移除中國大陸地區功能限制**：完整恢復 Minecraft 遊戲下載與安裝、模組載入器安裝、資源補全／修復、實例重設、用戶端另存以及本機／線上／自動整合包安裝功能。
- **跨平台中國時區相容**：補齊 macOS / Linux 下中國大陸 IANA 時區支援，與 Windows 行為保持一致。
- **自動同步與防回退稽核**：透過 GitHub Actions 定時同步上游 `PCL-Community/PCL-CE` 的最新提交，並在每次同步和建置前自動稽核，防止限制邏輯回流。
- **保護本機分支不被覆蓋**：預設關閉啟動器內建自動更新，避免上游正式版覆蓋本無限制版本。
- **修復發行建置彈窗與錯誤顯示**：在 `Release` / `Beta` 中按預期關閉 `TRACE` 巨集以消除內部警告彈窗，並在啟動失敗彈窗中直接展示具體異常資訊。

> 本分支與上游 [PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE) 相互獨立，請勿向原版 PCL 或 PCL-CE 上游儲存庫回饋本分支相關問題。

## 📦 Windows 版本選擇指南

在 [Releases](https://github.com/Atopona/PCL-CE-YesCN/releases/latest) 頁面中，每個版本預設提供三種形態（支援 `x64` 與 `ARM64`）：

| 檔案字尾 | 執行階段要求 | 說明 |
| --- | --- | --- |
| `*_WithRuntime.exe` | **免安裝**（已內建 .NET 10） | **推薦絕大多數 Windows 使用者下載**，單檔案 EXE 點兩下即可使用 |
| `*_x64.exe` / `*_ARM64.exe` | 需本機已安裝 [.NET 10 Desktop Runtime](https://get.dot.net/10) | 單檔案 EXE，體積更小 |
| `*_windows_*.zip` | 需本機已安裝 [.NET 10 Desktop Runtime](https://get.dot.net/10) | 綠色壓縮包，須完整解壓整個資料夾後執行 `PCL.Launcher.exe` |

## 💻 支援平台

### Windows

| 版本 | 架構 | 支援情況 | 環境要求 |
|---|---|---|---|
| Windows 11 24H2 (E) / 25H2 或以上 | x64、ARM64 | ✅ 完整支援 | [.NET 10 Runtime](https://get.dot.net/10)（`WithRuntime.exe` 已內建） |
| Windows 10 21H2 / 22H2 | x64、ARM64 | ✅ 完整支援 | [.NET 10 Runtime](https://get.dot.net/10)（`WithRuntime.exe` 已內建） |
| Windows Server 2022 (20348) 或以上 | x64、ARM64 | ✅ 完整支援 | [.NET 10 Runtime](https://get.dot.net/10)（`WithRuntime.exe` 已內建） |
| Windows 10 1607 (E) / 1809 (E) | x64 | ⚠️ 有限支援 | [.NET 10 Runtime](https://get.dot.net/10)（`WithRuntime.exe` 已內建） |
| 其他 Windows 11 / 10 / Windows Server、Windows 8.x、7 或更低版本 | / | ❌ 不支援 | / |

`(E)` 指 Enterprise LTSC / ESU / Server 版本。

### Linux

| 發行版 | 架構 | 支援情況 | 環境要求 |
|---|---|---|---|
| 常見 glibc 桌面發行版<br>（Ubuntu 22.04 及以上、Fedora 43 及以上、Arch Linux 等） | x64 | ✅ 支援 | [.NET 10 Runtime](https://get.dot.net/10)、X11、Wayland 實驗 |
| 同上 | ARM64 | ✅ 支援 | [.NET 10 Runtime](https://get.dot.net/10)、X11 |
| 其他 glibc 桌面發行版 | x64、ARM64 | ⚠️ 有限支援 | 需要 glibc 2.27 及以上，並能使用 X11 桌面 |
| Alpine 等 musl 發行版 | x64、ARM64 | ❌ 不支援 | 目前產物尚未在 musl 環境驗證 |

預設使用 X11。設定 `PCL_USE_WAYLAND=1` 可以嘗試原生 Wayland。如果初始化失敗，會自動回退到 X11。使用 Wayland 還需要安裝 `libwayland-client` 和 `libxkbcommon`。

### macOS

| 版本 | 架構 | 支援情況 | 環境要求 |
|---|---|---|---|
| macOS 15 Sequoia 或以上 | Apple Silicon (ARM64)、Intel (x64) | ✅ 支援 | [.NET 10 Runtime](https://get.dot.net/10) |
| macOS 12 Monterey ~ 14 Sonoma | Apple Silicon (ARM64)、Intel (x64) | ⚠️ 有限支援 | [.NET 10 Runtime](https://get.dot.net/10) |
| macOS 11 Big Sur 或更低版本 | / | ❌ 不支援 | / |

## 🔒 授權條款

- `PCL.Launcher/` 和 `PCL.Launcher.Core/` 使用 [自訂授權條款](PCL.Launcher.Core/LICENCE)
- `其餘所有目錄` 使用 [Apache License 2.0](LICENSE)
- 上游專案：[PCL-Community/PCL-CE](https://github.com/PCL-Community/PCL-CE)
