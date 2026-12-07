#requires -Version 5.1
$PortalRoot = 'F:\Program Files\Siemens\Automation\Portal V17'
$apiPath = Join-Path $PortalRoot 'PublicAPI\V17'
$probeDirs = @((Join-Path $PortalRoot 'Bin'), (Join-Path $PortalRoot 'Bin\PublicAPI'), $apiPath)
Add-Type -TypeDefinition @"
using System;
using System.IO;
using System.Reflection;
using System.Collections.Generic;
public static class LstResolver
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
[LstResolver]::Init($probeDirs)
Add-Type -Path (Join-Path $apiPath 'Siemens.Engineering.dll')
$procs = @([Siemens.Engineering.TiaPortal]::GetProcesses())
Write-Output ('instances: ' + $procs.Count)
foreach ($p in $procs) { Write-Output ('project: ' + [string]$p.ProjectPath) }
