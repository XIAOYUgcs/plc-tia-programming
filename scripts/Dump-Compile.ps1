#requires -Version 5.1
param([string]$PortalRoot = 'F:\Program Files\Siemens\Automation\Portal V17')
$ErrorActionPreference = 'Continue'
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
    return $mi.MakeGenericMethod($typeArg).Invoke($target, @())
}

function Dump-Msg($m, $indent) {
    $pad = ' ' * $indent
    $text = ''
    try { $text = [string]$m.Message } catch { }
    $desc = ''
    try { $desc = [string]$m.Description } catch { }
    $state = ''
    try { $state = [string]$m.State } catch { }
    Write-Output ("{0}[{1}] {2} {3}" -f $pad, $state, $text, $desc)
    try {
        foreach ($c in $m.Messages) { Dump-Msg $c ($indent + 2) }
    } catch { }
}

$procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
$target = $procs | Where-Object { $_.ProjectPath } | Select-Object -First 1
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
    $compiler = Invoke-Generic $plc 'GetService' ([Siemens.Engineering.Compiler.ICompilable])
    $result = $compiler.Compile()
    Write-Output ("state={0} errors={1} warnings={2}" -f $result.State, $result.ErrorCount, $result.WarningCount)
    foreach ($m in $result.Messages) { Dump-Msg $m 0 }
}
finally { $tia.Dispose() }
