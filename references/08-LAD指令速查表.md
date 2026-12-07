# 08 LAD 指令速查表（含已验证的 XML 片段）

> 来源：`G:\PLC项目\生产线V1.0\基本指令.pdf`（TIA 帮助"指令"章节，8017 页，全文已提取到
> `G:\PLC项目\文档\facts\jiben_full.txt`，索引 `jiben_index.txt`）+ 本项目实测。
> **"已验证"= 本项目真实导入编译通过；"待验证"= 需要用户在空白 ap17 里放一个该指令，我导出 XML 学习。**

## 1. 已验证指令（可直接生成）

### 1.1 触点与线圈

| 指令 | 语义 | XML 要点 |
|---|---|---|
| 常开触点 | `变量` | `<Part Name="Contact"/>`，操作数 Access + 条件 `in/out` |
| 常闭触点 | `NOT 变量` | 同上 + `<Negated Name="operand" />` |
| 线圈 | `=` | `<Part Name="Coil"/>`，引脚 `in` |
| 置位/复位线圈 | `S`/`R`（保持型） | `<Part Name="SCoil"/>` / `<Part Name="RCoil"/>` |
| 上升沿触点 | `|P|`（带存储位） | `<Part Name="PContact"/>`，两个操作数：位 + 边沿存储位 |
| 下降沿触点 | `|N|`（带存储位） | `<Part Name="NContact"/>`，同上 |

> **边沿存储位必须全局唯一**（见 03 第 4 条）。

### 1.2 逻辑组

| 指令 | 语义 | XML |
|---|---|---|
| 串联 | AND | 多个 `<NameCon ... Name="in"/>` 串在同一 Wire 链 |
| 并联 | OR | `<Part Name="O"/>`，多路输入 |
| 并行母线（一个条件多个输出） | fan-out | **一个 `<Wire>` 里 1 个源 `NameCon` + 多个目标 `NameCon`** |

### 1.3 数据传送与运算（盒子）

| 指令 | 语义 | XML 要点 |
|---|---|---|
| MOVE | `MOVE 源 → 目标` | `Card=1` + `DisabledENO="true"`；引脚 `en/in/out1` |
| ADD | `目的 = a + b` | **`Card=2` + `SrcType`**；引脚 `en/in1/in2/out` |
| SUB | `目的 = a − b` | 必须 `SrcType`；引脚同上 |
| MUL / DIV | 乘/除 | 形状同 ADD/SUB（待验证细节） |
| 比较 Gt/Ge/Le/Lt/Eq/Ne | 条件成立输出 1 | 引脚 **`pre`**（不是 en）；`SrcType` |

### 1.4 定时器

| 指令 | XML | 说明 |
|---|---|---|
| TON（接通延时） | `<Part Name="TON"/>`，实例 = DB 的 `TON_TIME` 成员，`PT` 取 DB 成员，`IN` 为条件 | 已在项目验证；`Q`/`ET` 为输出 |
| TOF / TP / TONR | 待验证 | 同上形状，需要实例 |

### 1.5 块调用

| 指令 | XML |
|---|---|
| FC 调用 | `<CallInfo Name="块名" BlockType="FC"/>`，`Call` 部分 |
| FB 调用 | `BlockType="FB"` + DB 实例 |

### 1.6 访问形式

| 形式 | XML |
|---|---|
| 全局变量 | `<Access Scope="GlobalVariable"><Symbol><Component Name="变量名"/></Symbol></Access>` |
| DB 成员 | 同上，两个 `<Component>`（DB 名 + 成员名） |
| 字面常量 | `<Access Scope="LiteralConstant"><Constant><ConstantType>Int</ConstantType><ConstantValue>5</ConstantValue></Constant></Access>`（**盒子输入尽量用 DB 成员替代**） |

### 1.7 本项目验证过的 XML 片段（可抄）

