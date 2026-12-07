#requires -Version 5.1
param(
    [Parameter(Mandatory = $true)][string]$ProjectPath,
    [Parameter(Mandatory = $true)][string]$ExportBlock,
    [Parameter(Mandatory = $true)][string]$ExportTo,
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
public static class BkResolver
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
[BkResolver]::Init($probeDirs)
Add-Type -Path (Join-Path $apiPath 'Siemens.Engineering.dll')

function Invoke-Generic($target, [string]$name, [Type]$typeArg) {
    $mi = $target.GetType().GetMethods() | Where-Object { $_.Name -eq $name -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 0 } | Select-Object -First 1
    if (-not $mi) { return $null }
    return $mi.MakeGenericMethod($typeArg).Invoke($target, @())
}

$procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
Write-Output ('TIA instances: ' + $procs.Count)
foreach ($pr in $procs) { Write-Output ('  path=[%s]' -f ([string]$pr.ProjectPath)) }
$target = $null
foreach ($pr in $procs) {
    $pp = [string]$pr.ProjectPath
    if ($pp) {
        try {
            if ((New-Object System.IO.FileInfo($pp)).FullName.ToLower() -eq (New-Object System.IO.FileInfo($ProjectPath)).FullName.ToLower()) { $target = $pr; break }
        } catch { }
    }
}
if (-not $target) { throw 'No TIA instance has this project open: ' + $ProjectPath }
$tia = $target.Attach()
try {
    $project = $null
    foreach ($p in $tia.Projects) {
        if ($p.Path -and (([string]$p.Path).ToLower() -eq $ProjectPath.ToLower())) { $project = $p; break }
    }
    if (-not $project) {
        Write-Output ('Opening project: ' + $ProjectPath)
        $fi = New-Object System.IO.FileInfo($ProjectPath)
        $project = $tia.Projects.Open($fi)
    }
    Write-Output ('Project: ' + $project.Name + ' [' + $project.Path + ']')
    $plc = $null
    foreach ($device in $project.Devices) {
        foreach ($item in $device.DeviceItems) {
            $sc = $null
            try { $sc = Invoke-Generic $item 'GetService' ([Siemens.Engineering.HW.Features.SoftwareContainer]) } catch { }
            if ($sc -and $sc.Software.GetType().Name -eq 'PlcSoftware') { $plc = $sc.Software; break }
        }
        if ($plc) { break }
    }
    if (-not $plc) { throw 'No PlcSoftware found.' }
    # make sure the project is offline so blocks can be exported
    foreach ($device in $project.Devices) {
        foreach ($item in $device.DeviceItems) {
            $online = $null
            try { $online = Invoke-Generic $item 'GetService' ([Siemens.Engineering.Online.OnlineProvider]) } catch { }
            if (-not $online) { continue }
            Write-Output ('online state: ' + $online.State)
            if (([string]$online.State) -ne 'Offline') {
                try { $online.GoOffline(); Write-Output 'GoOffline OK' } catch { Write-Output ('GoOffline failed: ' + $_.Exception.Message) }
                Start-Sleep -Seconds 2
            }
            break
        }
    }
    Write-Output 'Blocks:'
    foreach ($b in $plc.BlockGroup.Blocks) { Write-Output ('  ' + $b.Name + ' (No.' + $b.Number + ')') }
    $b = $plc.BlockGroup.Blocks | Where-Object { $_.Name -eq $ExportBlock } | Select-Object -First 1
    if (-not $b) { throw ('Block not found: ' + $ExportBlock) }
    $b.Export((New-Object System.IO.FileInfo($ExportTo)), [Siemens.Engineering.ExportOptions]::WithDefaults)
    Write-Output ('Exported: ' + $ExportTo)
}
finally { $tia.Dispose() }
