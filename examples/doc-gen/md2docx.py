# -*- coding: utf-8 -*-
"""把 Markdown 程序说明文档转换为 Word（.docx）。

结构：封面 → 目录域 → 各章（标题层级/表格/代码块/列表）→ 页脚页码。
"""
import io, os, re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

MD = r'G:\PLC项目\文档\程序说明文档V1.0.md'
OUT = r'G:\PLC项目\文档\辊底式生产线程序说明文档V1.1.docx'

BODY_FONT = '宋体'
HEAD_FONT = '微软雅黑'
CODE_FONT = 'Consolas'
MAIN_COLOR = RGBColor(0x1F, 0x3B, 0x63)
GREY = RGBColor(0x59, 0x59, 0x59)


def set_eastasia(run, font_name):
    run.font.name = font_name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    rfonts.set(qn('w:eastAsia'), font_name)
    rfonts.set(qn('w:ascii'), font_name)
    rfonts.set(qn('w:hAnsi'), font_name)


def shade(cell_or_par, hex_color):
    el = cell_or_par._element
    pr = el.get_or_add_pPr() if hasattr(el, 'get_or_add_pPr') else el.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    pr.append(shd)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld1 = OxmlElement('w:fldChar'); fld1.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve'); instr.text = 'PAGE'
    fld2 = OxmlElement('w:fldChar'); fld2.set(qn('w:fldCharType'), 'end')
    run._r.append(fld1); run._r.append(instr); run._r.append(fld2)
    set_eastasia(run, BODY_FONT)
    run.font.size = Pt(9)


def add_toc_field(doc):
    p = doc.add_paragraph()
    run = p.add_run()
    fld1 = OxmlElement('w:fldChar'); fld1.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve')
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld2 = OxmlElement('w:fldChar'); fld2.set(qn('w:fldCharType'), 'separate')
    t = OxmlElement('w:t'); t.text = '（在 Word 中右键→更新域 生成目录）'
    fld3 = OxmlElement('w:fldChar'); fld3.set(qn('w:fldCharType'), 'end')
    run._r.append(fld1); run._r.append(instr); run._r.append(fld2); run._r.append(t); run._r.append(fld3)


INLINE = re.compile(r'(\*\*[^*]+\*\*|`[^`]+`)')


def add_inline(par, text, size=10.5, color=None, bold_all=False):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith('**') and part.endswith('**'):
            r = par.add_run(part[2:-2]); r.bold = True; set_eastasia(r, BODY_FONT)
        elif part.startswith('`') and part.endswith('`'):
            r = par.add_run(part[1:-1]); r.font.name = CODE_FONT
            r.font.size = Pt(size - 0.5)
            rpr = r._element.get_or_add_rPr()
            rfonts = OxmlElement('w:rFonts'); rfonts.set(qn('w:eastAsia'), BODY_FONT)
            rfonts.set(qn('w:ascii'), CODE_FONT); rfonts.set(qn('w:hAnsi'), CODE_FONT)
            rpr.append(rfonts)
            r.font.color.rgb = RGBColor(0xB0, 0x30, 0x30)
            continue
        else:
            r = par.add_run(part); set_eastasia(r, BODY_FONT)
            if bold_all:
                r.bold = True
        r.font.size = Pt(size)
        if color is not None:
            r.font.color.rgb = color


