# INSTALL — 给 AI 的安装说明

> 本文件写给**代理（AI）**看。人类用户只需把下面"一句话指令"复制给你的 AI。

## 给 AI 的一句话指令（人类复制这段发给自己的 AI）

```
请从这个 GitHub 仓库安装并启用 skill：
https://github.com/XIAOYUgcs/plc-tia-programming
安装方式：git clone 到 ~/.dsh/skills/plc-tia-programming（Windows 是 C:\Users\<用户>\.dsh\skills\），
装好后读 SKILL.md，并按其中 references/ 的文档执行。安装前先运行 scripts/Check-Environment.ps1 自检环境。
```

英文版：

```
Install and enable the skill from https://github.com/XIAOYUgcs/plc-tia-programming :
clone it into ~/.dsh/skills/plc-tia-programming, then read SKILL.md and follow references/.
Run scripts/Check-Environment.ps1 first to verify the environment.
```

---

## AI 执行步骤

### 步骤 1：确认这是不是目标机器

本 skill 只能在**装了 TIA Portal V17 的 Windows** 上真正干活。先检查：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Check-Environment.ps1
```

- 全 `OK` 或只有 `WARN` → 可继续；
- 有 `FAIL`（尤其是"未找到 Siemens.Engineering.dll"）→ 告诉用户缺少什么，**不要**盲目往下做；
- 如果这台机器没装 TIA：仍可安装 skill 用于**阅读文档/设计程序**，但无法导入导出块。

### 步骤 2：安装（按平台选一个）

**DSH（本机所有工程）**
```powershell
$dst = "$env:USERPROFILE\.dsh\skills"
New-Item -ItemType Directory -Force -Path $dst | Out-Null
git clone https://github.com/XIAOYUgcs/plc-tia-programming.git "$dst\plc-tia-programming"
```

**DSH（单个工程）**
```powershell
git clone https://github.com/XIAOYUgcs/plc-tia-programming.git "<工程根>\.dsh\skills\plc-tia-programming"
```

**Claude Code**
```powershell
git clone https://github.com/XIAOYUgcs/plc-tia-programming.git "$env:USERPROFILE\.claude\skills\plc-tia-programming"
```

**没有 git 的机器**：让用户下载 ZIP（仓库页 Code → Download ZIP），解压到上述目录。
目录结构必须是 `<skills>\plc-tia-programming\SKILL.md`。

**Codex / Cursor / Copilot / Gemini CLI**（无 skill 协议）：
在对应规则文件里加一行绝对路径引用：
```
PLC 编程任务必须遵守 <安装目录>\plc-tia-programming\SKILL.md 及其 references/ 全部文档。
```

### 步骤 3：验证安装

```powershell
Test-Path "<安装目录>\plc-tia-programming\SKILL.md"      # 必须 True
Get-ChildItem "<安装目录>\plc-tia-programming\references" # 应有 11 个 md
```

然后在自己的技能目录里应能看到 `plc-tia-programming`（DSH 会话会自动出现在 skill 目录中）。

### 步骤 4：首次使用前的路径适配

```powershell
# 1) 找 Openness 安装路径（自检脚本会打印建议的 -PortalRoot）
# 2) 若与脚本默认值（F:\Program Files\Siemens\Automation\Portal V17）不同：
#    调用时追加 -PortalRoot "C:\Program Files\Siemens\Automation\Portal V17"
# 3) Python 若不在 PATH：把 SKILL.md 中的 python 路径替换成本机路径
```

---

## 更新到最新版

```powershell
cd "<安装目录>\plc-tia-programming"
git pull
```

## 卸载

```powershell
Remove-Item "<安装目录>\plc-tia-programming" -Recurse -Force
```

## 给 AI 的硬性提醒

1. **改任何工程前先备份**（整个工程目录复制到工程目录之外）；
2. 导入/导出块前必须**转离线**（`Go-Offline.ps1`）；
3. 编译是增量的，改完变量**必须重新导入块**才算真编译；
4. **不要手写** TON/TOF/CTU/CONV/JMP 这类系统指令的 XML（见 `references/08`、`09`）；
5. 这个 skill 会**修改真实 PLC 工程**，所有破坏性操作前必须让用户确认。
