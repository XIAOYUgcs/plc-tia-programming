---
name: plc-tia-programming
description: 博图（TIA Portal V17 / S7-1200·S7-1500）PLC 编程的通用技能：从用户给的 I/O 变量表与工艺描述出发，设计块结构、生成/修改 LAD 程序段、用 Openness 导入编译下载，并排查故障、编写交付文档。含 STEP 7 V17 手册与"基本指令"手册的检索方法、已验证的 LAD 指令 XML 清单、以及本项目踩坑后固化的硬规则（边沿存储位唯一、MOVE 对 USInt 失效改用 ADD/SUB、%MW 地址必须间隔 2、步进必须带出口位空判断等）。当用户要写/改博图程序、生成 LAD 块、建立变量表、导入导出块、排查 PLC 逻辑卡死、或为 PLC 项目写说明文档时使用。
---

# 博图 PLC 编程（TIA Portal V17）通用技能

本 skill 让 AI **从零开始按用户给的输入输出变量做项目编程**，而不是只会抄某一条线。
其中"辊底式生产线"是已验证的**参考实例**，同类设备可直接套模板。

## 触发场景

- 用户给出 I/O 变量表（或工艺描述）要求写/改 PLC 程序
- 用 Openness 读写 TIA 工程：建变量表、生成/导入/导出块、编译、保存
- 现场故障：动作不执行、卡死、计数错乱、输送机不停、门不开、报警不清
- 为 PLC 项目编写《程序说明文档》、绘制流程图

## 每次必做（硬性）

1. **先读 `references/03-经验与踩坑清单.md`**（20 条血泪教训），再动手。
2. 改动前**备份工程目录到工程目录之外**（否则 TIA 报"多个起始文件"）。
3. 改块流程固定：`Go-Offline` → `ExportBlock`（当前基线）→ 最小修改 → `Import-Lad`（`errors=0`）→ `Dump-Compile` → `Save-Project` → 提醒"下载 + 复位 + 启动"。
4. **不要用生成器整块覆盖用户已调通的块**；必须"导出基线 → 最小修改"。
5. 交活前过一遍 `references/06-改程序检查清单.md`。

## 新项目从 I/O 到程序（核心流程）

```
用户 I/O 表 + 工艺描述
  → ① 变量表（tags_spec.json + Consolidate-Tags.ps1，或少量时手工建）
  → ② 块结构（OB1 / 控制台 / 公共 / 各设备 FC / 参数 DB）
  → ③ 每个设备按"状态机 5 步模板"设计（状态→转移→判据→输出→保护）
  → ④ ladlib 生成 XML → 逐块 Import → 编译 → 保存
  → ⑤ 下载 + 复位 + 逐项验收
详见 `references/07-通用编程方法-从IO到程序.md`
```

## 指令不会用怎么办（用户已授权的协作方式）

1. 先查 `references/08-LAD指令速查表.md` 的"已验证"条目；
2. 再查手册（`references/10-手册检索法.md`，两份 PDF 的离线索引已备好）；
3. 仍不确定 → **请用户在一个空白 `.ap17` 里放置该指令**，我导出块 XML 反推结构，
   写进 `ladlib` 与速查表 → 见 `references/09-指令未知时的学习流程.md`（含给用户的请求模板）。

## 快速开始

```powershell
$PS  = 'powershell.exe'
$OPEN = 'G:\PLC项目\tools\openness'   # 或本 skill 的 scripts\

& $PS -NoProfile -ExecutionPolicy Bypass -File "$OPEN\List-Tia.ps1"      # 确认工程
& $PS -NoProfile -ExecutionPolicy Bypass -File "$OPEN\Go-Offline.ps1"    # 离线
& $PS ... Manage-Blocks.ps1 -ExportBlock '设备FC' -ExportTo 'C:\tmp\a.xml'   # 取基线
# …… 修改 XML ……
& $PS ... Import-Lad.ps1 -Xml 'C:\tmp\a.xml'                            # 看 errors=0
& $PS ... Dump-Compile.ps1 ; & $PS ... Save-Project.ps1
```

Python（生成/解析/文档）：
`C:\Users\XIAOYU\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`
（已装 `pypdf`，用于手册检索；`python-docx`、`Pillow` 自带）

## 目录导航

| 需要了解 | 文件 |
|---|---|
| **换一台电脑部署（环境/权限/路径适配）** | `references/00-换机部署.md` |
| 环境、脚本清单、TIA 操作细节、增量编译陷阱 | `references/01-环境与脚本.md` |
| LAD XML 结构 + `ladlib.py` 用法 | `references/02-LAD生成器API.md` |
| **20 条踩坑与正确做法（最重要）** | `references/03-经验与踩坑清单.md` |
| 参考实例：两炉一水槽完整设计（计数体系/状态机/联锁） | `references/04-参考架构-辊底式生产线.md` |
| 交付《程序说明文档》模板 + 流程图/AI 配图 | `references/05-交付文档与配图.md` |
| 改程序后的自查清单 | `references/06-改程序检查清单.md` |
| **通用编程方法（新项目从 I/O 到程序）** | `references/07-通用编程方法-从IO到程序.md` |
| **LAD 指令速查（已验证 XML / 待验证清单）** | `references/08-LAD指令速查表.md` |
| **不会用的指令：空白 ap17 反推学习法** | `references/09-指令未知时的学习流程.md` |
| **两份手册的检索法与章节页码** | `references/10-手册检索法.md` |

## 脚本（`scripts\`）

| 脚本 | 作用 |
|---|---|
| `Check-Environment.ps1` | **换机自检**：PowerShell/Openness DLL/权限组/Python/git/TIA 实例 |
| `List-Tia.ps1` | 列出运行中的 TIA 实例与工程路径 |
| `Go-Offline.ps1` | 转离线（在线不能导入导出块）|
| `Manage-Blocks.ps1` | 列块 / `-ExportBlock` 导出 / `-DeleteBlock` 删除 |
| `Import-Lad.ps1 -Xml <xml>` | 导入块并编译（输出 `errors=N`）|
| `Dump-Compile.ps1` / `Save-Project.ps1` | 全量编译 / 保存并校验 |
| `Consolidate-Tags.ps1 -SpecJson <json>` | **重建变量表**（删全部再建，会清空监控表条目）|
| `Create-Tags.ps1 -SpecJson <json>` | **安全新增**变量（已存在跳过，适合补点/占位）|
| `Dump-Tags-Of-Project.ps1` | 导出变量名/地址（`-ProjectPath` 指定工程）|
| `Open-Backup-Export.ps1` | 从"已打开该工程的 TIA 实例"导出块 |
| `ladlib.py` | LAD 生成库 |
| `pdf_pages.py <pdf> <起页> <止页>` | 按页读 PDF 文本（查手册用）|

> **所有含中文的 `.ps1` 必须保存为 UTF-8 with BOM**。