def md_to_docx():
    md = io.open(MD, encoding='utf-8').read().split('\n')
    doc = Document()
    # 页面设置
    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.0); sec.right_margin = Cm(2.0)
    sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.0)
    add_page_number_footer(sec)
    # 默认样式
    style = doc.styles['Normal']
    style.font.name = BODY_FONT
    style.font.size = Pt(10.5)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), BODY_FONT)
    for name, size in [('Heading 1', 18), ('Heading 2', 14), ('Heading 3', 12), ('Heading 4', 11)]:
        st = doc.styles[name]
        st.font.name = HEAD_FONT
        st.font.size = Pt(size)
        st.font.color.rgb = MAIN_COLOR
        st.font.bold = True
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn('w:rFonts'))
        if rf is None:
            rf = OxmlElement('w:rFonts'); rpr.append(rf)
        rf.set(qn('w:eastAsia'), HEAD_FONT)

    # ---------- 封面 ----------
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(150)
    r = p.add_run('辊底式（辊道式）热处理生产线'); set_eastasia(r, HEAD_FONT)
    r.font.size = Pt(28); r.bold = True; r.font.color.rgb = MAIN_COLOR
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2 = doc.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run('PLC 程序说明文档'); set_eastasia(r, HEAD_FONT)
    r.font.size = Pt(24); r.bold = True; r.font.color.rgb = MAIN_COLOR
    p3 = doc.add_paragraph(); p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.paragraph_format.space_before = Pt(30)
    r = p3.add_run('（交接维护用 · 适用于未参与开发的自动化工程师）'); set_eastasia(r, BODY_FONT)
    r.font.size = Pt(12); r.font.color.rgb = GREY
    for _ in range(6):
        doc.add_paragraph()
    info = [
        ('文档版本', 'V1.0'),
        ('基准工程', r'G:\PLC项目\生产线V1.0\辊底式程序\辊底式程序.ap17'),
        ('工程备份', 'G:\\PLC项目备份\\V1.0_20251128\\辊底式程序'),
        ('运行环境', 'S7-1200 CPU 1211C（PLC_1）· TIA Portal V17 · LAD'),
        ('程序规模', '211 个变量 · 9 个块 · 245 个程序段'),
        ('编制日期', '2026-12-04'),
    ]
    t = doc.add_table(rows=len(info), cols=2)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (k, v) in enumerate(info):
        c0, c1 = t.rows[i].cells
        c0.width = Cm(3.2); c1.width = Cm(11.5)
        p0 = c0.paragraphs[0]; r = p0.add_run(k); set_eastasia(r, BODY_FONT); r.font.size = Pt(10); r.bold = True
        shade(c0, 'DCE6F1')
        p1 = c1.paragraphs[0]; r = p1.add_run(v); set_eastasia(r, BODY_FONT); r.font.size = Pt(10)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('【待现场确认】项共 10 处，均已在正文标注'); set_eastasia(r, BODY_FONT)
    r.font.size = Pt(9.5); r.font.color.rgb = GREY
    doc.add_page_break()

    # ---------- 目录 ----------
    p = doc.add_paragraph(); r = p.add_run('目  录'); set_eastasia(r, HEAD_FONT)
    r.font.size = Pt(20); r.bold = True; r.font.color.rgb = MAIN_COLOR
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # 静态章节清单（不含页码，便于 PDF 阅读）
    for ln in md:
        mm = re.match(r'^(#{2,3})\s+(.*)$', ln.strip())
        if not mm:
            continue
        lvl = len(mm.group(1))
        title = mm.group(2)
        tp = doc.add_paragraph()
        tp.paragraph_format.left_indent = Cm(0.0 if lvl == 2 else 0.8)
        tp.paragraph_format.space_after = Pt(2 if lvl == 2 else 0)
        rr = tp.add_run(title)
        set_eastasia(rr, BODY_FONT)
        rr.font.size = Pt(11 if lvl == 2 else 9.5)
        rr.bold = (lvl == 2)
        if lvl == 3:
            rr.font.color.rgb = GREY
    note = doc.add_paragraph()
    nr = note.add_run('（在 Word 中右键点击下方域 → "更新域" 可生成带页码的自动目录）')
    set_eastasia(nr, BODY_FONT); nr.font.size = Pt(8.5); nr.font.color.rgb = GREY
    add_toc_field(doc)
    doc.add_page_break()

    # ---------- 正文 ----------
    i = 0
    n = len(md)
    mermaid_count = [0]
    in_code = False
    code_buf = []
    code_lang = ''
    table_buf = []
    while i < n:
        line = md[i].rstrip('\n')
        # 代码块
        if line.startswith('```'):
            if not in_code:
                in_code = True; code_lang = line[3:].strip(); code_buf = []
            else:
                in_code = False
                if code_lang == 'mermaid':
                    # 插入流程图图片（按顺序对应 images 目录）
                    import os as _os
                    fig_files = ['fig1_ai.png', 'fig2_ai.png', 'fig3_ai.png', 'fig4_ai.png', 'fig5_ai.png', 'fig6_ai.png']
                    idx = mermaid_count[0]
                    if idx < len(fig_files):
                        img_path = _os.path.join(r'G:\PLC项目\文档\images', fig_files[idx])
                        if _os.path.exists(img_path):
                            ip = doc.add_paragraph()
                            ip.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            ip.paragraph_format.space_before = Pt(6)
                            ip.paragraph_format.space_after = Pt(6)
                            ip.add_run().add_picture(img_path, width=Cm(16.8))
                    mermaid_count[0] += 1
                    code_buf = []   # 已用图片代替源码，不再输出代码
                for cl in code_buf:
                    p = doc.add_paragraph()
                    p.paragraph_format.space_after = Pt(0)
                    p.paragraph_format.left_indent = Cm(0.4)
                    r = p.add_run(cl if cl else ' ')
                    r.font.name = CODE_FONT; r.font.size = Pt(8.5)
                    rpr = r._element.get_or_add_rPr()
                    rf = OxmlElement('w:rFonts'); rf.set(qn('w:eastAsia'), BODY_FONT)
                    rf.set(qn('w:ascii'), CODE_FONT); rf.set(qn('w:hAnsi'), CODE_FONT)
                    rpr.append(rf)
                    shade(p, 'F2F2F2')
            i += 1
            continue
        if in_code:
            code_buf.append(line)
            i += 1
            continue
        # 表格
        if line.strip().startswith('|'):
            table_buf = []
            while i < n and md[i].strip().startswith('|'):
                table_buf.append(md[i].strip())
                i += 1
            rows = [r for r in table_buf if not re.match(r'^\|[\s:\-|]+\|$', r)]
            if rows:
                cells = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
                ncol = max(len(c) for c in cells)
                tb = doc.add_table(rows=len(cells), cols=ncol)
                tb.style = 'Table Grid'
                tb.autofit = True
                for ri, row in enumerate(cells):
                    for ci in range(ncol):
                        txt = row[ci] if ci < len(row) else ''
                        cell = tb.rows[ri].cells[ci]
                        par = cell.paragraphs[0]
                        par.paragraph_format.space_after = Pt(0)
                        if ri == 0:
                            add_inline(par, txt, size=9, bold_all=True)
                            shade(cell, 'DCE6F1')
                        else:
                            add_inline(par, txt, size=9)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
            continue
        # 标题
        m = re.match(r'^(#{1,4})\s+(.*)$', line)
        if m:
            level = len(m.group(1))
            text = m.group(2)
            if level == 1:
                p = doc.add_paragraph(); r = p.add_run(text); set_eastasia(r, HEAD_FONT)
                r.font.size = Pt(22); r.bold = True; r.font.color.rgb = MAIN_COLOR
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(12)
            else:
                h = doc.add_heading(level=level - 1)
                r = h.add_run(text); set_eastasia(r, HEAD_FONT)
                r.font.size = Pt({2: 18, 3: 14, 4: 12}.get(level, 12))
                r.bold = True; r.font.color.rgb = MAIN_COLOR
            i += 1
            continue
        # 分隔线
        if line.strip() == '---':
            p = doc.add_paragraph()
            pPr = p._element.get_or_add_pPr()
            pbdr = OxmlElement('w:pBdr')
            bottom = OxmlElement('w:bottom')
            bottom.set(qn('w:val'), 'single'); bottom.set(qn('w:sz'), '6')
            bottom.set(qn('w:space'), '1'); bottom.set(qn('w:color'), 'BFBFBF')
            pbdr.append(bottom); pPr.append(pbdr)
            i += 1
            continue
        # 引用
        if line.startswith('>'):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            add_inline(p, line.lstrip('> ').strip(), size=9.5, color=GREY)
            i += 1
            continue
        # 列表
        m = re.match(r'^(\s*)[-*]\s+(.*)$', line)
        if m:
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_after = Pt(1)
            add_inline(p, m.group(2))
            i += 1
            continue
        m = re.match(r'^(\s*)(\d+)[.)]\s+(.*)$', line)
        if m:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.55)
            add_inline(p, m.group(2) + '. ' + m.group(3))
            i += 1
            continue
        if line.strip() == '':
            i += 1
            continue
        # 普通段落
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.first_line_indent = Cm(0)
        add_inline(p, line.strip())
        i += 1

    doc.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    md_to_docx()
