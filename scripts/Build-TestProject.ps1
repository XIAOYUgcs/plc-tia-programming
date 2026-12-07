#requires -Version 5.1
<#
.SYNOPSIS
    一键：新建 V17 工程 + 加 S7-1200 CPU + 建变量 + 导入 LAD 块 + 编译 + 保存 + 导出。
.DESCRIPTION
    用于"没人配合也能自测指令 XML"：无需 TIA 界面，全程 Openness 无头模式。
    重复运行会覆盖同名工程（先删旧目录）。
.PARAMETER ProjectDir
    工程目录（例如 G:\PLC项目\PLC-skill\自测工程），会生成 <ProjectDir>\自测工程.ap17
.PARAMETER CpuOrder
    CPU 订货号+固件，默认 6ES7 211-1AE40-0XB0/V4.5（1211C FW4.5）
.PARAMETER TagJson
    变量清单 JSON：[{"n":"名","t":"Bool|Int|Real|Time","a":"%M0.0"}]（可选）
.PARAMETER ImportXml
    要导入的块 XML 路径数组（可选）
.PARAMETER ExportDir
    导入成功且编译后，导出这些块到该目录（可选）
#>
param(
    [string]$ProjectDir = 'G:\PLC项目\PLC-skill\自测工程',
    [string]$ProjectName = '自测工程',
    [string]$CpuOrder = '6ES7 211-1AE40-0XB0/V4.5',
    [string]$TagJson,
    [string]$ImportXml,   # 多个文件用 ; 分隔
    [string]$ExportDir,
    [switch]$KeepExisting,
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
public static class BuildResolver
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
[BuildResolver]::Init($probeDirs)
Add-Type -Path (Join-Path $apiPath 'Siemens.Engineering.dll')

function Invoke-Generic($target, [string]$name, [Type]$typeArg) {
    $mi = $target.GetType().GetMethods() | Where-Object { $_.Name -eq $name -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 0 } | Select-Object -First 1
    return $mi.MakeGenericMethod($typeArg).Invoke($target, @())
}

function Find-Plc($project) {
    foreach ($device in $project.Devices) {
        foreach ($item in $device.DeviceItems) {
            $sc = $null
            try { $sc = Invoke-Generic $item 'GetService' ([Siemens.Engineering.HW.Features.SoftwareContainer]) } catch { }
            if ($sc -and $sc.Software.GetType().Name -eq 'PlcSoftware') { return $sc.Software }
        }
    }
    return $null
}

$path = Join-Path $ProjectDir $ProjectName
if (-not $KeepExisting -and (Test-Path $ProjectDir)) {
    try { Remove-Item $ProjectDir -Recurse -Force; Write-Output ('removed old: ' + $ProjectDir) } catch { Write-Output ('WARN cannot remove old dir: ' + $_.Exception.Message) }
}
New-Item -ItemType Directory -Force -Path $ProjectDir | Out-Null

$tia = New-Object Siemens.Engineering.TiaPortal([Siemens.Engineering.TiaPortalMode]::WithoutUserInterface)
try {
    $project = $tia.Projects.Create($path, $ProjectName)
    Write-Output ('project: ' + $project.Path)

    $device = $project.Devices.CreateWithItem("OrderNumber:$CpuOrder", 'PLC_1', 'S7-1200 station_1')
    Write-Output ('device: ' + $device.Name)

    $plc = Find-Plc $project
    if (-not $plc) { throw 'PLC software not found after device creation.' }

    if ($TagJson -and (Test-Path $TagJson)) {
        $spec = Get-Content -Path $TagJson -Raw -Encoding UTF8 | ConvertFrom-Json
        $table = @($plc.TagTableGroup.TagTables)[0]
        $ok = 0; $fail = 0
        foreach ($p in $spec) {
            try { $null = $table.Tags.Create([string]$p.n, [string]$p.t, [string]$p.a); $ok++ }
            catch { Write-Output ('TAG FAIL ' + $p.n + ': ' + $_.Exception.Message); $fail++ }
        }
        Write-Output ("tags created={0} failed={1}" -f $ok, $fail)
    }

    if ($ImportXml) {
        foreach ($x in ($ImportXml -split ';' | Where-Object { $_ })) {
            if (-not (Test-Path $x)) { Write-Output ('SKIP missing: ' + $x); continue }
            $blockName = [IO.Path]::GetFileNameWithoutExtension($x)
            try {
                $null = $plc.BlockGroup.Blocks.Import((New-Object IO.FileInfo($x)), [Siemens.Engineering.ImportOptions]::Override)
                Write-Output ('imported: ' + $blockName)
            }
            catch {
                Write-Output ('IMPORT FAIL ' + $blockName + ': ' + $_.Exception.Message)
                $e = $_.Exception
                while ($e.InnerException) { $e = $e.InnerException }
                Write-Output ('   detail: ' + $e.Message)
            }
        }
    }

    $compiler = Invoke-Generic $plc 'GetService' ([Siemens.Engineering.Compiler.ICompilable])
    $result = $compiler.Compile()
    Write-Output ("COMPILE state={0} errors={1} warnings={2}" -f $result.State, $result.ErrorCount, $result.WarningCount)
    $i = 0
    foreach ($m in $result.Messages) {
        if ($i -lt 20) {
            $t = ''
            try { $t = [string]$m.Message } catch { }
            Write-Output ('  msg: ' + $t)
        }
        $i++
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
                else { Write-Output ('INCONSISTENT (skip export): ' + $b.Name) }
            }
            catch { Write-Output ('EXPORT FAIL ' + $b.Name + ': ' + $_.Exception.Message) }
        }
    }
}
finally { $tia.Dispose() }
