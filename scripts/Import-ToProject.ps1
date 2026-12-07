#requires -Version 5.1
<#
.SYNOPSIS
    往"已存在的工程"里导入块：打开 → 建变量 → 导入块 → 编译 → 保存 → 导出 → 关闭。
.DESCRIPTION
    用于借用"GUI 手工新建的工程"的完整指令库（无头新建的工程缺系统指令库）。
    工程若正被 TIA 打开，会报错；请先关闭 TIA 或改用 Attach 版脚本。
.PARAMETER ProjectPath
    .ap17 文件路径
.PARAMETER TagJson
    变量清单 JSON（可选）
.PARAMETER ImportXml
    块 XML，多个用 ; 分隔
.PARAMETER ExportDir
    编译后把一致块导出到该目录（可选）
#>
param(
    [Parameter(Mandatory = $true)][string]$ProjectPath,
    [string]$TagJson,
    [string]$ImportXml,
    [string]$ExportDir,
    [string]$PortalRoot = 'F:\Program Files\Siemens\Automation\Portal V17'
)
$ErrorActionPreference = 'Continue'
$apiPath = Join-Path $PortalRoot 'PublicAPI\V17'
$probeDirs = @((Join-Path $PortalRoot 'Bin'), (Join-Path $PortalRoot 'Bin\PublicAPI'), $apiPath)
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Reflection;
using System.Collections.Generic;
public static class ImpResolver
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
'@
[ImpResolver]::Init($probeDirs)
Add-Type -Path (Join-Path $apiPath 'Siemens.Engineering.dll')

function Invoke-Generic($target, [string]$name, [Type]$typeArg) {
    $mi = $target.GetType().GetMethods() | Where-Object { $_.Name -eq $name -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 0 } | Select-Object -First 1
    return $mi.MakeGenericMethod($typeArg).Invoke($target, @())
}

$tia = New-Object Siemens.Engineering.TiaPortal([Siemens.Engineering.TiaPortalMode]::WithoutUserInterface)
try {
    $project = $tia.Projects.Open((New-Object IO.FileInfo($ProjectPath)))
    Write-Output ('opened: ' + $project.Path)

    $plc = $null
    foreach ($device in $project.Devices) {
        foreach ($item in $device.DeviceItems) {
            $sc = $null
            try { $sc = Invoke-Generic $item 'GetService' ([Siemens.Engineering.HW.Features.SoftwareContainer]) } catch { }
            if ($sc -and $sc.Software.GetType().Name -eq 'PlcSoftware') { $plc = $sc.Software; break }
        }
        if ($plc) { break }
    }
    if (-not $plc) { throw 'PLC software not found.' }
    Write-Output ('plc: ' + $plc.Name)

    if ($TagJson -and (Test-Path $TagJson)) {
        $spec = Get-Content -Path $TagJson -Raw -Encoding UTF8 | ConvertFrom-Json
        $table = @($plc.TagTableGroup.TagTables)[0]
        $existing = @{}
        foreach ($t in @($table.Tags)) { $existing[[string]$t.Name] = $true }
        $ok = 0; $fail = 0
        foreach ($p in $spec) {
            if ($existing.ContainsKey([string]$p.n)) { continue }
            try { $null = $table.Tags.Create([string]$p.n, [string]$p.t, [string]$p.a); $ok++ }
            catch { Write-Output ('TAG FAIL ' + $p.n + ': ' + $_.Exception.Message); $fail++ }
        }
        Write-Output ("tags created={0} failed={1}" -f $ok, $fail)
    }

    if ($ImportXml) {
        foreach ($x in ($ImportXml -split ';' | Where-Object { $_ })) {
            if (-not (Test-Path $x)) { Write-Output ('SKIP missing: ' + $x); continue }
            try {
                $null = $plc.BlockGroup.Blocks.Import((New-Object IO.FileInfo($x)), [Siemens.Engineering.ImportOptions]::Override)
                Write-Output ('imported: ' + [IO.Path]::GetFileNameWithoutExtension($x))
            }
            catch {
                Write-Output ('IMPORT FAIL ' + [IO.Path]::GetFileNameWithoutExtension($x) + ':')
                $e = $_.Exception
                $depth = 0
                while ($e -and $depth -lt 6) {
                    $m = [string]$e.Message
                    foreach ($line in ($m -split "`n")) {
                        $t = $line.Trim()
                        if ($t -and $t -notmatch '^Error when calling method' -and $t -notmatch '^Exception calling') { Write-Output ('   ' + $t) }
                    }
                    $e = $e.InnerException
                    $depth++
                }
            }
        }
    }

    $compiler = Invoke-Generic $plc 'GetService' ([Siemens.Engineering.Compiler.ICompilable])
    $result = $compiler.Compile()
    Write-Output ("COMPILE state={0} errors={1} warnings={2}" -f $result.State, $result.ErrorCount, $result.WarningCount)
    $n = 0
    foreach ($m in $result.Messages) {
        $txt = ''
        try { $txt = [string]$m.Message } catch { }
        if ($txt -and $n -lt 12) { Write-Output ('  msg: ' + $txt); $n++ }
    }
    $project.Save()
    Write-Output 'saved'

    if ($ExportDir) {
        New-Item -ItemType Directory -Force -Path $ExportDir | Out-Null
        foreach ($b in $plc.BlockGroup.Blocks) {
            try {
                if ($b.IsConsistent) {
                    $out = Join-Path $ExportDir ($b.Name + '.xml')
                    if (Test-Path $out) { Remove-Item $out -Force -ErrorAction SilentlyContinue }
                    $b.Export((New-Object IO.FileInfo($out)), [Siemens.Engineering.ExportOptions]::WithDefaults)
                    Write-Output ('exported: ' + $b.Name)
                }
                else { Write-Output ('INCONSISTENT (skip): ' + $b.Name) }
            }
            catch { Write-Output ('EXPORT FAIL ' + $b.Name + ': ' + $_.Exception.Message) }
        }
    }
    $project.Close()
    Write-Output 'closed'
}
finally { $tia.Dispose() }
