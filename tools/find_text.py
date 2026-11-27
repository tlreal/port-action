# -*- coding: utf-8 -*-
"""列出文件里某个子串的每一次出现,并带上前后文(看压缩代码里的文案很方便)。

用法: python -I find_text.py <文件> <子串> [前后文宽度=40]
"""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # -I 模式下不读 PYTHONIOENCODING,自己设


def main() -> None:
    path, needle = sys.argv[1], sys.argv[2]
    width = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    with open(path, "r", encoding="utf-8", newline="") as f:
        s = f.read()
    i = 0
    n = 0
    while True:
        i = s.find(needle, i)
        if i < 0:
            break
        n += 1
        ctx = s[max(0, i - width): i + len(needle) + width].replace("\n", "\\n").replace("\r", "")
        print("#%d @%d  %s" % (n, i, ctx))
        i += len(needle)
    print("total %d" % n)


if __name__ == "__main__":
    main()
