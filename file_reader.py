"""
file_reader.py: read resume text from .txt, .docx or .pdf using only the
Python standard library.

 .txt  : read directly
 .docx : a .docx file is really a ZIP folder; the text is in word/document.xml
 .pdf  : a small built-in PDF reader (zlib + regular expressions) that works for
         PDFs made by Word, Google Docs, Canva or a browser. Scanned / photo PDFs
         contain no text, so they cannot be read.
"""

import re
import zipfile
import zlib
import xml.etree.ElementTree as ET


def read_file(path):
    low = path.lower()
    if low.endswith(".txt"):
        with open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    if low.endswith(".docx"):
        return read_docx(path)
    if low.endswith(".pdf"):
        return read_pdf(path)
    raise ValueError("Please choose a .txt, .docx or .pdf file")


# ------------------------------- DOCX -------------------------------------
def read_docx(path):
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    lines = []
    for para in root.iter(W + "p"):              # every paragraph
        text = "".join(t.text or "" for t in para.iter(W + "t"))
        lines.append(text)
    return "\n".join(lines)


# -------------------------------- PDF -------------------------------------
def read_pdf(path):
    with open(path, "rb") as f:
        data = f.read()
    text = _simple_pdf_text(data)
    if len(text.split()) < 20:
        raise ValueError("Could not read text from this PDF (it may be scanned or use special "
                         "fonts). Save the resume as .docx or .txt, or paste the text.")
    return text


def _simple_pdf_text(data):
    """
    A small PDF text reader:
      1. collect every PDF object (also the ones packed inside compressed object streams)
      2. for every font, read its ToUnicode map (glyph code -> real character)
      3. walk the page content streams and decode the text-drawing commands
         (Tf = choose font, Tj / TJ = draw text, Td / T* / Tm = move to a new line)
    """
    objects = _pdf_objects(data)
    font_names = {}                                   # /F1 -> object number
    for body in objects.values():
        for block in re.findall(rb"/Font\s*<<(.*?)>>", body, re.S):
            for name, num in re.findall(rb"/([^\s/<>\[\]()]+)\s+(\d+)\s+0\s+R", block):
                font_names.setdefault(name, int(num))
    cmaps = {}
    for name, num in font_names.items():
        m = re.search(rb"/ToUnicode\s+(\d+)\s+0\s+R", objects.get(num, b""))
        if m:
            cmaps[name] = _parse_cmap(objects.get(int(m.group(1)), b""))

    out = []
    token = re.compile(rb"/([^\s/<>\[\]()]+)\s+[\d.]+\s+Tf|\[(.*?)\]\s*TJ|(\((?:\\.|[^\\)])*\)|<[0-9A-Fa-f\s]*>)\s*Tj"
                       rb"|(-?[\d.]+)\s+(-?[\d.]+)\s+(Td|TD|Tm)|(T\*|')", re.S)
    for body in objects.values():
        if b"BT" not in body or b"Tf" not in body:
            continue
        last_y = None
        for block in re.findall(rb"BT(.*?)ET", body, re.S):
            font, line = None, []
            for t in token.finditer(block):
                if t.group(1):
                    font = t.group(1)
                elif t.group(2) is not None:
                    for part in re.finditer(rb"(\((?:\\.|[^\\)])*\)|<[0-9A-Fa-f\s]*>)|(-?\d+\.?\d*)", t.group(2)):
                        if part.group(1):
                            line.append(_decode(part.group(1), cmaps.get(font)))
                        elif float(part.group(2)) < -200:   # a big gap means a space
                            line.append(" ")
                elif t.group(3):
                    line.append(_decode(t.group(3), cmaps.get(font)))
                elif t.group(6):                  # Td / TD move by (x, y); Tm sets x, y
                    y = float(t.group(5))
                    moved_down = (y != 0) if t.group(6) != b"Tm" else (last_y is not None and y != last_y)
                    if t.group(6) == b"Tm":
                        last_y = y
                    if moved_down:
                        line.append("\n")
                elif t.group(7):                  # T* and ' always start a new line
                    line.append("\n")
            out.append("".join(line))
    text = "\n".join(out)
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


def _pdf_objects(data):
    """Return {object number: bytes}; streams are decompressed."""
    objects = {}
    for m in re.finditer(rb"(\d+)\s+0\s+obj(.*?)endobj", data, re.S):
        body = m.group(2)
        sm = re.search(rb"stream\r?\n(.*?)\r?\n?endstream", body, re.S)
        if sm:
            raw = sm.group(1)
            try:
                raw = zlib.decompress(raw)
            except zlib.error:
                pass
            head = body[:sm.start()]
            objects[int(m.group(1))] = head + b"\n" + raw
            if b"/ObjStm" in head:                    # many small objects packed together
                first = int(re.search(rb"/First\s+(\d+)", head).group(1))
                nums = re.findall(rb"(\d+)\s+(\d+)", raw[:first])
                for i, (num, off) in enumerate(nums):
                    end = int(nums[i + 1][1]) if i + 1 < len(nums) else len(raw) - first
                    objects[int(num)] = raw[first + int(off): first + end]
        else:
            objects[int(m.group(1))] = body
    return objects


def _parse_cmap(cmap):
    """Read 'bfchar' and 'bfrange' entries: glyph code -> unicode text."""
    table = {}
    hexs = lambda h: bytes.fromhex(h.decode()).decode("utf-16-be", "ignore")
    for block in re.findall(rb"beginbfchar(.*?)endbfchar", cmap, re.S):
        for src, dst in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>", block):
            table[int(src, 16)] = hexs(dst)
    for block in re.findall(rb"beginbfrange(.*?)endbfrange", cmap, re.S):
        for a, b, dst in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]+>|\[[^\]]*\])", block):
            lo, hi = int(a, 16), int(b, 16)
            if dst.startswith(b"["):
                for i, d in enumerate(re.findall(rb"<([0-9A-Fa-f]+)>", dst)):
                    table[lo + i] = hexs(d)
            else:
                start = int(dst[1:-1], 16)
                for i in range(hi - lo + 1):
                    table[lo + i] = chr(start + i)
    # how many bytes one character code uses, e.g. <0000> <FFFF> means 2 bytes
    m = re.search(rb"begincodespacerange\s*<([0-9A-Fa-f]+)>", cmap)
    width = len(m.group(1)) // 2 if m else (2 if any(k > 255 for k in table) else 1)
    return table, width


def _decode(s, cmap):
    """Decode a PDF string, (literal) or <hex>, using the font's map if it has one."""
    raw = bytes.fromhex(re.sub(rb"\s", b"", s[1:-1]).decode() + ("0" if len(re.sub(rb"\s", b"", s[1:-1])) % 2 else "")) \
        if s.startswith(b"<") else _unescape_bytes(s[1:-1])
    if not cmap:
        return raw.decode("latin-1")
    table, width = cmap
    codes = [int.from_bytes(raw[i:i + width], "big") for i in range(0, len(raw), width)]
    return "".join(table.get(c, "") for c in codes)


def _unescape_bytes(b):
    b = re.sub(rb"\\([nrtbf()\\])", lambda m: {b"n": b"\n", b"r": b"", b"t": b"\t", b"b": b"",
                                               b"f": b"", b"(": b"(", b")": b")", b"\\": b"\\"}[m.group(1)], b)
    return re.sub(rb"\\(\d{1,3})", lambda m: bytes([int(m.group(1), 8) % 256]), b)
