# 博图（TIA Portal）PLC 编程 Skill

> ## 🤖 给 AI 的一句话安装指令
>
> 复制下面这段发给你的 AI，它就能自己装好并开始用：
>
> ```
> 请从这个 GitHub 仓库安装并启用 skill：
> https://github.com/XIAOYUgcs/plc-tia-programming
> git clone 到 ~/.dsh/skills/plc-tia-programming（Windows: C:\Users\<用户>\.dsh\skills\），
> 装好后读 SKILL.md 并按其 references/ 执行；安装前先跑 scripts/Check-Environment.ps1 自检环境。
> ```
>
> 详细步骤见 **[INSTALL.md](INSTALL.md)**。要求：Windows + TIA Portal V17（含 Openness）+ `Siemens TIA Openness` 用户组。

给 AI 助手（DeepSeek Harness / Claude Code 等支持 SKILL.md 的代理）用的**博图 PLC 编程技能包**：
从用户给的 I/O 变量表出发，设计块结构、生成/修改 LAD 程序段、用 Openness 导入编译下载，
排查现场故障，并输出《程序说明文档》。

> 本项目提炼自一套**已投产验收**的辊底式热处理生产线（S7-1200 + TIA V17）开发全过程，
> 把踩过的坑固化成 20 条铁律 + 一套已验证的指令 XML + 可复用的脚本工具链。

## 这个 skill 能做什么

| 能力 | 说明 |
|---|---|
| **从 I/O 到程序** | 用户给变量表 + 工艺描述 → 设计块结构 + 状态机 + 计数体系 + 联锁 → 生成 LAD → 导入编译 |
| **改已有程序** | 导出基线块 → 最小修改 → 回导 → 强制重编译（避开 TIA 增量编译陷阱） |
| **故障排查** | 卡死、计数错乱、输送机不停、门不开、报警不清等，按 20 条经验清单定位 |
| **不重复踩坑** | 边沿存储位唯一、MOVE 对 USInt 失效、%MW 地址必须隔 2、步进必须带出口位空… 全部写死在文档里 |
| **交付文档** | 10 章《程序说明文档》模板 + 流程图（含 AI 配图流程）+ Markdown→DOCX/PDF 生成链 |
| **自学新指令** | 不会用的指令 → 让用户在空白工程放一条 → 导出 XML 反推结构 → 写进速查表 |

## 目录结构

```
SKILL.md                    技能入口（触发条件、硬性规则、快速开始）
references/
  01-环境与脚本.md           TIA V17/Openness 环境、脚本清单、增量编译陷阱
  02-LAD生成器API.md         SimaticML/FlgNet 结构 + ladlib.py 用法
  03-经验与踩坑清单.md        ★ 20 条血泪教训（动程序前必读）
  04-参考架构-辊底式生产线.md  两炉一水槽完整设计（计数体系/状态机/联锁）
  05-交付文档与配图.md        《程序说明文档》10 章模板 + 流程图/AI 配图
  06-改程序检查清单.md        每次改完程序的自查清单（A~G 七类）
  07-通用编程方法-从IO到程序.md  ★ 新项目从 I/O 表到可运行程序的方法论
  08-LAD指令速查表.md         ★ 已验证指令 XML + 指令树位置对照 + 环境限制
  09-指令未知时的学习流程.md   空白工程反推学习法 / 模板块抄用法
  10-手册检索法.md            两份官方手册的离线索引与检索方法
scripts/                    11 个 PowerShell 工具 + 2 个 Python 工具
examples/                   骨架块 + 变量清单、历史生成器、文档生成脚本
```

## 快速开始

环境要求：Windows + TIA Portal V17（Openness V17）+ PowerShell 5.1。

```powershell
$S = "<本仓库>\scripts"

# 0) 确认当前打开的工程
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$S\List-Tia.ps1"

# 1) 转离线（在线不能导入导出块）
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$S\Go-Offline.ps1"

# 2) 导出要改的块作为基线
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$S\Manage-Blocks.ps1" `
  -ExportBlock '炉体1' -ExportTo 'C:\tmp\炉体1.xml'

