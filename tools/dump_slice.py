# -*- coding: utf-8 -*-
"""打印 bundle 中「起始标记」到「结束标记」之间的原文(压缩代码没有换行,直接看片段最可靠)。

用法: python -I dump_slice.py <bundle.js> <起始标记> <结束标记>
"""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # -I 模式下不读 PYTHONIOENCODING,自己设


def main() -> None:
    path, a, b = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(path, "r", encoding="utf-8", newline="") as f:
        s = f.read()
    i = s.find(a)
    if i < 0:
        raise SystemExit("start marker not found: %r" % a)
    j = s.find(b, i)
    if j < 0:
        raise SystemExit("end marker not found: %r" % b)
    j += len(b)
    print("count(start)=%d  slice=[%d:%d] len=%d" % (s.count(a), i, j, j - i))
    print(s[i:j])


if __name__ == "__main__":
    main()
