#requires -Version 5.1
<#
.SYNOPSIS
    打印当前打开工程里的设备/CPU 型号、固件、订货号（判断指令集是否支持某指令）。
#>
param([string]$PortalRoot = 'F:\Program Files\Siemens\Automation\Portal V17')
$ErrorActionPreference = 'Continue'
$apiPath = Join-Path $PortalRoot 'PublicAPI\V17'
$probeDirs = @((Join-Path $PortalRoot 'Bin'), (Join-Path $PortalRoot 'Bin\PublicAPI'), $apiPath)
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Reflection;
using System.Collections.Generic;
public static class CpuResolver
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
[CpuResolver]::Init($probeDirs)
Add-Type -Path (Join-Path $apiPath 'Siemens.Engineering.dll')

$procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
$target = $procs | Where-Object { $_.ProjectPath } | Select-Object -First 1
if (-not $target) { throw '没有正在运行的 TIA 实例。' }
$tia = $target.Attach()
try {
    $project = @($tia.Projects)[0]
    Write-Output ('project: ' + $project.Path)
    foreach ($device in $project.Devices) {
        Write-Output ('device: ' + $device.Name + '  type=' + $device.TypeIdentifier)
        foreach ($item in $device.DeviceItems) {
            try { Write-Output ('  item: ' + $item.Name + '  type=' + $item.TypeIdentifier) } catch { }
            foreach ($sub in $item.DeviceItems) {
                try { Write-Output ('    sub: ' + $sub.Name + '  type=' + $sub.TypeIdentifier) } catch { }
                foreach ($sub2 in $sub.DeviceItems) {
                    try { Write-Output ('      sub2: ' + $sub2.Name + '  type=' + $sub2.TypeIdentifier) } catch { }
                }
            }
        }
    }
}
finally { $tia.Dispose() }