# 3) ……修改 XML……

# 4) 导入并编译（看 errors=0）
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$S\Import-Lad.ps1" -Xml 'C:\tmp\炉体1.xml'

# 5) 全量编译 + 保存
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$S\Dump-Compile.ps1"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$S\Save-Project.ps1"
```

### 无头建工程（不打开 TIA 界面）

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$S\Build-TestProject.ps1" `
  -ProjectDir "C:\tmp\自测" -TagJson ".\examples\骨架-变量.json" `
  -ImportXml ".\examples\骨架-基础指令.xml" -ExportDir "C:\tmp\out"
```

## 已验证的指令（可直接生成 XML）

| 指令 | Part | 模板值 | 条件引脚 | 说明 |
|---|---|---|---|---|
| 常开/常闭触点 | `Contact` | — | `operand` | 常闭加 `<Negated Name="operand" />` |
| 线圈/S-R | `Coil`/`SCoil`/`RCoil` | — | `in` | |
| 上升/下降沿 | `PContact`/`NContact` | — | `operand` + 存储位 | **存储位必须全局唯一** |
| 移动 | `Move` | `Card=1` | `en` | 需 `DisabledENO="true"` |
| 加/减 | `Add`/`Sub` | `Card=2`(Add) + `SrcType` | `en` | |
| 乘/除 | `MUL`/`DIV` | MUL 需 `Card=2`，DIV 无 Card | `en` | |
| 比较 | `Eq`/`Lt`/`Gt`/`Ge`/`Le` | `SrcType` | **`pre`** | 无 ENO，不能写 `DisabledENO` |
| 移位 | `SHL`/`SHR` | `SrcType` | `en` | |
| 定时器 | `TON` | `Version="1.0"` + `time_type` | `in` | 实例用 DB 成员 |
| 计数器 | `CTUD` | `Version="1.0"` + `value_type` | `CU`/`CD`… | 实例用独立 DB |

> **系统指令（TON/TOF/TP/CTU/CTD/CTUD/CONV/JMP）禁止手写 XML**——
> 手写的 TON 在任何工程都会报"CPU 或库版本不支持块 TON"，而 TIA 自己导出的同一条导入正常。
> 正确做法见 `references/09`：从已有工程导出同族指令的块当模板（本仓库不含业务模板块），
> 或让用户在 GUI 里放好并填满引脚后导出。


## 换一台电脑使用（多设备部署）

1. **前提**：Windows + TIA Portal V17（含 Openness）+ 当前用户属于 `Siemens TIA Openness` 用户组 + PowerShell 5.1（Python 3.10+ 可选）；
2. **获取**：`git clone https://github.com/XIAOYUgcs/plc-tia-programming.git`（或下载 zip / 直接拷贝目录）；
3. **安装**：放到 `C:\Users\<用户>\.dsh\skills\plc-tia-programming\`（本机所有工程可用）或 `<工程>\.dsh\skills\...`；
4. **自检**：
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Check-Environment.ps1
   ```
5. **适配路径**：脚本默认 Openness 在 `F:\Program Files\Siemens\Automation\Portal V17`，
   多数机器是 `C:\Program Files\...` —— 调用时加 `-PortalRoot`，或批量改脚本默认值；
6. 详细步骤、权限组设置、8 类常见报错见 **`references/00-换机部署.md`**。

## 安全提醒

1. **改任何东西之前先备份整个工程目录到工程目录之外**（否则 TIA 会报"多个起始文件"）；
2. 导入/导出前必须**转离线**；
3. TIA 编译是增量的，改完变量后**必须重新导入受影响的块**才算真编译；
4. 下载后先**复位**再**启动**；
5. 手写 XML 有风险，**优先"导出基线 → 最小修改"**。

## 许可

MIT License，见 [LICENSE](LICENSE)。

> 文档中出现的西门子、TIA Portal、SIMATIC、S7-1200 等为西门子股份公司商标，
> 本项目与西门子无隶属关系。手册内容（除目录索引外）未随仓库分发。
