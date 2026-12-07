# -*- coding: utf-8 -*-
"""Main OB1：按工艺顺序调用各工段 FC。"""
import os
from ladlib import Doc

HERE = os.path.dirname(os.path.abspath(__file__))


def build():
    d = Doc('Main', 1, 'OB', '主程序：控制台 → 进料端 → 炉体1 → 水槽 → 炉体2')
    d.net('N1 采样函数块 FC9000', ('call', 'MHJ-PLC-Lab-Function-S71200', 'FC'))
    d.net('N2 控制台', ('call', '控制台', 'FC'))
    d.net('N3 进料端', ('call', '进料端', 'FC'))
    d.net('N4 炉体1', ('call', '炉体1', 'FC'))
    d.net('N5 水槽', ('call', '水槽', 'FC'))
    d.net('N6 炉体2', ('call', '炉体2', 'FC'))

    out = os.path.join(HERE, 'lad', 'Main.xml')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(d.xml())
    print(out)


if __name__ == '__main__':
    build()
