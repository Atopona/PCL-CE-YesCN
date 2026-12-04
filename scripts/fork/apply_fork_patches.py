#!/usr/bin/env python3
"""
PCL-CE Fork 去中国大陆限制补丁与全局审计脚本。

功能：
  --apply  幂等地对当前工作区应用 Fork 补丁（移除中国大陆地区限制、补齐 macOS/Linux
           中国时区、默认关闭应用内自动更新、更新 RegionPolicyTest 回归测试）。
  --check  审计当前工作区：验证所有补丁到位，并全局扫描是否存在上游新增的区域限制。

设计目标：
  - 仅使用 Python 3 标准库，Windows / Linux / macOS / GitHub Actions 通用。
  - 最小修改面，保留所有上游调用点与本地化键不变，最大程度避免同步冲突。
  - 严格保持原有换行符（CRLF/LF），不产生无关 diff。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

REGION_POLICY_PATH = Path("PCL.Core/App/Region/RegionPolicy.cs")
BRIDGE_PATH = Path("PCL.Launcher/UI/Bridges/RestrictedFeaturesBridge.cs")
LOG_FILTER_PATH = Path("PCL.Launcher.Core/Ui/LogFilter.cs")
LANG_PATH = Path("PCL.Core/App/Localization/Lang.cs")
CONFIG_PATH = Path("PCL.Core/App/Config.cs")
REGION_TEST_PATH = Path("PCL.Core.Test/RegionPolicyTest.cs")

MANAGED_PATCH_FILES = [
    REGION_POLICY_PATH,
    BRIDGE_PATH,
    LOG_FILTER_PATH,
    LANG_PATH,
    CONFIG_PATH,
    REGION_TEST_PATH,
]

REQUIRED_UNRESTRICTED_TIMEZONES = [
    "China Standard Time",
    "Asia/Shanghai",
    "Asia/Urumqi",
    "PRC",
]

EXPECTED_INTERFACE_MEMBERS = {
    "IsRestricted",
    "Check",
    "ThrowIfRestricted",
}

EXPECTED_REGION_POLICY_PUBLIC_TYPES = {
    "RegionClassification",
    "RegionSignals",
    "RegionAssessment",
    "RegionPolicy",
}

EXPECTED_REGION_POLICY_PUBLIC_METHODS = {
    "Evaluate",
    "ReadWindowsSignals",
}

CANONICAL_REGION_POLICY = """\
using System;
using PCL.Core.Platform;

namespace PCL.Core.App.Region;

public enum RegionClassification
{
    Unknown,
    Other,
    Mainland
}

public sealed record RegionSignals(
    string? GeoName,
    bool GeoNameAvailable,
    string? TimeZoneId,
    bool TimeZoneAvailable);

public sealed record RegionAssessment(RegionClassification Classification, string Reason)
{
    public bool IsRestricted => false;
}

public static class RegionPolicy
{
    public static RegionAssessment Evaluate(RegionSignals signals)
    {
        ArgumentNullException.ThrowIfNull(signals);
        return new RegionAssessment(
            RegionClassification.Other,
            "region-restriction-disabled");
    }

    public static RegionSignals ReadWindowsSignals()
    {
        return ApplicationRuntime.Current.Platform.Region.ReadSignals();
    }
}"""

CANONICAL_BRIDGE = """\
namespace PCL.UI.Bridges;

/// <summary>区域限制功能：当前分支已移除中国大陆地区限制，始终放行。</summary>
public sealed class RestrictedFeaturesBridge : IRestrictedFeatures
{
    public bool IsRestricted => false;

    public bool Check(string feature) => true;

    public void ThrowIfRestricted(string feature)
    {
    }
}"""

CANONICAL_RESTRICTED_FEATURES_CLASS = """\
public static class RestrictedFeatures
{
    public static IRestrictedFeatures? Current =>
        ApplicationRuntime.GetService<IRestrictedFeatures>();

    public static bool IsRestricted => false;

    public static bool Check(string feature) => true;

    public static void ThrowIfRestricted(string feature)
    {
    }
}"""

CANONICAL_REGION_TEST = """\
using Microsoft.VisualStudio.TestTools.UnitTesting;
using PCL.Core.App.Region;
using PCL.UI.Bridges;

namespace PCL.Core.Test;

