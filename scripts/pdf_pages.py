# -*- coding: utf-8 -*-
"""按页读取 PDF 文本。

用法：
    python pdf_pages.py <pdf路径> <起始页> <结束页>

依赖：pypdf（pip install pypdf）
"""
import sys
import io


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 1
    path = sys.argv[1]
    start = int(sys.argv[2])
    end = int(sys.argv[3])
    from pypdf import PdfReader
    reader = PdfReader(path)
    total = len(reader.pages)
    start = max(1, start)
    end = min(total, end)
    out = io.StringIO()
    for i in range(start - 1, end):
        try:
            text = reader.pages[i].extract_text() or ''
        except Exception as exc:  # noqa: BLE001
            text = '[page %d extract error: %s]' % (i + 1, exc)
        out.write('\n===== PAGE %d / %d =====\n%s\n' % (i + 1, total, text))
    sys.stdout.buffer.write(out.getvalue().encode('utf-8', errors='replace'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
