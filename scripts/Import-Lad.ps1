#requires -Version 5.1
<#
.SYNOPSIS
    Import an Openness block XML into the running project's PLC and compile it.
#>
param(
    [Parameter(Mandatory = $true)][string]$Xml,
    [string]$PortalRoot = 'F:\Program Files\Siemens\Automation\Portal V17',
    [switch]$NoCompile
)
$ErrorActionPreference = 'Stop'
$apiPath = Join-Path $PortalRoot 'PublicAPI\V17'
$probeDirs = @((Join-Path $PortalRoot 'Bin'), (Join-Path $PortalRoot 'Bin\PublicAPI'), $apiPath)
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Reflection;
using System.Collections.Generic;
public static class OpennessResolver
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
[OpennessResolver]::Init($probeDirs)
Add-Type -Path (Join-Path $apiPath 'Siemens.Engineering.dll')

function Invoke-Generic($target, [string]$name, [Type]$typeArg) {
    $mi = $target.GetType().GetMethods() | Where-Object { $_.Name -eq $name -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 0 } | Select-Object -First 1
    if (-not $mi) { return $null }
    return $mi.MakeGenericMethod($typeArg).Invoke($target, @())
}

$procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
$target = $procs | Where-Object { $_.ProjectPath } | Select-Object -First 1
if (-not $target) { throw 'No TIA Portal instance with an open project.' }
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
    if (-not $plc) { throw 'No PlcSoftware found.' }

    Write-Output ("Importing: {0}" -f $Xml)
    $fi = New-Object System.IO.FileInfo($Xml)
    $block = $plc.BlockGroup.Blocks.Import($fi, [Siemens.Engineering.ImportOptions]::Override)
    Write-Output ("Imported block: {0} (No.{1})" -f $block.Name, $block.Number)

    if (-not $NoCompile) {
        Write-Output 'Compiling PLC ...'
        $compiler = Invoke-Generic $plc 'GetService' ([Siemens.Engineering.Compiler.ICompilable])
        $result = $compiler.Compile()
        Write-Output ("Compile: state={0} errors={1} warnings={2}" -f $result.State, $result.ErrorCount, $result.WarningCount)
        foreach ($msg in $result.Messages) {
            Write-Output ("  [{0}] {1}" -f $msg.State, $msg.Message)
        }
    }
}
finally { $tia.Dispose() }