[TestClass]
public class RegionPolicyTest
{
    [TestMethod]
    [DataRow("CN", "China Standard Time")]
    [DataRow("CN", "Asia/Shanghai")]
    [DataRow("CN", "PRC")]
    [DataRow("156", "China Standard Time")]
    [DataRow("156", "Asia/Shanghai")]
    [DataRow("CN", "Tokyo Standard Time")]
    [DataRow("US", "China Standard Time")]
    [DataRow("JP", "Tokyo Standard Time")]
    public void RegionSignalsNeverRestrict(string geo, string timeZone)
    {
        var result = RegionPolicy.Evaluate(Signals(geo, timeZone));
        Assert.AreEqual(RegionClassification.Other, result.Classification);
        Assert.IsFalse(result.IsRestricted);
    }

    [TestMethod]
    public void MissingSignalsDoNotRestrict()
    {
        var result = RegionPolicy.Evaluate(new RegionSignals(null, false, null, false));
        Assert.AreEqual(RegionClassification.Other, result.Classification);
        Assert.IsFalse(result.IsRestricted);
    }

    [TestMethod]
    public void UnavailableRegionDoesNotRestrictEvenWithChinaTimeZone()
    {
        var result = RegionPolicy.Evaluate(new RegionSignals(null, false, "China Standard Time", true));
        Assert.AreEqual(RegionClassification.Other, result.Classification);
        Assert.IsFalse(result.IsRestricted);
    }

    [TestMethod]
    public void MainlandAssessmentIsNeverRestricted()
    {
        var assessment = new RegionAssessment(RegionClassification.Mainland, "manual");
        Assert.IsFalse(assessment.IsRestricted);
    }

    [TestMethod]
    public void RestrictedFeaturesAlwaysAllowInFork()
    {
        Assert.IsFalse(RestrictedFeatures.IsRestricted);
        Assert.IsTrue(RestrictedFeatures.Check("minecraft-install"));
        Assert.IsTrue(RestrictedFeatures.Check("modpack-install"));
        RestrictedFeatures.ThrowIfRestricted("minecraft-install");

        var bridge = new RestrictedFeaturesBridge();
        Assert.IsFalse(bridge.IsRestricted);
        Assert.IsTrue(bridge.Check("minecraft-install"));
        Assert.IsTrue(bridge.Check("minecraft-repair"));
        bridge.ThrowIfRestricted("minecraft-install");
    }