```xml
<!-- 常开触点 + 线圈 -->
<Part Name="Contact" UId="24" />
<Wire UId="26"><Powerrail /><NameCon UId="24" Name="in" /></Wire>
<Wire UId="28"><NameCon UId="24" Name="out" /><NameCon UId="25" Name="in" /></Wire>

<!-- 边沿触点（位 + 存储位） -->
<Part Name="NContact" UId="33" />
<Wire ...><NameCon UId="33" Name="pre" />...
<!-- operand=信号位，第二个 Access=边沿存储位 -->

<!-- MOVE：源 → 目标 -->
<Part Name="Move" UId="868" DisabledENO="true">
  <TemplateValue Name="Card" Type="Cardinality">1</TemplateValue>
</Part>
<Wire UId="870"><IdentCon UId="869" /><NameCon UId="868" Name="in" /></Wire>
<Wire UId="872"><NameCon UId="868" Name="out1" /><IdentCon UId="871" /></Wire>

<!-- ADD：out = in1 + in2 -->
<Part Name="Add" UId="..." DisabledENO="true">
  <TemplateValue Name="Card" Type="Cardinality">2</TemplateValue>
  <TemplateValue Name="SrcType" Type="Type">Int</TemplateValue>
</Part>

<!-- SUB -->
<Part Name="Sub" UId="..." DisabledENO="true">
  <TemplateValue Name="SrcType" Type="Type">Int</TemplateValue>
</Part>

<!-- 比较 -->
<Part Name="Gt" UId="..." >
  <TemplateValue Name="SrcType" Type="Type">USInt</TemplateValue>
</Part>
<!-- 引脚 pre / in1 / in2 / out -->

<!-- TON（实例 + PT 来自 DB） -->
<Part Name="TON" UId="..." />
<!-- Instance: <Component Name="定时器"/><Component Name="炉1_步进计时"/> -->
<!-- 输入：IN=条件，PT=DB 预置成员；输出：Q、ET -->
```

## 2. 常用指令语义要点（从手册提炼）

1. **EN/ENO**：盒子有 `EN`（前级能流）和 `ENO`（输出使能）；ENO 断开时后续不执行。
   本项目统一用 `DisabledENO="true"` 隐藏 ENO，避免断链。
2. **置位/复位优先顺序**：同一扫描内后面的指令覆盖前面的；同一网络里 `S` 与 `R` 同时有效时**按书写顺序**，务必自己保证互斥。
3. **比较指令**输出是"条件成立"的布尔值，可当触点用；输入类型必须与 `SrcType` 一致。
4. **定时器**：`IN` 为真开始计时；`Q` 在计时到后为真并保持；`IN` 变假立即复位（TON）。
5. **MOVE**：多目标时 `out1/out2`…；目标类型必须兼容。
6. **沿指令**：状态变化只在**一个扫描周期**有效，不能用来驱动长时间动作。


## 2.5 TIA 指令树位置对照（用户找指令时用）

| 指令族 | 指令树路径 | 树里的名字 | 备注 |
|---|---|---|---|
| 位逻辑 | 基本指令 → 位逻辑运算 | 常开/常闭触点、线圈、置位/复位、上升沿/下降沿、`NOT` | |
| 定时器 | 基本指令 → 定时器操作 | `TON`、`TOF`、`TP`、`TONR` | 拖出后自动带实例 DB |
| 计数器 | 基本指令 → 计数器操作 | `CTU`、`CTD`、`CTUD` | |
| **比较** | **基本指令 → 比较操作** | **`==`、`<>`、`>`、`<`、`>=`、`<=`** | 是"比较框"，框内下拉选数据类型 |
| 数学 | 基本指令 → 数学函数 / 基本算术 | `ADD`/`SUB`/`MUL`/`DIV`、`MIN`/`MAX`/`LIMIT`、`ABS`… | |
| 移动 | 基本指令 → 移动操作 | `MOVE`、`MOVE_BLK`、`FILL`… | |
| 转换 | 基本指令 → 转换操作 | `CONV`、`ROUND`、`CEIL`、`FLOOR`、`SCALE`… | |
| 移位/循环 | 基本指令 → 移位和循环 | `SHL`、`SHR`、`ROL`、`ROR` | |
| **程序控制** | **基本指令 → 程序控制** | **`JMP`（跳转）、`JMPN`（条件跳转）、`LABEL`（标号）**、`RET` | S7-1200 支持 |
| 功能块形式 | 基本指令 → 位逻辑运算（下翻） | `R_TRIG`、`F_TRIG` | 与沿触点等价，但需实例 |
| 调用 | 基本指令 → 程序控制 / 拖块到网络 | `CALL` | 或直接把 FC/FB 拖进程序段 |


## 2.6 自测验证结果（2026-12-07，用"生成→导入→成功即验证"法）

