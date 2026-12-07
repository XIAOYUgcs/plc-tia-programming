# -*- coding: utf-8 -*-
"""指令自测块生成器（v2）：按"每个指令的真实引脚"生成网络。

用法：python make_inst_test.py <key[,key...]>   例：python make_inst_test.py div,eq,tof
生成 export\\测试_自动.xml → Import-Lad.ps1 导入 → 看是否 Imported block
"""
import io
import sys

OUT = r'G:\PLC项目\PLC-skill\指令测试\export\测试_自动.xml'
BLOCK_NO = 9
B1, B2, B3, B4, B5, B6 = ('测试_B1', '测试_B2', '测试_B3', '测试_B4', '测试_B5', '测试_B6')
N1, N2, N3, N4 = ('测试_N1', '测试_N2', '测试_N3', '测试_N4')
R1, R2, T1, T2 = '测试_R1', '测试_R2', '测试_T1', '测试_T2'

_uid = [3000]
def u():
    _uid[0] += 1
    return _uid[0]

def access(name):
    i = u()
    comps = ''.join('<Component Name="%s" />' % c for c in name) if isinstance(name, tuple) \
        else '<Component Name="%s" />' % name
    return i, '<Access Scope="GlobalVariable" UId="%d"><Symbol>%s</Symbol></Access>' % (i, comps)

def inst_xml(db, field):
    return ('<Instance Scope="GlobalVariable" UId="%d"><Component Name="%s" /><Component Name="%s" /></Instance>'
            % (u(), db, field))

def net(title, part, tvals=(), inst=None, cond_pin='en', cond=None,
        ins=(), outs=(), disabled_eno=False, eno_to_coil=True):
    """cond_pin: 条件接到的引脚名；cond=None 表示不接条件触点。"""
    parts, wires = [], []
    puid = u()
    tv = ''.join('<TemplateValue Name="%s" Type="%s">%s</TemplateValue>' % t for t in tvals)
    body = (inst_xml(*inst) if inst else '') + tv
    attr = ' DisabledENO="true"' if disabled_eno else ''
    parts.append(('<Part Name="%s" UId="%d"%s>%s</Part>' % (part, puid, attr, body)) if body
                 else ('<Part Name="%s" UId="%d"%s />' % (part, puid, attr)))
    if cond is not None and cond_pin:
        ai, ax = access(cond)
        c = u()
        parts.append(ax)
        parts.append('<Part Name="Contact" UId="%d" />' % c)
        wires.append('<Wire UId="%d"><Powerrail /><NameCon UId="%d" Name="in" /></Wire>' % (u(), c))
        wires.append('<Wire UId="%d"><IdentCon UId="%d" /><NameCon UId="%d" Name="operand" /></Wire>' % (u(), ai, c))
        wires.append('<Wire UId="%d"><NameCon UId="%d" Name="out" /><NameCon UId="%d" Name="%s" /></Wire>'
                     % (u(), c, puid, cond_pin))
    for pin, name in ins:
        ai, ax = access(name)
        parts.append(ax)
        wires.append('<Wire UId="%d"><IdentCon UId="%d" /><NameCon UId="%d" Name="%s" /></Wire>' % (u(), ai, puid, pin))
    for pin, name in outs:
        ai, ax = access(name)
        parts.append(ax)
        wires.append('<Wire UId="%d"><NameCon UId="%d" Name="%s" /><IdentCon UId="%d" /></Wire>' % (u(), puid, pin, ai))
    if eno_to_coil and not disabled_eno:
        ci = u()
        parts.append('<Part Name="Coil" UId="%d" />' % ci)
        wires.append('<Wire UId="%d"><NameCon UId="%d" Name="eno" /><NameCon UId="%d" Name="in" /></Wire>' % (u(), puid, ci))
        ai, ax = access(B6)
        parts.append(ax)
        wires.append('<Wire UId="%d"><IdentCon UId="%d" /><NameCon UId="%d" Name="operand" /></Wire>' % (u(), ai, ci))
    flg = ('<FlgNet xmlns="http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v4">'
           '<Parts>%s</Parts><Wires>%s</Wires></FlgNet>' % ('\n'.join(parts), '\n'.join(wires)))
    return ('<SW.Blocks.CompileUnit ID="%d" CompositionName="CompileUnits">'
            '<AttributeList><NetworkSource>%s</NetworkSource><ProgrammingLanguage>LAD</ProgrammingLanguage></AttributeList>'
            '<ObjectList>'
            '<MultilingualText ID="%d" CompositionName="Comment"><ObjectList><MultilingualTextItem ID="%d" CompositionName="Items"><AttributeList><Culture>zh-CN</Culture><Text /></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>'
            '<MultilingualText ID="%d" CompositionName="Title"><ObjectList><MultilingualTextItem ID="%d" CompositionName="Items"><AttributeList><Culture>zh-CN</Culture><Text>%s</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>'
            '</ObjectList></SW.Blocks.CompileUnit>'
            % (u(), flg, u(), u(), u(), u(), title))

