# scripts/ 使用说明

这些脚本在本项目（TIA V17 + CPU 1211C）上实测可用，直接复制到你的工程 tools 目录即可用。

## 通用约定

- 全部用 **Windows PowerShell 5.1** 调用：
  ```powershell
  $PS = 'powershell.exe'
  $OPEN = 'G:\PLC项目\tools\openness'   # 或本目录
  & $PS -NoProfile -ExecutionPolicy Bypass -File "$OPEN\Go-Offline.ps1"
  ```
- **含中文的 .ps1 必须保存为 UTF-8 with BOM**，否则中文变量名乱码导致导入失败。
- 脚本默认连"当前正在运行的 TIA 实例 + 它打开的第一个工程"；
  需要指定工程时用 `-ProjectPath`（仅 `Dump-Tags-Of-Project.ps1` / `Open-Backup-Export.ps1` 支持）。
- Openness DLL 路径默认 `F:\Program Files\Siemens\Automation\Portal V17`，可用 `-PortalRoot` 覆盖。

## 脚本一览

| 脚本 | 用法 | 说明 |
|---|---|---|
| `Check-Environment.ps1` | `Check-Environment.ps1 [-PortalRoot ...]` | **换机器后先跑这个**：自检 PowerShell/TIA/Openness DLL/权限组/Python/git/实例 |
| `List-Tia.ps1` | `List-Tia.ps1` | 列出运行中的 TIA 实例与其工程路径（改程序前先确认工程） |
| `Go-Offline.ps1` | `Go-Offline.ps1` | 转离线；在线时无法导出/导入块 |
| `Manage-Blocks.ps1` | `-ExportBlock '炉体1' -ExportTo x.xml` / `-DeleteBlock 'x'` / 无参=列块 | 导出基线、删块 |
| `Import-Lad.ps1` | `Import-Lad.ps1 -Xml x.xml [-NoCompile]` | 导入 LAD/DB 块并编译，输出 `errors=N` |
| `Dump-Compile.ps1` | `Dump-Compile.ps1` | 全量编译；注意"All blocks are up-to-date"= 增量跳过，没真检查 |
| `Save-Project.ps1` | `Save-Project.ps1` | 保存并校验 `PEData.plf` 时间戳 |
| `Consolidate-Tags.ps1` | `-SpecJson spec.json` | **高危**：删除全部变量后按 JSON 重建（监控表条目会失效） |
| `Create-Tags.ps1` | `-SpecJson spec.json [-TableName 默认变量表]` | **安全**：只新增变量、已存在则跳过（不清表不删变量）|
| `placeholders.json` | — | 指令测试用占位变量（Bool/Int/Real/Time 各若干）|
| `Dump-Tags-Of-Project.ps1` | `-ProjectPath <ap17> -OutFile t.txt [-FilterRegex '剩']` | 导出变量名/地址 |
| `Open-Backup-Export.ps1` | `-ProjectPath <ap17> -ExportBlock '炉体1' -ExportTo x.xml` | 从"已打开该工程的实例"导出（比对备份用） |
| `ladlib.py` | Python 库 | LAD 生成（网络/线圈/并行输出/MOVE/ADD/SUB/比较/TON/调用） |

## 典型流程

```powershell
& $PS -NoProfile -ExecutionPolicy Bypass -File "$OPEN\List-Tia.ps1"          # 确认工程
& $PS -NoProfile -ExecutionPolicy Bypass -File "$OPEN\Go-Offline.ps1"        # 离线
& $PS -NoProfile -ExecutionPolicy Bypass -File "$OPEN\Manage-Blocks.ps1" -ExportBlock '炉体1' -ExportTo 'C:\tmp\f1.xml'
# …… 修改 XML（最小改动）……
& $PS -NoProfile -ExecutionPolicy Bypass -File "$OPEN\Import-Lad.ps1" -Xml 'C:\tmp\f1.xml'   # 看 errors=0
& $PS -NoProfile -ExecutionPolicy Bypass -File "$OPEN\Dump-Compile.ps1"
& $PS -NoProfile -ExecutionPolicy Bypass -File "$OPEN\Save-Project.ps1"
```

## ladlib.py 最小示例

```python
import sys; sys.path.insert(0, r'...\scripts')
from ladlib import Doc
T=lambda n:('tag',n); N=lambda n:('nctag',n)
A=lambda *e:('and',list(e)); O=lambda *e:('or',list(e))

d=Doc('测试', 99, 'FC', '演示')
d.net('N1 置位', ('coil', A(T('自动运行'), N('报警总汇')), '测试_标志', 'SCoil'))
d.switch_net  # 见 references/02 的完整 API 表
d.save(r'...\测试.xml')
```

> ⚠️ `examples\` 里的 `gen_*.py` 是**历史版本生成器**（对应 V1.0 之前的工程），
> 只作为"怎么写生成器"的参考，**不要用来整块覆盖已调通的块**。