| 指令 | Part 名 | TemplateValue | 条件引脚 | 其它引脚 | DisabledENO | 结论 |
|---|---|---|---|---|---|---|
| 乘法 | `MUL`(存为 `Mul`) | `Card=2` + `SrcType` | `en` | `in1/in2/out` | ✅ 支持 | **已验证** |
| 除法 | `DIV` | `SrcType`（**无 Card**） | `en` | `in1/in2/out` | ✅ 支持 | **已验证** |
| 等于 | `Eq` | `SrcType` | **`pre`** | `in1/in2/out` | ❌ 不支持（不要写） | **已验证** |
| 小于 | `Lt` | `SrcType` | **`pre`** | `in1/in2/out` | ❌ 不支持 | **已验证** |
| 左移 | `SHL` | `SrcType` | `en` | `in/n/out` | — | **已验证** |
| 右移 | `SHR` | `SrcType` | `en` | `in/n/out` | — | **已验证** |

**关键规律（踩过的坑）**：
1. 比较指令（Eq/Lt/Gt/…）的条件引脚是 **`pre`**，且**没有 ENO**、**不能写 DisabledENO**；
2. 算术指令（MUL/DIV/ADD/SUB）有 `en`/`eno`，可 `DisabledENO="true"`；**DIV 没有 Card**（MUL/ADD 有）；
3. 定时器/计数器有 `en` 引脚（必须接条件），且**不能写 DisabledENO**（会报"不支持属性 DisableENO"）；
4. 引脚名大小写不敏感，但 Part 名要写对；写错会报"当前 CPU 或库版本不支持块 X"。

## 2.7 无头自测工程（Build-TestProject.ps1）

不依赖 TIA 界面、不依赖用户配合，**自动**新建 V17 工程 → 加 1211C → 建变量 → 导入块 → 编译 → 保存 → 导出：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File `
  "G:\PLC项目\PLC-skill\scripts\Build-TestProject.ps1" `
  -TagJson "<变量清单.json>" -ImportXml "<块A.xml>;<块B.xml>" -ExportDir "<导出目录>"
```

输出 `COMPILE state=Success errors=0` 即说明块结构正确（= 指令 XML 已验证）。
本项目已用它验证：MUL / DIV / Eq / Lt / SHL / SHR（一个 FC 6 段，0 错误）。

## 2.8 尚未验证（需要实例 DB 的指令）



| 指令 | 已知信息 | 阻塞点 |
|---|---|---|
| TOF / TP | 有 `en` + `in` + `pt` + `q`/`ET`，需实例（TON_TIME） | 测试工程报"CPU 或库版本不支持块 TOF"（**同样的 TON 结构在 V1.0 工程可用**，怀疑测试工程的库版本/CPU 模板问题）|
| CTU / CTD / CTUD | 需要 `value_type`(Int) 模板值 + 有 `en` 引脚 + 实例 | 同上（另：计数器实例需要 IEC 计数器类型成员）|
| CONV | 疑为 `CONV` + `SrcType`，`in/out` | 测试工程未通过，待验证 |
| JMP / LABEL | 跳转/标号，结构未知 | 需要空白工程放置后导出学习 |


## 2.9 定时器/计数器/转换：实测结论（2026-12-07）

### 已验证（证据来自 V1.0 生产工程导出，能编译运行）

**TON**（FC 内用全局 DB 成员作实例）：
```xml
<Part Name="TON" Version="1.0" UId="39">
  <Instance Scope="GlobalVariable" UId="40">
    <Component Name="定时器" /><Component Name="炉1_步进计时" />
  </Instance>
  <TemplateValue Name="time_type" Type="Type">Time</TemplateValue>
</Part>
<!-- 引脚：in（条件）、pt（Time 变量/DB 成员）、q、ET；实例成员类型 TON_TIME -->
```

**CTUD**（用独立实例 DB，引脚 CU/CD/R/LD/PV/QU/QD/CV）：
```xml
<Part Name="CTUD" Version="1.0" UId="25">
  <Instance Scope="GlobalVariable" UId="26">
    <Component Name="IEC_Counter_0_DB" />
  </Instance>
  <TemplateValue Name="value_type" Type="Type">Int</TemplateValue>
