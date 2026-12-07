#requires -Version 5.1
<#
.SYNOPSIS
    换设备部署自检：检查本机是否满足博图 PLC 编程 skill 的运行条件。
.DESCRIPTION
    检查项：PowerShell 版本、TIA Portal/Openness 安装与 DLL、Openness 用户组权限、
    Python、git、当前打开的 TIA 实例。只读检查，不修改任何东西。
.EXAMPLE
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Check-Environment.ps1
#>
param(
    [string]$PortalRoot
)
$ErrorActionPreference = 'Continue'
$ok = 0; $warn = 0; $fail = 0

function Line($level, $msg) {
    switch ($level) {
        'OK'   { $script:ok++;   Write-Host ('[OK]   ' + $msg) -ForegroundColor Green }
        'WARN' { $script:warn++; Write-Host ('[WARN] ' + $msg) -ForegroundColor Yellow }
        'FAIL' { $script:fail++; Write-Host ('[FAIL] ' + $msg) -ForegroundColor Red }
    }
}

Write-Host '=== 1. PowerShell ==='
$v = $PSVersionTable.PSVersion
if ($v.Major -eq 5) { Line OK ("PowerShell {0}（Openness 脚本要求 5.1，可用）" -f $v) }
else { Line FAIL ("PowerShell {0}：请改用 Windows PowerShell 5.1（powershell.exe）" -f $v) }

Write-Host '=== 2. TIA Portal / Openness ==='
$candidates = @()
if ($PortalRoot) { $candidates += $PortalRoot }
foreach ($drive in @('C', 'D', 'E', 'F', 'G')) {
    foreach ($ver in @('V17', 'V18', 'V19', 'V20')) {
        $candidates += ('{0}:\Program Files\Siemens\Automation\Portal {1}' -f $drive, $ver)
    }
}
$found = @()
foreach ($c in $candidates) {
    if (Test-Path (Join-Path $c 'PublicAPI\V17\Siemens.Engineering.dll')) { $found += $c }
}
if ($found.Count -gt 0) {
    Line OK ("找到 TIA Openness：{0}" -f ($found -join '; '))
    Line OK ("脚本建议参数：-PortalRoot {0}" -f $found[0])
} else {
    Line FAIL '未找到 PublicAPI\V17\Siemens.Engineering.dll —— 确认已安装 TIA Portal V17（含 Openness）'
}

Write-Host '=== 3. Openness 权限组 ==='
try {
    $me = [System.Security.Principal.WindowsIdentity]::GetCurrent()
    $groups = $me.Groups | ForEach-Object { try { $_.Translate([System.Security.Principal.NTAccount]).Value } catch { '' } }
    if ($groups -match 'Siemens TIA Openness') { Line OK '当前用户已在 Siemens TIA Openness 组' }
    else { Line WARN '未检测到 Siemens TIA Openness 组：访问可能被拒绝（加入该组后需重新登录）' }
} catch { Line WARN '无法读取用户组信息' }

Write-Host '=== 4. Python ==='
$py = Get-Command python -ErrorAction SilentlyContinue
if ($py) {
    $pv = (& python --version 2>&1) -join ' '
    Line OK ("Python: {0} ({1})" -f $pv, $py.Source)
    & python -c "import pypdf" 2>$null
    if ($LASTEXITCODE -eq 0) { Line OK 'pypdf 已安装（手册检索需要）' }
    else { Line WARN 'pypdf 未安装：检索 PDF 手册前执行  python -m pip install pypdf' }
} else { Line WARN '未找到 python：LAD 生成/解析脚本需要 Python 3.10+' }

Write-Host '=== 5. git（可选） ==='
$gitPath = $null
$g = Get-Command git -ErrorAction SilentlyContinue
if ($g) { $gitPath = $g.Source }
else {
    foreach ($gp in @('C:\Program Files\Git\cmd\git.exe', 'C:\Program Files (x86)\Git\cmd\git.exe')) {
        if (Test-Path $gp) { $gitPath = $gp; break }
    }
}
if ($gitPath) { Line OK ('git: ' + (& $gitPath --version)) } else { Line WARN '未安装 git（只影响从 GitHub 更新 skill）' }

Write-Host '=== 6. 运行中的 TIA 实例 ==='
if ($found.Count -gt 0) {
    $root = $found[0]
    $apiPath = Join-Path $root 'PublicAPI\V17'
    $probeDirs = @((Join-Path $root 'Bin'), (Join-Path $root 'Bin\PublicAPI'), $apiPath)
    $cs = @"
using System;
using System.IO;
using System.Reflection;
using System.Collections.Generic;
public static class CheckEnvResolver
{
    private static string[] _dirs;
    private static readonly Dictionary<string, Assembly> _cache = new Dictionary<string, Assembly>();
    private static readonly object _lock = new object();
    public static void Init(string[] dirs) { _dirs = dirs; AppDomain.CurrentDomain.AssemblyResolve += OnResolve; }
    private static Assembly OnResolve(object sender, ResolveEventArgs e)
    {
        string name = new AssemblyName(e.Name).Name;
        lock (_lock)
        {
            Assembly c;
            if (_cache.TryGetValue(name, out c)) return c;
            foreach (string dir in _dirs)
            {
                string cand = Path.Combine(dir, name + ".dll");
                if (File.Exists(cand)) { try { Assembly a = Assembly.LoadFrom(cand); _cache[name] = a; return a; } catch { } }
            }
        }
        return null;
    }
}
"@
    try {
        Add-Type -TypeDefinition $cs
        [CheckEnvResolver]::Init($probeDirs)
        Add-Type -Path (Join-Path $apiPath 'Siemens.Engineering.dll') -ErrorAction Stop
        $procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
        if ($procs.Count -eq 0) { Line WARN '没有运行中的 TIA（执行脚本前先打开 TIA 和工程）' }
        else {
            Line OK ("运行中 TIA 实例：{0} 个" -f $procs.Count)
            foreach ($p in $procs) { if ($p.ProjectPath) { Line OK ('  工程：' + $p.ProjectPath) } }
        }
    } catch { Line WARN ('无法枚举 TIA 实例：' + $_.Exception.Message) }
}

Write-Host ''
Write-Host ("=== 结果：OK={0}  WARN={1}  FAIL={2} ===" -f $ok, $warn, $fail) -ForegroundColor Cyan
if ($fail -gt 0) { Write-Host '存在 FAIL 项，请先解决后再使用 skill。' -ForegroundColor Red; exit 1 }
if ($warn -gt 0) { Write-Host '存在 WARN 项：多数功能可用，按提示补齐更稳。' -ForegroundColor Yellow }
Write-Host '自检通过：List-Tia.ps1 → Go-Offline.ps1 → Manage-Blocks.ps1 -ExportBlock ...' -ForegroundColor Green
exit 0
