#requires -Version 5.1
<#
.SYNOPSIS
    在"当前已打开的 TIA 工程"里批量创建变量（只新增，不删除任何东西）。
.DESCRIPTION
    SpecJson 格式：[{"n":"变量名","t":"Bool|Int|Real|Time|...","a":"%M100.0"}, ...]
    与 Consolidate-Tags.ps1 的区别：本脚本不清表、不清变量，安全可重复执行（已存在则跳过）。
#>
param(
    [Parameter(Mandatory = $true)][string]$SpecJson,
    [string]$TableName = 'Standard-Variablentabelle',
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
public static class TagResolver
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
            Assembly cached;
            if (_cache.TryGetValue(name, out cached)) return cached;
            foreach (string dir in _dirs)
            {
                string candidate = Path.Combine(dir, name + ".dll");
                if (File.Exists(candidate)) { try { Assembly asm = Assembly.LoadFrom(candidate); _cache[name] = asm; return asm; } catch { } }
            }
        }
        return null;
    }
}
'@
[TagResolver]::Init($probeDirs)
Add-Type -Path (Join-Path $apiPath 'Siemens.Engineering.dll')

function Invoke-Generic($target, [string]$name, [Type]$typeArg) {
    $mi = $target.GetType().GetMethods() | Where-Object { $_.Name -eq $name -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 0 } | Select-Object -First 1
    return $mi.MakeGenericMethod($typeArg).Invoke($target, @())
}

$spec = Get-Content -Path $SpecJson -Raw -Encoding UTF8 | ConvertFrom-Json

$procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
$target = $procs | Where-Object { $_.ProjectPath } | Select-Object -First 1
if (-not $target) { throw '没有正在运行的 TIA 实例（需先打开工程）。' }
$tia = $target.Attach()
try {
    $project = @($tia.Projects)[0]
    $plc = $null
    foreach ($device in $project.Devices) {
        foreach ($item in $device.DeviceItems) {
            $sc = $null
            try { $sc = Invoke-Generic $item 'GetService' ([Siemens.Engineering.HW.Features.SoftwareContainer]) } catch { }
            if ($sc -and $sc.Software.GetType().Name -eq 'PlcSoftware') { $plc = $sc.Software; break }
        }
        if ($plc) { break }
    }
    if (-not $plc) { throw '未找到 PLC 软件。' }

    $tables = @($plc.TagTableGroup.TagTables)
    $table = $tables | Where-Object { $_.Name -eq $TableName } | Select-Object -First 1
    if (-not $table) { $table = $tables[0] }
    Write-Output ('tag table: ' + $table.Name)

    $existing = @{}
    foreach ($tag in @($table.Tags)) { $existing[[string]$tag.Name] = $true }

    $ok = 0; $skip = 0; $fail = 0
    foreach ($p in $spec) {
        $n = [string]$p.n
        if ($existing.ContainsKey($n)) { Write-Output ('SKIP(已存在) ' + $n); $skip++; continue }
        try {
            $null = $table.Tags.Create($n, [string]$p.t, [string]$p.a)
            Write-Output ('CREATE ' + $n + ' ' + $p.t + ' ' + $p.a)
            $ok++
        }
        catch {
            Write-Output ('FAIL ' + $n + ': ' + $_.Exception.Message)
            $fail++
        }
    }
    Write-Output ("created={0} skipped={1} failed={2}" -f $ok, $skip, $fail)
}
finally { $tia.Dispose() }