</Part>
```
> 在 FC 里放计数器时，TIA 会自动建一个**独立实例 DB**（如 `IEC_Counter_0_DB`），
> 实例只有**一个** `<Component>`；若放定时器则可用全局 DB 成员（两个 Component）。

### 关键规则
1. 定时器/计数器 Part **必须带 `Version="1.0"`**（漏了会报"CPU 或库版本不支持块 X"）；
2. **ENO 不能悬空**：要么 `DisabledENO="true"`（算术指令支持），要么把 `eno` 接到线圈；
3. 比较指令没有 ENO，也不接受 DisabledENO；
4. 对射/计数器实例类型要匹配：TON_TIME / TOF_TIME / TP_TIME / CTU_INT / CTD_INT / CTUD_INT。

### 环境限制（重要，2026-12-07 三环境实测）

| 环境 | 基础指令(MUL/Eq/SHL…) | **系统指令(TON/TOF/CTU/CONV)** |
|---|---|---|
| Openness 无头新建工程 | ✅ 导入+编译 0 错误 | ❌ "CPU 或库版本不支持块 X" |
| 用户 GUI 新建空白工程(1211C/FW4.5) | ✅ 导入+编译 0 错误 | ❌ 同上 |
| V1.0 工程副本（含可用 TON/CTUD） | ✅ | ❌ 同上（新导入仍被拒） |

**决定性对照实验（2026-12-07）**：
把 TIA 自己导出的 `共用.xml`（含真 TON）导入同一个空白工程 → **成功**（Imported block 共用 No.13）✓；
而我手写的 TON 网络 → **失败**（"不支持块 TON"）✗。
⇒ 结论：**工程库没问题，是我手写的 TON 网络 XML 还差细节**（属性顺序/Instance 引用/网络节点，未能定位）。

**由此定下的铁律**：
- 定时器/计数器/转换/跳转这类**系统指令，禁止手写 XML**，必须
  ① 从已有工程**导出同族指令的块**当模板（导出块可以跨工程导入，已验证）；
  ② 或让用户在 GUI 里放好并**填满引脚**后导出。

结论：
1. **基础指令可以完全自造 XML 并验证**（MUL/DIV/Eq/Lt/SHL/SHR 已 0 错误通过）；
2. **系统指令（定时器/计数器/转换）我手写的 XML 目前无法通过导入**，即使目标工程里已有同类指令在运行；
   错误信息为"CPU 或库版本不支持块 X"，但同样的结构 TIA 自己能导出（V1.0 的 TON/CTUD 就是证据），
   说明 XML 里还缺 TIA 自己的某些属性/版本细节；
3. **正确做法（已写入 09）**：不要凭猜造这类指令，而是
   - 从**已有工程导出**一条同族指令（如 V1.0 的 TON / CTUD）作模板，照抄并只改实例/操作数；
   - 或让用户在 GUI 里放好该指令并**填满引脚**后导出。

**用 Openness 无头新建的工程（Build-TestProject.ps1）不支持系统指令**：
实测 TON/TOF/TP/CTU/CTD/CTUD/CONV 全部报"当前使用的 CPU 或库版本不支持块 X"，
而**同样的 XML 在 GUI 建的 V1.0 工程里可正常导入编译**（TON、CTUD 均已验证）。
⇒ 结论：**系统指令（定时器/计数器/转换/跳转）必须在"GUI 新建的工程"里验证**，
无头工程只适合验证基础指令（触点/线圈/算术/比较/移位，已全部通过）。

## 3. 待验证指令清单（需要用户配合：空白 ap17 里放指令）

优先级从高到低：

| # | 指令 | 用途 | 需要的信息 |
|---|---|---|---|
| 1 | TOF / TP / TONR | 断电延时/脉冲/保持型定时器 | XML 结构 + 实例 |
| 2 | CTU / CTD / CTUD | 计数器（增减、复位、预置） | XML 结构 + 参数 |
| 3 | MUL / DIV / MOD | 乘除取余 | Card/SrcType + 引脚 |
| 4 | INC / DEC | 自增自减 | 同上 |
| 5 | SHL / SHR / ROL / ROR | 移位 | 同上 |
| 6 | CONV / ROUND / CEIL / FLOOR | 类型转换（Int↔Real） | 同上 |
| 7 | MIN / MAX / LIMIT | 限幅 | 同上 |
| 8 | JMP / LABEL / 程序段跳转 | 程序控制 | 结构 + 标签 |
| 9 | R_TRIG / F_TRIG（功能块形式） | 沿功能块 | XML + 实例 |
| 10 | 多重赋值（多线圈同一条件） | 一次给多个变量赋值 | 是否可用 MOVE 多目标 |
| 11 | CALL 带参数（FC/FB 传参） | 结构化编程 | 参数区 XML |
| 12 | 系统指令（RD_LOC_T、RUNTIME 等） | 时间/诊断 | XML |
| 13 | SCL 块调用 | 混合编程 | 调用 XML |

> 只需要用户在**空白 .ap17** 里把指令拖到程序段并给参数标上名字，我导出块 XML 后就能
> 反推出 `<Parts>/<Wires>` 结构，写成 `ladlib` 的新构造器和本表条目。
