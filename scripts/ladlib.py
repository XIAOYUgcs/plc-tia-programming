# -*- coding: utf-8 -*-
"""Minimal LAD (FlgNet) generator for TIA Portal V17 Openness import.

Expression model
----------------
expr := ('tag', name)                 normally-open contact
      | ('nctag', name)               normally-closed contact
      | ('and', [expr, ...])          series
      | ('or', [expr, ...])           parallel (O box)
      | ('coil', expr, name, kind)    kind: Coil / SCoil / RCoil
      | ('ton', db_member, pt_name, expr)   TON with global instance DB member

The generator writes SimaticML (FlgNet v4) block XML that TIA Portal V17 imports.
"""

from xml.sax.saxutils import escape


class Doc(object):
    def __init__(self, name, number, block_type='FC', comment=''):
        self.name = name
        self.number = number
        self.block_type = block_type
        self.comment = comment
        self.uid = 20
        self.nets = []

    # ---------------- network ----------------
    def net(self, title, expr):
        n = Net(self, title, expr)
        self.nets.append(n)
        return n

    def multi_net(self, title, cond, outputs):
        """One condition feeding several outputs.
        Coils share one network (parallel branches); boxes (MOVE/SUB/ADD) are
        emitted as their own networks because TIA does not execute box
        instructions reliably on a shared fan-out branch."""
        coils = [o for o in outputs if o[0] == 'coil']
        boxes = [o for o in outputs if o[0] != 'coil']
        if coils:
            n = Net(self, title, cond)
            n.outputs = coils
            self.nets.append(n)
        for b in boxes:
            n = Net(self, '%s｜%s' % (title, b[0]), cond)
            n.outputs = [b]
            self.nets.append(n)

    def next_uid(self):
        self.uid += 1
        return self.uid

    # ---------------- output ----------------
    def xml(self):
        body = '\n'.join(n.xml() for n in self.nets)
        block = 'SW.Blocks.%s' % self.block_type
        if self.block_type == 'OB':
            sections = ('<Section Name="Input" />\n'
                        '          <Section Name="Temp" />\n'
                        '          <Section Name="Constant" />\n')
        else:
            sections = ('<Section Name="Input" />\n'
                        '          <Section Name="Output" />\n'
                        '          <Section Name="InOut" />\n'
                        '          <Section Name="Temp" />\n'
                        '          <Section Name="Constant" />\n')
            if self.block_type == 'FC':
                sections += '          <Section Name="Return" />\n'
        return ('<?xml version="1.0" encoding="utf-8"?>\n'
                '<Document>\n'
                '  <Engineering version="V17" />\n'
                '  <%s ID="0">\n'
                '    <AttributeList>\n'
                '      <AutoNumber>true</AutoNumber>\n'
                '      <HeaderVersion>0.1</HeaderVersion>\n'
                '      <Interface>\n'
                '        <Sections xmlns="http://www.siemens.com/automation/Openness/SW/Interface/v5">\n'
                '%s'
                '        </Sections>\n'
                '      </Interface>\n'
                '      <IsIECCheckEnabled>false</IsIECCheckEnabled>\n'
                '      <MemoryLayout>Optimized</MemoryLayout>\n'
                '      <Name>%s</Name>\n'
                '      <Number>%d</Number>\n'
                '      <ProgrammingLanguage>LAD</ProgrammingLanguage>\n'
                '%s'
                '      <SetENOAutomatically>false</SetENOAutomatically>\n'
                '    </AttributeList>\n'
                '    <ObjectList>\n'
                '      <MultilingualText ID="1" CompositionName="Comment"><ObjectList><MultilingualTextItem ID="2" CompositionName="Items"><AttributeList><Culture>en-US</Culture><Text>%s</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>\n'
                '%s'
                '    </ObjectList>\n'
                '  </%s>\n'
                '</Document>\n') % (block, sections, self.name, self.number,
                                   ('      <SecondaryType>ProgramCycle</SecondaryType>\n' if self.block_type == 'OB' else ''),
                                   escape(self.comment), body, block)


