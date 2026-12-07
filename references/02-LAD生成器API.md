# 02 LAD 生成器 API 与已验证的 XML 格式

## 1. 总体思路

用 Python 生成 SimaticML（FlgNet v4）XML → 由 `Import-Lad.ps1` 导入。生成库 `scripts\ladlib.py`。

```python
from ladlib import Doc
T = lambda n: ('tag', n)        # 普通触点
N = lambda n: ('nctag', n)      # 常闭触点
A = lambda *e: ('and', list(e))
O = lambda *e: ('or', list(e))

d = Doc('炉体1', 3, 'FC', '块注释')

# 单输出网络：条件 -> 线圈
d.net('N17 置位步进',
      ('coil', A(T('自动运行'), O(A(T('共用_加热中'), T('共用_加热完成')))),
       '炉1_步进中', 'SCoil'))

# 一个条件带多个输出（并行母线）
d.multi_net('N21 出料完成',
            T('炉1_出料完成'),
            [('coil', '炉1_出口关门中', 'SCoil'),
             ('coil', '炉1_出料中', 'RCoil'),
             ('coil', '炉1_位5', 'RCoil')])

# 盒子输出
d.net('N9 减拍', ('sub', T('炉1_剩1'), ('db','定时器','炉1_常数I1'), T('炉1_剩1'),
                 A(T('共用_加热完成'), T('炉1_位1'), T('炉1_剩1大0')), 'Int'))
d.net('N8 比较', ('gt', T('炉1_剩1'), ('db','定时器','炉1_常数I0'), T('炉1_剩1大0'),
                 A(T('共用_加热完成'), T('炉1_位1')), 'Int'))

d.save(r'...\lad\炉体1.xml')
```

## 2. 表达式种类（`ladlib.py` 支持）

| 写法 | 含义 | 备注 |
|---|---|---|
| `T('变量')` / `N('变量')` | 常开 / 常闭触点 | 变量名必须是工程里已存在的符号 |
| `A(*e)` / `O(*e)` | 串联 / 并联 | |
| `('edge','P','变量','存储位')` / `('edge','N',...)` | 上升/下降沿触点 | **存储位必须全局唯一**（见 03 第 4 条） |
| `('coil', 条件, '变量', 'Coil'/'SCoil'/'RCoil')` | 线圈 | |
| `('move', 源, 目标[, 条件])` | MOVE | 条件缺省=常通（不建议） |
| `('sub', a, b, dst, 条件[, 'Int'/'USInt'])` | SUB | **本项目统一用 Int** |
| `('add', a, b, dst, 条件[, 'Int'/'USInt'])` | ADD | 同上 |
| `('gt', a, b, dst, 条件[, 'Int'])` | `a > b` | 输出 Bool |
| `('cmp', 'Gt'/'Ge'/'Le', 类型, a, b, dst, 条件)` | 通用比较 | |
| `('ton', ('定时器','实例'), ('db','定时器','预置'), IN条件)` | TON | 作为 `('coil', ...)` 的表达式使用 |
| `('call', '块名', 'FC'/'FB')` | 调用 | |
| `('db','定时器','成员名')` | DB 成员访问 | 常量/SrcType 都用它 |
| `('const','Int','5')` | 字面常量 | **盒子输入尽量避免**（见 03 第 5 条） |

## 3. 已验证的 XML 关键格式（手工改 XML 时必看）

- `Move`：`<TemplateValue Name="Card" Type="Cardinality">1</TemplateValue>` + `DisabledENO="true"`，引脚 `en / in / out1`。
- `Add`：**必须** `Card=2` **且** `SrcType`；引脚 `en / in1 / in2 / out`。
- `Sub`：必须 `SrcType`；引脚同上。
- `Gt/Ge/Le`：`SrcType` + 引脚 `pre`（不是 `en`）。
- 触点的条件输入引脚是 `in`/`out`；比较/算术盒子用 `pre`/`eno`。
- **并行母线（fan-out）= 一个 `<Wire>` 里一个源 `NameCon` + 多个目标 `NameCon`**；
  **同一个输出引脚不能出现在两条 Wire 里**（会报 `connection named 'out' ... used multiple times`）。
- TON 的 `PT` 从 DB 成员取（`('db','定时器','预置')`），主调块里以 `('ton', (实例), (PT), IN)` 传入。

## 4. 建议的块内组织顺序（本项目验证过的顺序）

```
1) 状态/脉冲定义（TON、沿、完成信号）
2) 状态转移（置位/复位）
3) 计数（比较、减拍、装载、移位）
4) 联锁判据（待出料、就绪、空闲、有件…）
5) 输出映射（Q 点、门、输送机）
6) 保护逻辑（空转、超时、找回）
```
> 顺序会影响同一扫描周期内的先后（例如"清零在前、装载在后"），改顺序前先想清楚。

## 5. 生成器使用注意

- 生成 XML 后**必须** `Import-Lad` 看 `errors=0`；
- 修改生成器后，注意库里有**两条渲染路径**（单表达式网络 / 多输出网络），
  类型等公共参数要在两处都改（我们踩过：只改一处导致 `SrcType` 仍是 USInt）。
