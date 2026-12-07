# -*- coding: utf-8 -*-
"""绘制 6 张流程图（PNG），用于嵌入 Word 文档。"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = r'G:\PLC项目\文档\images'
os.makedirs(OUT_DIR, exist_ok=True)
S = 2  # 超采样倍数

FONT_CANDIDATES = [
    r'C:\Windows\Fonts\msyh.ttc',
    r'C:\Windows\Fonts\msyhbd.ttc',
    r'C:\Windows\Fonts\simhei.ttf',
    r'C:\Windows\Fonts\simsun.ttc',
]

def load_font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()

COL_PROC = (219, 234, 248)
COL_PROC_B = (31, 59, 99)
COL_DEC = (255, 242, 204)
COL_DEC_B = (191, 143, 0)
COL_START = (209, 240, 216)
COL_START_B = (46, 125, 50)
COL_END = (252, 218, 218)
COL_END_B = (176, 58, 58)
COL_TEXT = (33, 33, 33)
COL_ARROW = (90, 90, 90)
COL_LABEL = (176, 58, 58)


class Flow:
    def __init__(self, w, h, title=''):
        self.w, self.h = w * S, h * S
        self.img = Image.new('RGB', (self.w, self.h), 'white')
        self.d = ImageDraw.Draw(self.img)
        self.nodes = {}
        self.title = title
        if title:
            f = load_font(30 * S)
            tw = self.d.textlength(title, font=f)
            self.d.text(((self.w - tw) / 2, 18 * S), title, font=f, fill=(31, 59, 99))

    def _wrap(self, text, font, maxw):
        lines = []
        for raw in text.split('\n'):
            cur = ''
            for ch in raw:
                if self.d.textlength(cur + ch, font=font) <= maxw:
                    cur += ch
                else:
                    if cur:
                        lines.append(cur)
                    cur = ch
            lines.append(cur)
        return lines

    def node(self, nid, kind, x, y, w, h, text):
        x, y, w, h = x * S, y * S, w * S, h * S
        if kind == 'dec':
            pts = [(x + w / 2, y), (x + w, y + h / 2), (x + w / 2, y + h), (x, y + h / 2)]
            self.d.polygon(pts, fill=COL_DEC, outline=COL_DEC_B, width=2 * S)
        else:
            fill, border = {
                'start': (COL_START, COL_START_B),
                'end': (COL_END, COL_END_B),
                'proc': (COL_PROC, COL_PROC_B),
            }[kind]
            r = h / 2 if kind in ('start', 'end') else 10 * S
            self.d.rounded_rectangle([x, y, x + w, y + h], radius=r, fill=fill,
                                     outline=border, width=2 * S)
        font_size = 15 * S if kind != 'dec' else 14 * S
        font = load_font(font_size)
        maxw = (w - 20 * S) if kind != 'dec' else (w * 0.62)
        lines = self._wrap(text, font, maxw)
        lh = font_size + 6 * S
        total = lh * len(lines)
        cy = y + h / 2 - total / 2
        for ln in lines:
            tw = self.d.textlength(ln, font=font)
            self.d.text((x + w / 2 - tw / 2, cy), ln, font=font, fill=COL_TEXT)
            cy += lh
        self.nodes[nid] = (x, y, w, h, kind)

    def _pt(self, nid, side):
        x, y, w, h, kind = self.nodes[nid]
        if side == 'top':    return (x + w / 2, y)
        if side == 'bottom': return (x + w / 2, y + h)
        if side == 'left':   return (x, y + h / 2)
        if side == 'right':  return (x + w, y + h / 2)
        return (x + w / 2, y + h / 2)

    def arrow(self, p1, p2, label='', color=COL_ARROW, dashed=False, both=False):
        d = self.d
        wdt = max(2, int(2.2 * S))
        if dashed:
            # 虚线：手动分段
            dx, dy = p2[0] - p1[0], p2[1] - p1[1]
            dist = max(1.0, (dx * dx + dy * dy) ** 0.5)
            seg = 12 * S
            t = 0
            while t < dist - seg * 0.6:
                a = (p1[0] + dx * t / dist, p1[1] + dy * t / dist)
                b = (p1[0] + dx * min(t + seg * 0.6, dist) / dist, p1[1] + dy * min(t + seg * 0.6, dist) / dist)
                d.line([a, b], fill=color, width=wdt)
                t += seg
        else:
            d.line([p1, p2], fill=color, width=wdt)
        # 箭头
        import math
        ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        L = 14 * S
        a1 = (p2[0] - L * math.cos(ang - 0.38), p2[1] - L * math.sin(ang - 0.38))
        a2 = (p2[0] - L * math.cos(ang + 0.38), p2[1] - L * math.sin(ang + 0.38))
        d.polygon([p2, a1, a2], fill=color)
        if both:
            ang2 = ang + math.pi
            b1 = (p1[0] - L * math.cos(ang2 - 0.38), p1[1] - L * math.sin(ang2 - 0.38))
            b2 = (p1[0] - L * math.cos(ang2 + 0.38), p1[1] - L * math.sin(ang2 + 0.38))
            d.polygon([p1, b1, b2], fill=color)
        if label:
            f = load_font(13 * S)
            tw = d.textlength(label, font=f)
            mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
            pad = 3 * S
            d.rectangle([mx - tw / 2 - pad, my - 10 * S - pad, mx + tw / 2 + pad, my + 10 * S + pad],
                        fill='white')
            d.text((mx - tw / 2, my - 10 * S), label, font=f, fill=COL_LABEL)

    def poly_arrow(self, pts, label='', color=COL_ARROW):
        n = len(pts) - 1
        for i in range(n):
            lab = ''
            if label:
                if i == 0:
                    lab = label
            self.arrow(pts[i], pts[i + 1], label=lab, color=color)

    def save(self, name):
        path = os.path.join(OUT_DIR, name)
        self.img = self.img.resize((self.w // S, self.h // S), Image.LANCZOS)
        self.img.save(path, 'PNG')
        return path


# ---------------------------------------------------------------- 图1 全线主流程
def fig_main():
    f = Flow(1160, 1560, '图 1  全线主流程（进料 → 炉体1 → 水槽 → 炉体2 → 出料）')
    # 左列：进料 + 炉体1 + 水槽
    f.node('S', 'start', 170, 70, 250, 52, '自动运行 = 1')
    f.node('C1', 'dec', 130, 150, 330, 84, '进料位有件\n且 炉1_位1 = 0 ?')
    f.node('W1', 'proc', 40, 165, 70, 54, '等待')
    f.node('P1', 'proc', 150, 260, 290, 56, '炉体1 进口门开 → 进料中\n（Q1.3）')
    f.node('C2', 'dec', 150, 340, 290, 76, '传感器A（炉体1）\n0→1 ?')
    f.node('P2', 'proc', 140, 440, 310, 76, '进料完成：置位1、剩1 = 5\n关进口门、件数 +1')
    f.node('P3', 'proc', 140, 540, 310, 62, '加热周期：共用_加热完成\n（每 12s 一拍）')
    f.node('C3', 'dec', 130, 626, 330, 84, '出口位有件 且\n剩5 = 0 ?')
    f.node('P4', 'proc', 60, 626, 60, 84, '步进\n一格')
    f.node('C4', 'dec', 130, 736, 330, 84, '水槽_就绪 ?')
    f.node('W2', 'proc', 40, 750, 70, 56, '等待\n水槽')
    f.node('P5', 'proc', 140, 844, 310, 62, '炉体1 出口门开 → 出料中\n（Q1.5 送件入水槽）')
    f.node('C5', 'dec', 140, 930, 310, 76, '水槽进口对射恢复 ?')
    f.node('P6', 'proc', 120, 1030, 350, 92, '水槽淬火：接件→对中→下降\n→淬火3s→上升→等待\n（平台只有一件）')
    f.node('C6', 'dec', 130, 1146, 330, 84, '炉体1 再次出料 ?')
    f.node('P7', 'proc', 60, 1250, 210, 66, '同步交换\n旧件→炉体2')
    f.node('P8', 'proc', 300, 1250, 210, 66, '批末(5s无件)\n直接送出')
    # 右列：炉体2 + 出料
    f.node('P9', 'proc', 700, 560, 330, 76, '炉体2 进料\n（进口门与炉1 出口门同时开）')
    f.node('P10', 'proc', 700, 660, 330, 62, '炉体2 加热 6 拍 → 步进一格')
    f.node('C7', 'dec', 700, 746, 330, 84, '位6 有件 且\n剩6 = 0 ?')
    f.node('P11', 'proc', 700, 850, 330, 70, '出口门开 → 出料中\nQ1.2 + Q0.7 同时转')
    f.node('C8', 'dec', 700, 940, 330, 84, '传感器（出料）\n1→0 ?')
    f.node('P12', 'proc', 700, 1044, 330, 70, '关出口门、清位6、件数-1\n进入出料段（Q0.7）')
    f.node('C9', 'dec', 700, 1134, 330, 84, '检测出料 0→1 ?')
    f.node('P13', 'proc', 700, 1238, 330, 62, '停 Q0.7 → 出料器动作')
    f.node('C10', 'dec', 700, 1320, 330, 84, '检测出料 1→0 ?')
    f.node('P14', 'end', 720, 1430, 290, 56, '出料器停 → 完成一件')
    # 连线
    f.poly_arrow([f._pt('S', 'bottom'), f._pt('C1', 'top')])
    f.poly_arrow([f._pt('C1', 'left'), f._pt('W1', 'right')], '否')
    f.poly_arrow([f._pt('W1', 'top'), (75 * 2, 120 * 2), (f._pt('C1', 'top')[0], 120 * 2),
                  f._pt('C1', 'top')], '')
    f.poly_arrow([f._pt('C1', 'bottom'), f._pt('P1', 'top')], '是')
    f.poly_arrow([f._pt('P1', 'bottom'), f._pt('C2', 'top')])
    f.poly_arrow([f._pt('C2', 'bottom'), f._pt('P2', 'top')], '是')
    f.poly_arrow([f._pt('P2', 'bottom'), f._pt('P3', 'top')])
    f.poly_arrow([f._pt('P3', 'bottom'), f._pt('C3', 'top')])
    f.poly_arrow([f._pt('C3', 'left'), f._pt('P4', 'right')], '否')
    f.poly_arrow([f._pt('P4', 'top'), (90 * 2, 105 * 2), (90 * 2, 430 * 2), (f._pt('C2', 'top')[0], 430 * 2),
                  f._pt('C2', 'top')])
    f.poly_arrow([f._pt('C3', 'bottom'), f._pt('C4', 'top')], '是')
    f.poly_arrow([f._pt('C4', 'left'), f._pt('W2', 'right')], '否')
    f.poly_arrow([f._pt('W2', 'bottom'), (75 * 2, 1060 * 2), (f._pt('P6', 'left')[0], 1060 * 2)])
    f.poly_arrow([f._pt('C4', 'bottom'), f._pt('P5', 'top')], '是')
    f.poly_arrow([f._pt('P5', 'bottom'), f._pt('C5', 'top')])
    f.poly_arrow([f._pt('C5', 'bottom'), f._pt('P6', 'top')], '是')
    f.poly_arrow([f._pt('P6', 'bottom'), f._pt('C6', 'top')])
    f.poly_arrow([f._pt('C6', 'left'), f._pt('P7', 'top')], '是')
    f.poly_arrow([f._pt('C6', 'right'), f._pt('P8', 'top')], '5s无件')
    f.poly_arrow([f._pt('P7', 'bottom'), (165 * 2, 1380 * 2), (850 * 2, 1380 * 2),
                  (f._pt('P9', 'bottom')[0], 1380 * 2), f._pt('P9', 'bottom')])
    f.poly_arrow([f._pt('P8', 'bottom'), (405 * 2, 1400 * 2), (850 * 2, 1400 * 2),
                  (f._pt('P9', 'bottom')[0], 1400 * 2), f._pt('P9', 'bottom')])
    f.poly_arrow([f._pt('P9', 'bottom'), f._pt('P10', 'top')])
    f.poly_arrow([f._pt('P10', 'bottom'), f._pt('C7', 'top')])
    f.poly_arrow([f._pt('C7', 'bottom'), f._pt('P11', 'top')], '是')
    f.poly_arrow([f._pt('C7', 'left'), (655 * 2, f._pt('C7', 'left')[1]),
                  (655 * 2, f._pt('P10', 'left')[1]), f._pt('P10', 'left')], '否 继续加热')
    f.poly_arrow([f._pt('P11', 'bottom'), f._pt('C8', 'top')])
    f.poly_arrow([f._pt('C8', 'bottom'), f._pt('P12', 'top')], '是')
    f.poly_arrow([f._pt('P12', 'bottom'), f._pt('C9', 'top')])
    f.poly_arrow([f._pt('C9', 'bottom'), f._pt('P13', 'top')], '是')
    f.poly_arrow([f._pt('P13', 'bottom'), f._pt('C10', 'top')])
    f.poly_arrow([f._pt('C10', 'bottom'), f._pt('P14', 'top')], '是')
    f.poly_arrow([f._pt('P14', 'right'), (1100 * 2, 1458 * 2), (1100 * 2, 96 * 2),
                  (f._pt('S', 'right')[0], 96 * 2), f._pt('S', 'right')], '循环')
    return f.save('fig1_主流程.png')


# ---------------------------------------------------------------- 图2 启停复位链
def fig_startstop():
    chain = [
        ('A', 'start', '操作输入：急停 %I3.3(常闭) / 停止 %I3.2(常闭) / 自动 %I3.5 / 启动 %I3.0',
         '取反：急停信号 = NOT 急停按钮，停止信号 = NOT 停止'),
        ('B', 'proc', '急停信号 = 1（正常）· 停止信号 = 1（未按）',
         '自动 AND 启动 AND 停止信号 AND NOT 急停'),
        ('C', 'proc', '置位 自动运行 = 1（自锁）', '停止 OR 急停 OR 非自动 OR 报警总汇'),
        ('D', 'proc', '复位 自动运行 = 0 → 全线停', '复位按钮 %I3.1 且 急停已恢复'),
        ('E', 'proc', '清报警锁存 + 清全厂状态与计数\n（两炉位/剩余/件数、水槽状态）', '急停按下时置位'),
        ('F', 'proc', '报警锁存 = 1', '报警锁存或急停'),
        ('G', 'proc', '报警总汇 = 急停 OR 报警锁存', '有报警'),
        ('H', 'end', '红灯 %Q2.7 亮 · 自动运行被复位 · 全线停', ''),
    ]
    sides = [
        ('F', 'E', '', 'r1'),
    ]
    return state_chain('fig2_启停复位链.png', '图 2  启停 / 复位 / 急停链（控制台 FC1）', chain, sides,
                       canvas_w=1220, node_w=680, x0=90)


# ---------------------------------------------------------------- 状态机绘制器（纵向主链 + 右侧回环）
def state_chain(fname, title, chain, sides=(), canvas_w=1220, node_w=560, node_h=64, gap=52,
                x0=120, y0=80):
    n_nodes = len(chain)
    height = y0 * 2 + n_nodes * node_h + (n_nodes - 1) * gap
    f = Flow(canvas_w, height, title)
    pos = {}
    for i, (nid, kind, text, _) in enumerate(chain):
        y = y0 + i * (node_h + gap)
        f.node(nid, kind, x0, y, node_w, node_h, text)
        pos[nid] = (x0 * S, y * S, node_w * S, node_h * S)
    # 主链箭头（节点底 → 下一节点顶），标签放右侧
    for i in range(n_nodes - 1):
        nid, kind, text, lab = chain[i]
        nid2 = chain[i + 1][0]
        p1 = f._pt(nid, 'bottom')
        p2 = f._pt(nid2, 'top')
        f.arrow(p1, p2)
        if lab:
            font = load_font(13 * S)
            lns = lab.split('\n')
            tw = max(f.d.textlength(x, font=font) for x in lns)
            lh = 17 * S
            lx = p1[0] + 14 * S
            ly = (p1[1] + p2[1]) / 2 - (lh * len(lns)) / 2
            f.d.rectangle([lx - 3 * S, ly - 3 * S, lx + tw + 3 * S, ly + lh * len(lns) + 2 * S], fill='white')
            for k, x in enumerate(lns):
                f.d.text((lx, ly + k * lh), x, font=font, fill=COL_LABEL)
    # 右侧回环/分支边
    rails = sorted(set([r for (_a, _b, _l, r) in sides]))
    rail_x = {}
    for k, r in enumerate(rails):
        rail_x[r] = (880 + k * 26) * S
    for (a, b, lab, r) in sides:
        ax, ay, aw, ah = pos[a]
        bx, by, bw, bh = pos[b]
        rx = rail_x[r]
        p1 = (ax + aw, ay + ah / 2)
        p2 = (bx + bw, by + bh / 2)
        pts = [p1, (rx, p1[1]), (rx, p2[1]), p2]
        for t in range(len(pts) - 1):
            f.arrow(pts[t], pts[t + 1])
        if lab:
            font = load_font(12 * S)
            lns = lab.split('\n')
            tw = max(f.d.textlength(x, font=font) for x in lns)
            lh = 16 * S
            my = p1[1] + (30 * S if p2[1] > p1[1] else -30 * S)
            f.d.rectangle([rx + 4 * S, my - lh * len(lns) / 2, rx + tw + 10 * S, my + lh * len(lns) / 2], fill='white')
            for k, x in enumerate(lns):
                f.d.text((rx + 6 * S, my - lh * len(lns) / 2 + k * lh), x, font=font, fill=COL_LABEL)
    return f.save(fname)


def fig_f1():
    chain = [
        ('S', 'start', '空闲（无动作）', 'A位空 + 门口有件 + 出口门未开'),
        ('I1', 'proc', '进口开门中', '进口开到位'),
        ('I2', 'proc', '进料中（Q1.3 运行）', '传感器A 上升沿（进料完成）\n置位1、剩1=5、件数+1'),
        ('I3', 'proc', '进口关门中', '进口关到位'),
        ('H', 'proc', '加热中（共用周期：每 12s 一拍）', '出口位空 且 有位 且 加热完成'),
        ('J', 'proc', '步进中（一格：B沿 / 计时）', '一格走完 → 移位+减拍'),
        ('E1', 'proc', '出口开门中', '出口开到位'),
        ('E2', 'proc', '出料中（Q1.5 送件入水槽）', '水槽进口对射恢复（出料完成）\n清位5、件数-1'),
        ('E3', 'proc', '出口关门中', '出口关到位'),
    ]
    sides = [
        ('J', 'H', '继续加热', 'r1'),
        ('E3', 'S', '回空闲', 'r1'),
        ('H', 'E1', '待出料(位5且剩5=0)\n+ 水槽_就绪', 'r2'),
    ]
    return state_chain('fig3_炉体1状态机.png', '图 3  炉体1（FC3）状态机',
                       [tuple(x) + ('' if len(x) > 3 else '') if False else x for x in chain], sides)


def fig_tank():
    chain = [
        ('T0', 'start', '待机（空平台）', '炉体1 出料中 + 平台上升到位'),
        ('T1', 'proc', '接件中（Q1.6 正转）', '接件完成（进口对射变化）'),
        ('T2', 'proc', '对中中（Q1.7 反转）', '对中完成'),
        ('T3', 'proc', '下降中（设定值 10.0 = 下位）', '下降到位'),
        ('T4', 'proc', '淬火中（3s）', '淬火 3s 到'),
        ('T5', 'proc', '上升中（设定值 0.0 = 上位）', '上升到位'),
        ('T6', 'proc', '等待中（平台上有淬火件）', '炉体1 再出料 或 批末 5s'),
        ('T7', 'proc', '送出中（正转：旧件→炉体2）', '送出完成（旧件离开+新件到位）'),
        ('T8', 'end', '完成', ''),
    ]
    sides = [
        ('T8', 'T0', '回待机', 'r1'),
        ('T6', 'T7', '', 'r1'),
    ]
    return state_chain('fig4_水槽状态机.png', '图 4  水槽（FC11）状态机', chain, sides)


def fig_f2():
    chain = [
        ('S', 'start', '空闲（无动作）', 'A位空 + (炉1出口开门中 / 炉1出料中 / 水槽送出中) + 出口门关'),
        ('I1', 'proc', '进口开门中', '进口开到位'),
        ('I2', 'proc', '进料中（Q1.0 运行）', '传感器A(炉体2) 上升沿\n置位1、剩1=6、件数+1'),
        ('I3', 'proc', '进口关门中', '进口关到位'),
        ('H', 'proc', '加热中（共用周期：每 12s 一拍）', '位6空 且 有位 且 加热完成'),
        ('J', 'proc', '步进中（一格：B沿 / 计时）', '一格走完 → 移位+减拍'),
        ('E1', 'proc', '出口开门中', '出口开到位'),
        ('E2', 'proc', '出料中（Q1.2 + Q0.7 同时转）', '传感器(出料) 1→0\n关输出门、清位6、件数-1'),
        ('E3', 'proc', '出料中2（出料段：Q0.7 继续）', '检测出料 0→1\n停 Q0.7'),
        ('E4', 'proc', '出料器中（推料）', '检测出料 1→0'),
        ('E5', 'proc', '推料完成', ''),
    ]
    sides = [
        ('J', 'H', '继续加热', 'r1'),
        ('E5', 'S', '回空闲', 'r1'),
        ('H', 'E1', '待出料(位6且剩6=0)\n+ 下游空闲', 'r2'),
        ('I2', 'I3', '12s 无件 → 取消进料', 'r2'),
    ]
    return state_chain('fig5_炉体2状态机.png', '图 5  炉体2（FC12）状态机（含出料段）', chain, sides)


def fig_heat():
    f = Flow(1000, 820, '图 6  共用加热周期（共用 FC13）')
    f.node('A', 'dec', 330, 70, 340, 84, '炉1_静止 且 炉2_静止 ?')
    f.node('B', 'dec', 330, 180, 340, 84, '任一炉有件 ?')
    f.node('C', 'proc', 350, 290, 300, 52, '共用_加热中 = 1')
    f.node('D', 'end', 40, 200, 240, 56, '共用_加热中 = 0\n（不加热）')
    f.node('E', 'dec', 330, 380, 340, 84, '四扇炉门全部关到位 ?')
    f.node('F', 'proc', 350, 490, 300, 56, '定时器计时 12s')
    f.node('G', 'proc', 350, 570, 300, 52, '（任一门开/炉在动作）\n定时器暂停，周期拉长')
    f.node('H', 'dec', 330, 650, 340, 84, '12s 到 ?')
    f.node('I', 'proc', 330, 750, 340, 56, '输出 共用_加热完成（单扫描脉冲）\n→ 两炉同时减一拍')
    f.poly_arrow([f._pt('A', 'bottom'), f._pt('B', 'top')], '是')
    f.poly_arrow([f._pt('A', 'left'), f._pt('D', 'right')], '否')
    f.poly_arrow([f._pt('B', 'bottom'), f._pt('C', 'top')], '是')
    f.poly_arrow([f._pt('B', 'left'), f._pt('D', 'right')], '否')
    f.poly_arrow([f._pt('C', 'bottom'), f._pt('E', 'top')])
    f.poly_arrow([f._pt('E', 'bottom'), f._pt('F', 'top')], '是')
    f.poly_arrow([f._pt('E', 'right'), (740 * 2, 422 * 2), (740 * 2, 596 * 2),
                  f._pt('G', 'right')], '否')
    f.poly_arrow([f._pt('G', 'left'), (200 * 2, 596 * 2), (200 * 2, 500 * 2),
                  f._pt('F', 'left')], '门关好后继续')
    f.poly_arrow([f._pt('F', 'bottom'), f._pt('H', 'top')])
    f.poly_arrow([f._pt('H', 'bottom'), f._pt('I', 'top')], '是')
    f.poly_arrow([f._pt('I', 'right'), (760 * 2, 778 * 2), (760 * 2, 316 * 2),
                  f._pt('C', 'right')], '下一周期')
    f.poly_arrow([f._pt('H', 'left'), (250 * 2, 692 * 2), (250 * 2, 518 * 2),
                  f._pt('F', 'left')], '未到:继续计时')
    return f.save('fig6_共用加热周期.png')


if __name__ == '__main__':
    for fn in (fig_main, fig_startstop, fig_f1, fig_tank, fig_f2, fig_heat):
        print(fn())