class Net(object):
    def __init__(self, doc, title, expr):
        self.doc = doc
        self.title = title
        self.expr = expr
        self.parts = []
        self.wires = []
        self.rail_con = []
        self.outputs = None

    # ------------- primitives -------------
    def _access(self, name):
        u = self.doc.next_uid()
        if isinstance(name, tuple) and name[0] == 'db':
            comps = '<Component Name="%s" /><Component Name="%s" />' % (name[1], name[2])
            self.parts.append('<Access Scope="GlobalVariable" UId="%d">\n'
                              '                  <Symbol>%s</Symbol>\n'
                              '                </Access>' % (u, comps))
        elif isinstance(name, tuple) and name[0] == 'tag':
            comps = '<Component Name="%s" />' % name[1]
            self.parts.append('<Access Scope="GlobalVariable" UId="%d">\n'
                              '                  <Symbol>%s</Symbol>\n'
                              '                </Access>' % (u, comps))
        elif isinstance(name, tuple) and name[0] == 'const':
            body = '<Constant><ConstantType>%s</ConstantType><ConstantValue>%s</ConstantValue></Constant>' % (name[1], name[2])
            self.parts.append('<Access Scope="LiteralConstant" UId="%d">\n'
                              '                  %s\n'
                              '                </Access>' % (u, body))
        else:
            comps = '<Component Name="%s" />' % (name,)
            self.parts.append('<Access Scope="GlobalVariable" UId="%d">\n'
                              '                  <Symbol>%s</Symbol>\n'
                              '                </Access>' % (u, comps))
        return u

    def _part(self, name, extra='', attrs=''):
        u = self.doc.next_uid()
        if extra:
            self.parts.append('<Part Name="%s" UId="%d"%s>%s</Part>' % (name, u, attrs, extra))
        else:
            self.parts.append('<Part Name="%s" UId="%d"%s />' % (name, u, attrs))
        return u

    def _connect(self, src, pin):
        """src: None => rail, ('node', list) => pending fan-out node, or (part_uid, pin_name)."""
        if src is None:
            self.rail_con.append('<NameCon UId="%d" Name="%s" />' % (pin[0], pin[1]))
        elif isinstance(src, tuple) and src[0] == 'node':
            src[1].append(pin)
        else:
            u = self.doc.next_uid()
            self.wires.append('<Wire UId="%d"><NameCon UId="%d" Name="%s" /><NameCon UId="%d" Name="%s" /></Wire>'
                              % (u, src[0], src[1], pin[0], pin[1]))

    def _flush_node(self, pins, src):
        if not pins:
            return
        cons = ''.join('<NameCon UId="%d" Name="%s" />' % (p[0], p[1]) for p in pins)
        if src is None:
            self.rail_con.append(cons)
        elif isinstance(src, tuple) and src[0] == 'node':
            src[1].extend(pins)
        else:
            u = self.doc.next_uid()
            self.wires.append('<Wire UId="%d"><NameCon UId="%d" Name="%s" />%s</Wire>'
                              % (u, src[0], src[1], cons))


    def _wire_ident_in(self, access_uid, part_uid, pin):
        u = self.doc.next_uid()
        self.wires.append('<Wire UId="%d"><IdentCon UId="%d" /><NameCon UId="%d" Name="%s" /></Wire>'
                          % (u, access_uid, part_uid, pin))

    def _wire_ident_out(self, part_uid, pin, access_uid):
        u = self.doc.next_uid()
        self.wires.append('<Wire UId="%d"><NameCon UId="%d" Name="%s" /><IdentCon UId="%d" /></Wire>'
                          % (u, part_uid, pin, access_uid))

    def _operand(self, part_uid, name, pin='operand'):
        a = self._access(name)
        u = self.doc.next_uid()
        self.wires.append('<Wire UId="%d"><IdentCon UId="%d" /><NameCon UId="%d" Name="%s" /></Wire>'
                          % (u, a, part_uid, pin))

    # ------------- expression rendering -------------
    def render(self, expr, src):
        kind = expr[0]
        if kind in ('tag', 'nctag'):
            name = expr[1]
            extra = '<Negated Name="operand" />' if kind == 'nctag' else ''
            p = self._part('Contact', extra)
            self._connect(src, (p, 'in'))
            self._operand(p, name)
            return (p, 'out')
        if kind == 'and':
            cur = src
            for e in expr[1]:
                cur = self.render(e, cur)
            return cur
        if kind == 'or':
            o = self._part('O', '<TemplateValue Name="Card" Type="Cardinality">%d</TemplateValue>' % len(expr[1]))
            pins = []
            for i, e in enumerate(expr[1]):
                out = self.render(e, ('node', pins))
                self._connect(out, (o, 'in%d' % (i + 1)))
            self._flush_node(pins, src)
            return (o, 'out')
        if kind == 'coil':
            out = self.render(expr[1], src)
            p = self._part(expr[3])
            self._connect(out, (p, 'in'))
            self._operand(p, expr[2])
            return (p, 'out')
        if kind == 'pcontact':
            operand, memo, inner = expr[1], expr[2], expr[3]
            out = self.render(inner, src)
            p = self._part('PContact')
            self._connect(out, (p, 'pre'))
            self._operand(p, memo, 'bit')
            self._operand(p, operand, 'operand')
            return (p, 'out')
        if kind == 'ncontact':
            operand, memo, inner = expr[1], expr[2], expr[3]
            out = self.render(inner, src)
            p = self._part('NContact')
            self._connect(out, (p, 'pre'))
            self._operand(p, memo, 'bit')
            self._operand(p, operand, 'operand')
            return (p, 'out')
        if kind == 'edge':
            etype, operand, memo = expr[1], expr[2], expr[3]
            p = self._part('PContact' if etype == 'P' else 'NContact')
            self._connect(src, (p, 'pre'))
            self._operand(p, memo, 'bit')
            self._operand(p, operand, 'operand')
            return (p, 'out')
        if kind in ('move', 'sub', 'add', 'gt'):
            if kind == 'move':
                msrc, dst, en = expr[1], expr[2], expr[3]
                p = self._part('Move', '<TemplateValue Name="Card" Type="Cardinality">1</TemplateValue>',
                               ' DisabledENO="true"')
                if en is None:
                    self._connect(None, (p, 'en'))
                else:
                    out = self.render(en, src)
                    self._connect(out, (p, 'en'))
                a = self._access(msrc)
                self._wire_ident_in(a, p, 'in')
                a2 = self._access(dst)
                self._wire_ident_out(p, 'out1', a2)
                return (p, 'eno')
            if kind in ('sub', 'add'):
                a, b, dst, en = expr[1], expr[2], expr[3], expr[4]
                typ = expr[5] if len(expr) > 5 else 'Int'
                if kind == 'add':
                    p = self._part('Add',
                                   '<TemplateValue Name="Card" Type="Cardinality">2</TemplateValue>'
                                   '<TemplateValue Name="SrcType" Type="Type">%s</TemplateValue>' % typ,
                                   ' DisabledENO="true"')
                else:
                    p = self._part('Sub',
                                   '<TemplateValue Name="SrcType" Type="Type">%s</TemplateValue>' % typ,
                                   ' DisabledENO="true"')
                if en is None:
                    self._connect(None, (p, 'en'))
                else:
                    out = self.render(en, src)
                    self._connect(out, (p, 'en'))
                self._wire_ident_in(self._access(a), p, 'in1')
                self._wire_ident_in(self._access(b), p, 'in2')
                self._wire_ident_out(p, 'out', self._access(dst))
                return (p, 'eno')
            if kind == 'gt':
                a, b, dst, en = expr[1], expr[2], expr[3], expr[4]
                _t = expr[5] if len(expr) > 5 else 'Int'
                p = self._part('Gt', '<TemplateValue Name="SrcType" Type="Type">%s</TemplateValue>' % _t)
                if en is None:
                    self._connect(None, (p, 'pre'))
                else:
                    out = self.render(en, src)
                    self._connect(out, (p, 'pre'))
                self._wire_ident_in(self._access(a), p, 'in1')
                self._wire_ident_in(self._access(b), p, 'in2')
                self._wire_ident_out(p, 'out', self._access(dst))
                return (p, 'eno')
        if kind == 'cmp':
            op, typ, a, b, dst, en = expr[1], expr[2], expr[3], expr[4], expr[5], expr[6]
            p = self._part(op, '<TemplateValue Name="SrcType" Type="Type">%s</TemplateValue>' % typ)
            if en is None:
                self._connect(None, (p, 'pre'))
            else:
                out = self.render(en, src)
                self._connect(out, (p, 'pre'))
            self._wire_ident_in(self._access(a), p, 'in1')
            self._wire_ident_in(self._access(b), p, 'in2')
            self._wire_ident_out(p, 'out', self._access(dst))
            return (p, 'eno')
        if kind == 'call':
            name, btype = expr[1], expr[2]
            u = self.doc.next_uid()
            self.parts.append('<Call UId="%d"><CallInfo Name="%s" BlockType="%s" /></Call>' % (u, name, btype))
            self._connect(src, (u, 'en'))
            return (u, 'eno')
        if kind == 'ton':
            member, pt_name, inner = expr[1], expr[2], expr[3]
            out = self.render(inner, src)
            db, field = member
            p = self._part('TON', '<Instance Scope="GlobalVariable" UId="%d"><Component Name="%s" /><Component Name="%s" /></Instance>'
                           '<TemplateValue Name="time_type" Type="Type">Time</TemplateValue>'
                           % (self.doc.next_uid(), db, field))
            self._connect(out, (p, 'in'))
            self._operand(p, pt_name, 'pt')
            # ET pin must be connected: use an open connector
            u = self.doc.next_uid()
            w = self.doc.next_uid()
            self.wires.append('<Wire UId="%d"><OpenCon UId="%d" /><NameCon UId="%d" Name="ET" /></Wire>' % (w, u, p))
            return (p, 'q')
        raise ValueError('unknown expr %r' % (expr,))

    def _render_outputs(self, cond_src):
        # one fan-out wire: source NameCon + all destination NameCons
        pins = []
        for o in self.outputs:
            if o[0] == 'coil':
                p = self._part(o[2])
                pins.append((p, 'in'))
                self._operand(p, o[1])
            elif o[0] == 'move':
                p = self._part('Move', '<TemplateValue Name="Card" Type="Cardinality">1</TemplateValue>',
                               ' DisabledENO="true"')
                pins.append((p, 'en'))
                self._wire_ident_in(self._access(o[1]), p, 'in')
                self._wire_ident_out(p, 'out1', self._access(o[2]))
            elif o[0] in ('sub', 'add'):
                typ = o[5] if len(o) > 5 else 'Int'
                if o[0] == 'add':
                    p = self._part('Add',
                                   '<TemplateValue Name="Card" Type="Cardinality">2</TemplateValue>'
                                   '<TemplateValue Name="SrcType" Type="Type">%s</TemplateValue>' % typ,
                                   ' DisabledENO="true"')
                else:
                    p = self._part('Sub',
                                   '<TemplateValue Name="SrcType" Type="Type">%s</TemplateValue>' % typ,
                                   ' DisabledENO="true"')
                pins.append((p, 'en'))
                self._wire_ident_in(self._access(o[1]), p, 'in1')
                self._wire_ident_in(self._access(o[2]), p, 'in2')
                self._wire_ident_out(p, 'out', self._access(o[3]))
            else:
                raise ValueError('unknown output %r' % (o,))
        u = self.doc.next_uid()
        cons = ''.join('<NameCon UId="%d" Name="%s" />' % (pp[0], pp[1]) for pp in pins)
        self.wires.append('<Wire UId="%d"><NameCon UId="%d" Name="%s" />%s</Wire>'
                          % (u, cond_src[0], cond_src[1], cons))

    # ------------- emit -------------
    def xml(self):
        if self.outputs is None:
            self.render(self.expr, None)
        else:
            cond_src = self.render(self.expr, None)
            self._render_outputs(cond_src)
        rail = '<Wire UId="%d"><Powerrail />%s</Wire>' % (self.doc.next_uid(), ''.join(self.rail_con))
        parts = '\n'.join('                ' + p for p in self.parts)
        wires = rail + '\n' + '\n'.join('                ' + w for w in self.wires)
        return ('      <SW.Blocks.CompileUnit ID="%d" CompositionName="CompileUnits">\n'
                '        <AttributeList>\n'
                '          <NetworkSource>\n'
                '            <FlgNet xmlns="http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v4">\n'
                '              <Parts>\n%s\n              </Parts>\n'
                '              <Wires>\n%s\n              </Wires>\n'
                '            </FlgNet>\n'
                '          </NetworkSource>\n'
                '          <ProgrammingLanguage>LAD</ProgrammingLanguage>\n'
                '        </AttributeList>\n'
                '        <ObjectList>\n'
                '          <MultilingualText ID="%d" CompositionName="Comment"><ObjectList><MultilingualTextItem ID="%d" CompositionName="Items"><AttributeList><Culture>en-US</Culture><Text /></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>\n'
                '          <MultilingualText ID="%d" CompositionName="Title"><ObjectList><MultilingualTextItem ID="%d" CompositionName="Items"><AttributeList><Culture>en-US</Culture><Text>%s</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>\n'
                '        </ObjectList>\n'
                '      </SW.Blocks.CompileUnit>\n') % (
            self.doc.next_uid(), parts, wires,
            self.doc.next_uid(), self.doc.next_uid(), self.doc.next_uid(), self.doc.next_uid(), escape(self.title))