ARITH = [('SrcType', 'Type', 'Int')]
BUILD = {
    # 算术
    'mul': lambda: net('N1 MUL', 'MUL', ARITH + [('Card', 'Cardinality', '2')], cond=B1,
                       ins=[('in1', N1), ('in2', N2)], outs=[('out', N3)]),
    'div': lambda: net('N2 DIV', 'DIV', ARITH, cond=B1,
                       ins=[('in1', N1), ('in2', N2)], outs=[('out', N3)]),
    # 比较
    'eq': lambda: net('N3 Eq', 'Eq', ARITH, cond_pin='pre', cond=B1, eno_to_coil=False,
                      ins=[('in1', N1), ('in2', N2)], outs=[('out', B4)]),
    'lt': lambda: net('N4 Lt', 'Lt', ARITH, cond_pin='pre', cond=B1, eno_to_coil=False,
                      ins=[('in1', N1), ('in2', N2)], outs=[('out', B5)]),
    # 定时器
    'ton': lambda: net('N13 TON', 'TON', [('time_type', 'Type', 'Time')], inst=('定时器', '炉1_步进计时'),
                       cond=B1, ins=[('in', B1), ('pt', T1)], outs=[('q', B2), ('ET', T2)]),
    'tof': lambda: net('N5 TOF', 'TOF', [('time_type', 'Type', 'Time')], inst=('定时器', '炉1_步进计时'),
                       cond=B1, ins=[('in', B1), ('pt', T1)], outs=[('q', B2), ('ET', T2)]),
    'tp': lambda: net('N6 TP', 'TP', [('time_type', 'Type', 'Time')], inst=('定时器', '测试_TP1'),
                      cond=B1, ins=[('in', B1), ('pt', T1)], outs=[('q', B3), ('ET', T2)]),
    # 计数器
    'ctu': lambda: net('N7 CTU', 'CTU', [('value_type','Type','Int')], inst=('定时器', '测试_CTU1'), cond=B1,
                       ins=[('CU', B1), ('R', B2), ('PV', N1)], outs=[('Q', B4), ('CV', N2)]),
    'ctd': lambda: net('N8 CTD', 'CTD', [('value_type','Type','Int')], inst=('定时器', '测试_CTD1'), cond=B1,
                       ins=[('CD', B1), ('LD', B2), ('PV', N1)], outs=[('Q', B5), ('CV', N3)]),
    'ctud': lambda: net('N9 CTUD', 'CTUD', [('value_type','Type','Int')], inst=('定时器', '测试_CTUD1'), cond=B1,
                        ins=[('CU', B1), ('CD', B2), ('R', B3), ('LD', B4), ('PV', N1)],
                        outs=[('Q', B5), ('CV', N4)]),
    # 移位 / 转换
    'shl': lambda: net('N10 SHL', 'SHL', ARITH, cond=B1, ins=[('in', N1), ('n', N2)], outs=[('out', N3)]),
    'shr': lambda: net('N11 SHR', 'SHR', ARITH, cond=B1, ins=[('in', N1), ('n', N2)], outs=[('out', N3)]),
    'conv': lambda: net('N12 CONV', 'CONV', [('SrcType', 'Type', 'Int')], cond=B1,
                        ins=[('in', N1)], outs=[('out', R1)]),
}

HEADER = '''<?xml version="1.0" encoding="utf-8"?>
<Document>
  <Engineering version="V17" />
  <SW.Blocks.FC ID="0" CompositionName="Blocks">
    <AttributeList>
      <Interface><Sections xmlns="http://www.siemens.com/automation/Openness/SW/Interface/v5">
        <Section Name="Input" /><Section Name="Output" /><Section Name="InOut" />
        <Section Name="Temp" /><Section Name="Constant" /><Section Name="Return" />
      </Sections></Interface>
      <Name>测试_自动</Name><Number>%d</Number>
      <ProgrammingLanguage>LAD</ProgrammingLanguage><MemoryLayout>Optimized</MemoryLayout>
    </AttributeList>
    <ObjectList>
      <MultilingualText ID="1" CompositionName="Comment"><ObjectList><MultilingualTextItem ID="2" CompositionName="Items"><AttributeList><Culture>zh-CN</Culture><Text /></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>
      <MultilingualText ID="3" CompositionName="Title"><ObjectList><MultilingualTextItem ID="4" CompositionName="Items"><AttributeList><Culture>zh-CN</Culture><Text>指令自测</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>
    </ObjectList>
''' % BLOCK_NO
FOOTER = '''  </SW.Blocks.FC>
</Document>
'''

def main():
    keys = sys.argv[1].split(',') if len(sys.argv) > 1 else list(BUILD)
    nets = [BUILD[k]() for k in keys if k in BUILD]
    io.open(OUT, 'w', encoding='utf-8').write(HEADER + ''.join(nets) + FOOTER)
    print('written %s (%s)' % (OUT, ','.join(keys)))

if __name__ == '__main__':
    main()
