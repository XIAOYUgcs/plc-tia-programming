# -*- coding: utf-8 -*-
"""用 PowerPoint 原生形状绘制 6 张流程图（纵向主链 + 右侧回环，无交叉）。

输出：G:\PLC项目\文档\流程图集.pptx
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

OUT = r'G:\PLC项目\文档\流程图集.pptx'
FONT = '微软雅黑'

C_START_F = RGBColor(0xD1, 0xF0, 0xD8); C_START_L = RGBColor(0x2E, 0x7D, 0x32)
C_END_F = RGBColor(0xFC, 0xDA, 0xDA); C_END_L = RGBColor(0xB0, 0x3A, 0x3A)
C_PROC_F = RGBColor(0xDB, 0xEA, 0xF8); C_PROC_L = RGBColor(0x1F, 0x3B, 0x63)
C_DEC_F = RGBColor(0xFF, 0xF2, 0xCC); C_DEC_L = RGBColor(0xBF, 0x8F, 0x00)
C_LINE = RGBColor(0x59, 0x59, 0x59)
C_LABEL = RGBColor(0xB0, 0x3A, 0x3A)
C_TITLE = RGBColor(0x1F, 0x3B, 0x63)


def set_font(run, size, color=None, bold=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = rPr.makeelement(qn('a:ea'), {})
        rPr.append(ea)
    ea.set('typeface', FONT)


def add_arrow(line, head=True, tail=True):
    ln = line._get_or_add_ln()
    for tag, on in (('a:headEnd', head), ('a:tailEnd', tail)):
        el = ln.find(qn(tag))
        if el is None:
            el = ln.makeelement(qn(tag), {})
            ln.append(el)
        el.set('type', 'triangle' if on else 'none')


def new_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(10.9)
    return prs


def new_slide(prs, title):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(Inches(0.4), Inches(0.12), Inches(12.5), Inches(0.5))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = title
    set_font(r, 26, C_TITLE, bold=True)
    return s


def node(slide, kind, x, y, w, h, text, size=18):
    shape_map = {'start': MSO_SHAPE.ROUNDED_RECTANGLE, 'end': MSO_SHAPE.ROUNDED_RECTANGLE,
                 'proc': MSO_SHAPE.ROUNDED_RECTANGLE, 'dec': MSO_SHAPE.DIAMOND}
    fill, line = {'start': (C_START_F, C_START_L), 'end': (C_END_F, C_END_L),
                  'proc': (C_PROC_F, C_PROC_L), 'dec': (C_DEC_F, C_DEC_L)}[kind]
    shp = slide.shapes.add_shape(shape_map[kind], Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = line; shp.line.width = Pt(1.25)
    if kind == 'start':
        shp.adjustments[0] = 0.5
    elif kind == 'end':
        shp.adjustments[0] = 0.5
    tf = shp.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.05); tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02); tf.margin_bottom = Inches(0.02)
    lines = text.split('\n')
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = ln
        set_font(r, size, RGBColor(0x21, 0x21, 0x21))
    return shp


def connector(slide, x1, y1, x2, y2, arrow=True, width=1.25):
    cn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    cn.line.color.rgb = C_LINE
    cn.line.width = Pt(width)
    if arrow:
        add_arrow(cn.line, head=False, tail=True)
    return cn


def label(slide, x, y, text, w=5.0, size=13):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.3))
    if not tb.text_frame.paragraphs[0].runs:
        r = tb.text_frame.paragraphs[0].add_run()
    else:
        r = tb.text_frame.paragraphs[0].runs[0]
    tf = tb.text_frame
    tf.word_wrap = True
    lines = text.split('\n')
    tf.paragraphs[0].runs[0].text = lines[0]
    set_font(tf.paragraphs[0].runs[0], size, C_LABEL)
    for i, ln in enumerate(lines[1:], 1):
        p = tf.add_paragraph()
        r2 = p.add_run(); r2.text = ln
        set_font(r2, size, C_LABEL)
    return tb


def note(slide, text, y=7.55, size=8.5):
    tb = slide.shapes.add_textbox(Inches(0.5), Inches(y), Inches(12.3), Inches(1.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = text
    set_font(r, size, RGBColor(0x59, 0x59, 0x59))
    return tb


def draw_chain(prs, title, chain, sides=(), node_w=6.4, node_h=0.62, gap=0.14,
               x0=0.9, y0=0.85, label_x=None, max_rows=13):
    """纵向主链 + 右侧回环。chain: [(kind, text, label_after)]；sides: [(from_i, to_i, label, rail)]"""
    row_h = node_h + gap
    height = y0 + len(chain) * row_h + 0.35
    assert height <= 10.7, '%s 太高: %.2f in' % (title, height)
    s = new_slide(prs, title)
    cy = []
    for i, (kind, text, _lab) in enumerate(chain):
        y = y0 + i * row_h
        node(s, kind, x0, y, node_w, node_h, text)
        cy.append(y + node_h / 2)
    cx = x0 + node_w / 2
    lx = label_x if label_x is not None else (x0 + node_w + 0.15)
    for i in range(len(chain) - 1):
        y1 = y0 + i * row_h + node_h
        y2 = y0 + (i + 1) * row_h
        connector(s, cx, y1, cx, y2)
        lab = chain[i + 1][2]
        if lab:
            label(s, cx + 0.15, (y1 + y2) / 2 - 0.20, lab, w=8.0, size=12.5)
    rails = sorted(set([r for (_a, _b, _l, r) in sides]))
    railx = {}
    for k, r in enumerate(rails):
        railx[r] = x0 + node_w + 0.55 + k * 0.5
    for (a, b, lab, r) in sides:
        rx = railx[r]
        ya, yb = cy[a], cy[b]
        connector(s, x0 + node_w, ya, rx, ya, arrow=False)
        connector(s, rx, ya, rx, yb, arrow=False)
        connector(s, rx, yb, x0 + node_w, yb, arrow=True)
        if lab:
            span = abs(yb - ya)
            ly = ya + (0.28 * (yb - ya) if span > 0.6 else 0.12)
            label(s, rx + 0.08, ly, lab, w=5.5, size=12)
    return s


def build():
    prs = new_deck()

    # ---------------- 图 1 全线主流程 ----------------
    chain = [
        ('start', '自动运行 = 1（自动模式 + 启动 + 无停止 + 无急停）', ''),
        ('proc', '进料位有件 且 炉1_位1=0 且 出口门未开 → 炉体1 进口门开（Q1.3 进料）', ''),
        ('proc', '关进口门 → 加热中（共用周期：每 12s 一拍）',
         '传感器A（炉体1）0→1：进料完成 → 位1=1、剩1=5、件数+1'),
        ('proc', '步进中：整排走一格（传感器B 上升沿 / 计时到）', '加热完成 且 出口位空 且 有位'),
        ('proc', '出口位有件 且 剩5=0（待出料）且 水槽_就绪', '一格走完 → 移位 + 减拍；继续加热'),
        ('proc', '水槽：接件 → 对中 → 下降 → 淬火 3s → 上升 → 等待（平台只放一件）',
         '待出料 + 水槽就绪 → 炉体1 出口门开（Q1.5 出料）'),
        ('proc', '炉体1 再次出料 → 同步交换：旧件送炉体2 / 新件进平台',
         '水槽进口对射恢复：出料完成 → 清位5、件数-1'),
        ('proc', '炉体2 进料（进口门与炉1 出口门同时开）→ 加热 6 拍 → 步进一格',
         '或 批末 5s 无来件 → 直接送出'),
        ('proc', '炉体2 出口门开 → 出料中（Q1.2 + Q0.7 同时转）', '位6 有件 且 剩6=0 → 待出料'),
        ('proc', '出料段（Q0.7 继续）', '传感器（出料）1→0：关出口门、清位6、件数-1'),
        ('proc', '出料器动作（推料）', '检测出料 0→1：停 Q0.7'),
        ('end', '完成一件 → 回到自动运行循环', '检测出料 1→0：出料器停'),
    ]
    draw_chain(prs, '图 1  全线主流程（进料 → 炉体1 → 水槽 → 炉体2 → 出料）', chain)

    # ---------------- 图 2 启停/复位/急停 ----------------
    chain = [
        ('start', '操作输入：急停 %I3.3（常闭）· 停止 %I3.2（常闭）· 自动 %I3.5 · 启动 %I3.0', ''),
        ('proc', '取反：急停信号 = NOT 急停按钮 · 停止信号 = NOT 停止', '以上为判断条件'),
        ('proc', '置位条件：自动 AND 启动 AND 停止信号 AND NOT 急停', '条件成立 → 自锁'),
        ('proc', '自动运行 = 1', '停止 OR 急停 OR 非自动 OR 报警总汇'),
        ('proc', '自动运行 = 0（全线停）', '复位按钮 %I3.1 且 急停已恢复'),
        ('proc', '清报警锁存 + 清全厂状态与计数\n（两炉占用位/剩余拍数/件数、水槽状态）', '急停按下时置位'),
        ('proc', '报警锁存 = 1', '报警锁存 或 急停'),
        ('proc', '报警总汇 = 急停 或 报警锁存', '有报警'),
        ('end', '红灯 %Q2.7 亮 · 自动运行被复位 · 全线停', ''),
    ]
    draw_chain(prs, '图 2  启停 / 复位 / 急停链（控制台 FC1）', chain, node_w=6.4, x0=0.8)

    # ---------------- 图 3 炉体1 状态机 ----------------
    chain = [
        ('start', '空闲（无动作）', ''),
        ('proc', '进口开门中', 'A位空 + 门口有件 + 出口门未开'),
        ('proc', '进料中（Q1.3 运行）', '进口开到位'),
        ('proc', '进口关门中', '传感器A 上升沿：位1=1、剩1=5、件数+1'),
        ('proc', '加热中（共用周期 每12s）', '进口关到位'),
        ('proc', '步进中（一格：B沿 / 计时）', '出口位空 且 有位 且 加热完成'),
        ('proc', '出口开门中', '一格走完 → 移位+减拍'),
        ('proc', '出料中（Q1.5 送件入水槽）', '出口开到位'),
        ('proc', '出口关门中', '水槽进口对射恢复：清位5、件数-1'),
        ('end', '回到空闲', '出口关到位'),
    ]
    sides = [(5, 4, '继续加热', 'r1'), (9, 0, '回空闲', 'r1')]
    draw_chain(prs, '图 3  炉体1（FC3）状态机', chain, sides, node_w=5.4)
    # ---------------- 图 4 水槽状态机 ----------------
    chain = [
        ('start', '待机（空平台）', ''),
        ('proc', '接件中（Q1.6 正转）', '炉体1 出料中 + 平台上升到位'),
        ('proc', '对中中（Q1.7 反转修正）', '接件完成（进口对射变化）'),
        ('proc', '下降中（设定值 10.0 = 下位）', '对中完成'),
        ('proc', '淬火中（3s）', '下降到位'),
        ('proc', '上升中（设定值 0.0 = 上位）', '淬火 3s 到'),
        ('proc', '等待中（平台上有一件淬火件）', '上升到位'),
        ('proc', '送出中（正转：旧件→炉体2）', '炉体1 再出料 或 批末 5s'),
        ('end', '完成 → 回待机 / 等待中', '送出完成（旧件离开 + 新件到位）'),
    ]
    draw_chain(prs, '图 4  水槽（FC11）状态机', chain, node_w=5.4)

    # ---------------- 图 5 炉体2 状态机 ----------------
    chain = [
        ('start', '空闲（无动作）', ''),
        ('proc', '进口开门中', 'A位空 + (炉1出口开门中/炉1出料中/水槽送出中) + 出口门关'),
        ('proc', '进料中（Q1.0 运行）', '进口开到位'),
        ('proc', '进口关门中', '传感器A(炉体2)上升沿：位1=1、剩1=6、件数+1'),
        ('proc', '加热中（共用周期 每12s）', '进口关到位'),
        ('proc', '步进中（一格：B沿 / 计时）', '位6空 且 有位 且 加热完成'),
        ('proc', '出口开门中', '一格走完 → 移位+减拍'),
        ('proc', '出料中（Q1.2 + Q0.7 同时转）', '出口开到位'),
        ('proc', '出料中2（出料段 Q0.7）', '传感器(出料)1→0：关出口门、清位6、件数-1'),
        ('proc', '出料器中（推料）', '检测出料 0→1：停 Q0.7'),
        ('end', '推料完成 → 回空闲', '检测出料 1→0：停出料器'),
    ]
    sides = [(5, 4, '继续加热', 'r1'), (10, 0, '回空闲', 'r1')]
    draw_chain(prs, '图 5  炉体2（FC12）状态机（含出料段）', chain, sides, node_w=5.4)

    # ---------------- 图 6 共用加热周期 ----------------
    chain = [
        ('start', '两炉节拍开始（每个扫描周期）', ''),
        ('dec', '炉1_静止 且 炉2_静止 ?', ''),
        ('dec', '任一炉有件 ?', '是'),
        ('dec', '四扇炉门全部关到位 ?', '是 → 共用_加热中 = 1'),
        ('proc', '定时器计时 12s', '是'),
        ('dec', '12s 到 ?', '否 → 定时器暂停（周期拉长，计数不丢）'),
        ('proc', '输出 共用_加热完成（单扫描脉冲）→ 两炉同时减一拍', '是'),
        ('end', '回到"任一炉有件?"继续循环', '下一周期'),
    ]
    s6 = draw_chain(prs, '图 6  共用加热周期（共用 FC13）', chain, node_w=6.0)
    note(s6, '否：①"静止"不满足（任一炉在动作）→ 共用_加热中 不置位/定时器暂停；'
             '②两炉都无件 → 共用_加热中 = 0（不加热）；③12s 未到 → 继续计时')

    prs.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    build()
