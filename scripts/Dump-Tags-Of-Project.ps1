#requires -Version 5.1
param(
    [Parameter(Mandatory = $true)][string]$ProjectPath,
    [string]$OutFile = '',
    [string]$FilterRegex = '.',
    [string]$PortalRoot = 'F:\Program Files\Siemens\Automation\Portal V17'
)
$ErrorActionPreference = 'Stop'
$apiPath = Join-Path $PortalRoot 'PublicAPI\V17'
$probeDirs = @((Join-Path $PortalRoot 'Bin'), (Join-Path $PortalRoot 'Bin\PublicAPI'), $apiPath)

Add-Type -TypeDefinition @"
using System;
using System.IO;
using System.Reflection;
using System.Collections.Generic;
public static class TagResolver
{
    private static string[] _dirs;
    private static readonly Dictionary<string, Assembly> _cache = new Dictionary<string, Assembly>();
    public static void Init(string[] dirs) { _dirs = dirs; AppDomain.CurrentDomain.AssemblyResolve += OnResolve; }
    private static Assembly OnResolve(object sender, ResolveEventArgs e)
    {
        string name = new AssemblyName(e.Name).Name;
        lock (_cache)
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
"@
[TagResolver]::Init($probeDirs)
Add-Type -Path (Join-Path $apiPath 'Siemens.Engineering.dll')

function Invoke-Generic($target, [string]$name, [Type]$typeArg) {
    $mi = $target.GetType().GetMethods() | Where-Object { $_.Name -eq $name -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 0 } | Select-Object -First 1
    if (-not $mi) { return $null }
    return $mi.MakeGenericMethod($typeArg).Invoke($target, @())
}

$procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
$target = $null
foreach ($pr in $procs) {
    $pp = [string]$pr.ProjectPath
    if (-not $pp) { continue }
    try {
        if ((New-Object System.IO.FileInfo($pp)).FullName.ToLower() -eq (New-Object System.IO.FileInfo($ProjectPath)).FullName.ToLower()) { $target = $pr; break }
    } catch { }
}
if (-not $target) { throw ('No TIA instance has this project open: ' + $ProjectPath) }
$tia = $target.Attach()
try {
    $project = $null
    foreach ($p in $tia.Projects) {
        if ($p.Path -and (([string]$p.Path).ToLower() -eq $ProjectPath.ToLower())) { $project = $p; break }
    }
    if (-not $project) { $project = @($tia.Projects)[0] }
    $lines = New-Object System.Collections.Generic.List[string]
    foreach ($device in $project.Devices) {
        foreach ($item in $device.DeviceItems) {
            $sc = $null
            try { $sc = Invoke-Generic $item 'GetService' ([Siemens.Engineering.HW.Features.SoftwareContainer]) } catch { }
            if (-not $sc) { continue }
            $plc = $sc.Software
            if ($plc.GetType().Name -ne 'PlcSoftware') { continue }
            foreach ($table in $plc.TagTableGroup.TagTables) {
                foreach ($tag in $table.Tags) {
                    if ($tag.Name -match $FilterRegex) {
                        $dt = ''
                        try { $dt = [string]$tag.DataType } catch { }
                        $lines.Add(($tag.Name + "`t" + [string]$tag.LogicalAddress + "`t" + $dt))
                    }
                }
            }
            break
        }
    }
    if ($OutFile) { [System.IO.File]::WriteAllLines($OutFile, $lines, (New-Object System.Text.UTF8Encoding($false))) }
    foreach ($l in $lines) { Write-Output $l }
}
finally { $tia.Dispose() }