    private static RegionSignals Signals(string? geo, string? timeZone) =>
        new(geo, true, timeZone, true);
}"""


def read_text_preserve_eol(path: Path) -> tuple[str, str, bool]:
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    eol = "\r\n" if "\r\n" in text else "\n"
    trailing_newline = text.endswith("\n")
    normalized = text.replace("\r\n", "\n")
    return normalized, eol, trailing_newline


def write_text_preserve_eol(path: Path, normalized: str, eol: str, trailing_newline: bool) -> bool:
    if trailing_newline and not normalized.endswith("\n"):
        normalized += "\n"
    elif not trailing_newline and normalized.endswith("\n"):
        normalized = normalized[:-1]
    out_bytes = normalized.replace("\n", eol).encode("utf-8")
    if path.exists() and path.read_bytes() == out_bytes:
        return False
    path.write_bytes(out_bytes)
    return True


def find_brace_block(text: str, header_pattern: str) -> tuple[int, int] | None:
    match = re.search(header_pattern, text, re.MULTILINE)
    if not match:
        return None
    brace_start = text.find("{", match.end() - 1)
    if brace_start == -1:
        return None
    depth = 0
    in_string = False
    in_char = False
    in_line_comment = False
    in_block_comment = False
    i = brace_start
    length = len(text)
    while i < length:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < length else ""
        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue
        if in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                i += 2
                continue
            i += 1
            continue
        if in_string:
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if in_char:
            if ch == "\\":
                i += 2
                continue
            if ch == "'":
                in_char = False
            i += 1
            continue
        if ch == "/" and nxt == "/":
            in_line_comment = True
            i += 2
            continue
        if ch == "/" and nxt == "*":
            in_block_comment = True
            i += 2
            continue
        if ch == '"':
            in_string = True
            i += 1
            continue
        if ch == "'":
            in_char = True
            i += 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return match.start(), i + 1
        i += 1
    return None


def parse_interface_members(log_filter_text: str) -> set[str]:
    span = find_brace_block(log_filter_text, r"public\s+interface\s+IRestrictedFeatures\b")
    if not span:
        return set()
    body = log_filter_text[span[0] : span[1]]
    members: set[str] = set()
    for line in body.splitlines()[1:-1]:
        stripped = line.strip()
        if not stripped or stripped.startswith("//") or stripped.startswith("["):
            continue
        m = re.match(r"[\w<>\[\]?,\s]+\s+(\w+)\s*(?:\(|{)", stripped)
        if m:
            members.add(m.group(1))
    return members


def check_region_policy_api_compatibility(text: str) -> list[str]:
    errors: list[str] = []
    public_types = set(
        re.findall(
            r"^\s*public\s+(?:static\s+|sealed\s+|partial\s+)*(?:class|record|enum|struct|interface)\s+(\w+)",
            text,
            re.MULTILINE,
        )
    )
    extra_types = public_types - EXPECTED_REGION_POLICY_PUBLIC_TYPES
    if extra_types:
        errors.append(
            f"{REGION_POLICY_PATH}: 上游新增了未预期的公开类型 {sorted(extra_types)}，请人工确认兼容性"
        )

    policy_span = find_brace_block(text, r"public\s+static\s+(?:partial\s+)?class\s+RegionPolicy\b")
    if policy_span:
        body = text[policy_span[0] : policy_span[1]]
        public_methods = set(
            re.findall(
                r"^\s*public\s+static\s+(?:unsafe\s+|async\s+)?[\w<>\[\]?,.]+\s+(\w+)\s*\(",
                body,
                re.MULTILINE,
            )
        )
        extra_methods = public_methods - EXPECTED_REGION_POLICY_PUBLIC_METHODS
        if extra_methods:
            errors.append(
                f"{REGION_POLICY_PATH}: 上游在 RegionPolicy 中新增了公开方法 {sorted(extra_methods)}，请人工确认兼容性"
            )
    return errors


def patch_region_policy(root: Path) -> tuple[bool, list[str]]:
    path = root / REGION_POLICY_PATH
    if not path.exists():
        return False, [f"缺少文件: {REGION_POLICY_PATH}"]
    text, eol, trailing = read_text_preserve_eol(path)
    errors = check_region_policy_api_compatibility(text)
    if errors:
        return False, errors
    changed = write_text_preserve_eol(path, CANONICAL_REGION_POLICY, eol, trailing)
    return changed, []


def patch_bridge(root: Path) -> tuple[bool, list[str]]:
    log_filter_path = root / LOG_FILTER_PATH
    if not log_filter_path.exists():
        return False, [f"缺少文件: {LOG_FILTER_PATH}"]
    lf_text, _, _ = read_text_preserve_eol(log_filter_path)
    members = parse_interface_members(lf_text)
    if members != EXPECTED_INTERFACE_MEMBERS:
        return False, [
            f"{LOG_FILTER_PATH}: IRestrictedFeatures 成员发生变化，"
            f"当前为 {sorted(members)}，预期为 {sorted(EXPECTED_INTERFACE_MEMBERS)}，请人工更新桥接实现"
        ]

    path = root / BRIDGE_PATH
    if not path.exists():
        return False, [f"缺少文件: {BRIDGE_PATH}"]
    _, eol, trailing = read_text_preserve_eol(path)
    changed = write_text_preserve_eol(path, CANONICAL_BRIDGE, eol, trailing)
    return changed, []


def patch_log_filter(root: Path) -> tuple[bool, list[str]]:
    path = root / LOG_FILTER_PATH
    if not path.exists():
        return False, [f"缺少文件: {LOG_FILTER_PATH}"]
    text, eol, trailing = read_text_preserve_eol(path)
    span = find_brace_block(text, r"public\s+static\s+class\s+RestrictedFeatures\b")
    if not span:
        return False, [f"{LOG_FILTER_PATH}: 未找到 public static class RestrictedFeatures"]
    updated = text[: span[0]] + CANONICAL_RESTRICTED_FEATURES_CLASS + text[span[1] :]
    changed = write_text_preserve_eol(path, updated, eol, trailing)
    return changed, []


def patch_lang_timezones(root: Path) -> tuple[bool, list[str]]:
    path = root / LANG_PATH
    if not path.exists():
        return False, [f"缺少文件: {LANG_PATH}"]
    text, eol, trailing = read_text_preserve_eol(path)
    pattern = re.compile(
        r"(private\s+static\s+readonly\s+HashSet<string>\s+_UnrestrictedTimeZones\s*=\s*\[\n)"
        r"(.*?)"
        r"(\n\s*\];)",
        re.DOTALL,
    )
    match = pattern.search(text)
    if not match:
        return False, [f"{LANG_PATH}: 未找到 _UnrestrictedTimeZones 集合初始化块"]

    prefix, inner, suffix = match.groups()
    existing_strings = set(re.findall(r'"([^"]+)"', inner))
    missing = [tz for tz in REQUIRED_UNRESTRICTED_TIMEZONES if tz not in existing_strings]
    if not missing:
        return False, []

    lines = inner.splitlines()
    indent = "        "
    for line in reversed(lines):
        m = re.match(r'^(\s*)"[^"]+"', line)
        if m:
            indent = m.group(1)
            break
    if lines and not lines[-1].rstrip().endswith(","):
        lines[-1] = lines[-1].rstrip() + ","
    for idx, tz in enumerate(missing):
        comma = "," if idx < len(missing) - 1 else ""
        lines.append(f'{indent}"{tz}"{comma}')

    new_inner = "\n".join(lines)
    updated = text[: match.start()] + prefix + new_inner + suffix + text[match.end() :]
    changed = write_text_preserve_eol(path, updated, eol, trailing)
    return changed, []


def patch_config_autoupdate(root: Path) -> tuple[bool, list[str]]:
    path = root / CONFIG_PATH
    if not path.exists():
        return False, [f"缺少文件: {CONFIG_PATH}"]
    text, eol, trailing = read_text_preserve_eol(path)
    pattern = re.compile(
        r'(\[ConfigItem<LauncherAutoUpdateBehavior>\("SystemSystemUpdate",\s*LauncherAutoUpdateBehavior\.)'
        r"(\w+)"
        r"(,\s*ConfigSource\.Local\)\])"
    )
    match = pattern.search(text)
    if not match:
        return False, [f"{CONFIG_PATH}: 未找到 SystemSystemUpdate 配置项"]
    if match.group(2) == "Disable":
        return False, []
    updated = pattern.sub(r"\1Disable\3", text, count=1)
    changed = write_text_preserve_eol(path, updated, eol, trailing)
    return changed, []


def patch_region_test(root: Path) -> tuple[bool, list[str]]:
    path = root / REGION_TEST_PATH
    if not path.exists():
        return False, [f"缺少文件: {REGION_TEST_PATH}"]
    _, eol, trailing = read_text_preserve_eol(path)
    changed = write_text_preserve_eol(path, CANONICAL_REGION_TEST, eol, trailing)
    return changed, []


def apply_all(root: Path) -> int:
    patchers = [
        ("RegionPolicy.cs", patch_region_policy),
        ("RestrictedFeaturesBridge.cs", patch_bridge),
        ("LogFilter.cs", patch_log_filter),
        ("Lang.cs", patch_lang_timezones),
        ("Config.cs", patch_config_autoupdate),
        ("RegionPolicyTest.cs", patch_region_test),
    ]
    all_errors: list[str] = []
    changed_files: list[str] = []
    for label, fn in patchers:
        changed, errors = fn(root)
        if errors:
            all_errors.extend(errors)
        elif changed:
            changed_files.append(label)

    if all_errors:
        print("[ERROR] 应用 Fork 补丁失败：", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    if changed_files:
        print(f"[OK] 已应用 Fork 补丁到：{', '.join(changed_files)}")
    else:
        print("[OK] 所有 Fork 补丁已是最新状态（无需修改）")
    return 0


def audit_all(root: Path) -> int:
    errors: list[str] = []

    # 1. 验证 RegionPolicy.cs
    rp_path = root / REGION_POLICY_PATH
    if not rp_path.exists():
        errors.append(f"缺少文件: {REGION_POLICY_PATH}")
    else:
        rp_text, _, _ = read_text_preserve_eol(rp_path)
        errors.extend(check_region_policy_api_compatibility(rp_text))
        if "public bool IsRestricted => false;" not in rp_text:
            errors.append(f"{REGION_POLICY_PATH}: RegionAssessment.IsRestricted 未固定为 false")
        if "RegionClassification.Mainland," in rp_text or '"china-time-zone-and-region"' in rp_text:
            errors.append(f"{REGION_POLICY_PATH}: 仍包含中国大陆限制判定逻辑")
        if '"CN"' in rp_text or '"156"' in rp_text or '"China Standard Time"' in rp_text:
            errors.append(f"{REGION_POLICY_PATH}: 仍包含中国地区/时区硬编码检测")

    # 2. 验证 RestrictedFeaturesBridge.cs
    br_path = root / BRIDGE_PATH
    if not br_path.exists():
        errors.append(f"缺少文件: {BRIDGE_PATH}")
    else:
        br_text, _, _ = read_text_preserve_eol(br_path)
        if "public bool IsRestricted => false;" not in br_text:
            errors.append(f"{BRIDGE_PATH}: IsRestricted 未固定为 false")
        if "public bool Check(string feature) => true;" not in br_text:
            errors.append(f"{BRIDGE_PATH}: Check 未固定返回 true")
        for forbidden in ("RegionPolicy", "Region.Feature.Restricted", "Region.Feature.Unknown", "CancelledException"):
            if forbidden in br_text:
                errors.append(f"{BRIDGE_PATH}: 仍包含受限逻辑关键字 `{forbidden}`")

    # 3. 验证 LogFilter.cs (IRestrictedFeatures & RestrictedFeatures)
    lf_path = root / LOG_FILTER_PATH
    if not lf_path.exists():
        errors.append(f"缺少文件: {LOG_FILTER_PATH}")
    else:
        lf_text, _, _ = read_text_preserve_eol(lf_path)
        members = parse_interface_members(lf_text)
        if members != EXPECTED_INTERFACE_MEMBERS:
            errors.append(
                f"{LOG_FILTER_PATH}: IRestrictedFeatures 成员变化 {sorted(members)} != {sorted(EXPECTED_INTERFACE_MEMBERS)}"
            )
        span = find_brace_block(lf_text, r"public\s+static\s+class\s+RestrictedFeatures\b")
        if not span:
            errors.append(f"{LOG_FILTER_PATH}: 未找到 RestrictedFeatures 类")
        else:
            rf_body = lf_text[span[0] : span[1]]
            if "public static bool IsRestricted => false;" not in rf_body:
                errors.append(f"{LOG_FILTER_PATH}: RestrictedFeatures.IsRestricted 未固定为 false")
            if "public static bool Check(string feature) => true;" not in rf_body:
                errors.append(f"{LOG_FILTER_PATH}: RestrictedFeatures.Check 未固定返回 true")
            if "return false;" in rf_body or "?? true" in rf_body:
                errors.append(f"{LOG_FILTER_PATH}: RestrictedFeatures 仍存在失败关闭（fail-closed）分支")

    # 4. 验证 Lang.cs 中国时区（含 macOS/Linux IANA 时区）
    lang_path = root / LANG_PATH
    if not lang_path.exists():
        errors.append(f"缺少文件: {LANG_PATH}")
    else:
        lang_text, _, _ = read_text_preserve_eol(lang_path)
        m = re.search(
            r"_UnrestrictedTimeZones\s*=\s*\[(.*?)\];",
            lang_text,
            re.DOTALL,
        )
        if not m:
            errors.append(f"{LANG_PATH}: 未找到 _UnrestrictedTimeZones")
        else:
            existing = set(re.findall(r'"([^"]+)"', m.group(1)))
            missing_tz = [tz for tz in REQUIRED_UNRESTRICTED_TIMEZONES if tz not in existing]
            if missing_tz:
                errors.append(f"{LANG_PATH}: _UnrestrictedTimeZones 缺少时区 {missing_tz}")

    # 5. 验证 Config.cs 默认关闭自动更新
    cfg_path = root / CONFIG_PATH
    if not cfg_path.exists():
        errors.append(f"缺少文件: {CONFIG_PATH}")
    else:
        cfg_text, _, _ = read_text_preserve_eol(cfg_path)
        if not re.search(
            r'\[ConfigItem<LauncherAutoUpdateBehavior>\("SystemSystemUpdate",\s*LauncherAutoUpdateBehavior\.Disable,\s*ConfigSource\.Local\)\]',
            cfg_text,
        ):
            errors.append(f"{CONFIG_PATH}: SystemSystemUpdate 默认值不是 LauncherAutoUpdateBehavior.Disable")

    # 6. 验证 RegionPolicyTest.cs
    rt_path = root / REGION_TEST_PATH
    if not rt_path.exists():
        errors.append(f"缺少文件: {REGION_TEST_PATH}")
    else:
        rt_text, _, _ = read_text_preserve_eol(rt_path)
        if "Assert.IsTrue(result.IsRestricted)" in rt_text:
            errors.append(f"{REGION_TEST_PATH}: 仍在断言中国大陆受限")
        if "RegionSignalsNeverRestrict" not in rt_text or "RestrictedFeaturesAlwaysAllowInFork" not in rt_text:
            errors.append(f"{REGION_TEST_PATH}: 缺少 Fork 无限制回归测试用例")

    # 7. 全局扫描：防止上游在其他位置新增绕过或新的中国大陆限制机制
    scan_roots = [
        "PCL.Core",
        "PCL.Core.UI",
        "PCL.Platform",
        "PCL.Launcher.Core",
        "PCL.Launcher",
    ]
    rules: list[tuple[re.Pattern[str], set[str], str]] = [
        (
            re.compile(r'"Region\.Feature\.(?:Restricted|Unknown)"'),
            set(),
            "发现引用区域限制错误提示键（疑似新增地区拦截）",
        ),
        (
            re.compile(r"\bRegionClassification\.Mainland\b"),
            set(),
            "发现引用 RegionClassification.Mainland（疑似新增中国大陆限制判断）",
        ),
        (
            re.compile(r"\bRegionPolicy\.(?:Evaluate|ReadWindowsSignals)\b"),
            set(),
            "发现直接调用 RegionPolicy（疑似绕过 RestrictedFeatures 新增限制）",
        ),
        (
            re.compile(r"(?:\.Platform\.Region\b|\bIRegionSignalProvider\b)"),
            {
                "PCL.Core/Platform/IRegionSignalProvider.cs",
                "PCL.Core/Platform/PlatformModule.cs",
                "PCL.Core/App/Region/RegionPolicy.cs",
                "PCL.Platform/PlatformServiceRegistration.cs",
                "PCL.Platform/Windows/WindowsRegionSignalProvider.cs",
                "PCL.Platform/Posix/PosixRegionSignalProvider.cs",
            },
            "发现新增对底层区域信号提供器的引用",
        ),
        (
            re.compile(r"\b(?:GetUserDefaultGeoName|GetUserGeoID|GetGeoInfoW)\b"),
            {
                "PCL.Platform/Windows/WindowsRegionSignalProvider.cs",
            },
            "发现新增 Windows 地理区域 P/Invoke 调用",
        ),
        (
            re.compile(r":\s*IRestrictedFeatures\b"),
            {
                "PCL.Launcher/UI/Bridges/RestrictedFeaturesBridge.cs",
            },
            "发现新增 IRestrictedFeatures 实现类",
        ),
        (
            re.compile(r'"(?:China Standard Time|Asia/Shanghai|Asia/Urumqi)"'),
            {
                "PCL.Core/App/Localization/Lang.cs",
            },
            "发现新增中国时区硬编码判断（请人工审查是否为新的地区限制）",
        ),
    ]

    for rel_dir in scan_roots:
        base_dir = root / rel_dir
        if not base_dir.exists():
            continue
        for cs_file in sorted(base_dir.rglob("*.cs")):
            parts = cs_file.relative_to(root).parts
            if "bin" in parts or "obj" in parts:
                continue
            rel_posix = cs_file.relative_to(root).as_posix()
            content, _, _ = read_text_preserve_eol(cs_file)
            for idx, line in enumerate(content.splitlines(), start=1):
                stripped = line.strip()
                if stripped.startswith("//"):
                    continue
                for pattern, allowlist, message in rules:
                    if rel_posix in allowlist:
                        continue
                    if pattern.search(line):
                        errors.append(f"{rel_posix}:{idx}: {message} -> {stripped}")

    if errors:
        print("[FAIL] Fork 无限制审计未通过：", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("[PASS] Fork 无限制审计通过：未发现中国大陆地区限制或绕过逻辑。")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="应用并审计 PCL-CE Fork 去中国大陆限制补丁"
    )
    parser.add_argument("--apply", action="store_true", help="幂等应用 Fork 补丁")
    parser.add_argument("--check", action="store_true", help="审计当前工作区是否无中国大陆限制")
    args = parser.parse_args(argv)

    if not args.apply and not args.check:
        args.apply = True
        args.check = True

    if args.apply:
        rc = apply_all(REPO_ROOT)
        if rc != 0:
            return rc
    if args.check:
        rc = audit_all(REPO_ROOT)
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
