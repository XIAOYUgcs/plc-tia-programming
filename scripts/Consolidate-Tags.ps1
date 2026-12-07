#requires -Version 5.1
param(
    [Parameter(Mandatory = $true)][string]$SpecJson,
    [string]$KeepTable = 'Standard-Variablentabelle',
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

$spec = Get-Content -Path $SpecJson -Raw -Encoding UTF8 | ConvertFrom-Json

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

    $group = $plc.TagTableGroup
    $tables = @($group.TagTables)
    $keep = $tables | Where-Object { $_.Name -eq $KeepTable } | Select-Object -First 1
    if (-not $keep) { $keep = $tables[0] }

    # 1) delete every other tag table
    foreach ($t in $tables) {
        if ($t.Name -ne $keep.Name) {
            try { $t.Delete(); Write-Output ('deleted table: ' + $t.Name) }
            catch { Write-Output ('table delete FAILED: ' + $t.Name + ' ' + $_.Exception.Message) }
        }
    }

    # 2) delete all tags in the kept table
    $del = 0; $delFail = 0
    foreach ($tag in @($keep.Tags)) {
        try { $tag.Delete(); $del++ } catch { $delFail++ }
    }
    Write-Output ("deleted tags={0} failed={1}" -f $del, $delFail)

    # 3) create all tags in spec order
    $ok = 0; $fail = 0
    foreach ($p in $spec) {
        try {
            $null = $keep.Tags.Create([string]$p.n, [string]$p.t, [string]$p.a)
            $ok++
        }
        catch {
            Write-Output ('FAIL {0} {1} {2}: {3}' -f $p.n, $p.t, $p.a, $_.Exception.Message)
            $fail++
        }
    }
    Write-Output ("created={0} failed={1}" -f $ok, $fail)
}
finally { $tia.Dispose() }
