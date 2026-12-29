#!/usr/bin/env python3
"""HWPX 도구. python-hwpx(Apache-2.0) 7.4.0 위의 얇은 명령줄. 원본은 덮어쓰지 않는다.
  info F | text F | replace F OUT pairs.json | cell F OUT 표 행 열 "글" | new spec.json OUT
  convert F.hwp OUT.hwpx | check F | diff A B | render F OUTDIR [쪽: 1,3-5]
"""
import sys, os, json, subprocess, difflib, zipfile
from pathlib import Path
from hwpx import HwpxDocument

def open_(f): return HwpxDocument.open(f)
def paras(d):
    for si, s in enumerate(d.sections):
        for pi, p in enumerate(s.paragraphs):
            yield si, pi, p
def lines(d):
    tn = 0
    def walk_table(t, name):
        for (r, c, cell) in cells(t):
            for p in cell.paragraphs:
                yield f"{name}[{r},{c}] {p.text}"
                for k, sub in enumerate(p.tables): yield from walk_table(sub, f"{name}.{k}")
    for si, pi, p in paras(d):
        yield f"s{si}p{pi} {p.text}"
        for t in p.tables:
            yield from walk_table(t, f"  t{tn}"); tn += 1
def cells(t):
    seen = set()
    for r in range(t.row_count):
        for c in range(t.column_count):
            cell = t.cell(r, c); a = tuple(cell.address)
            if a not in seen:
                seen.add(a); yield a[0], a[1], cell
def all_tables(d):  # text 명령의 t번호와 같은 순서(본문 최상위 표)
    return [t for _, _, p in paras(d) for t in p.tables]
def save(d, out, src=None):
    if src and Path(out).resolve() == Path(src).resolve(): sys.exit("원본 덮어쓰기 금지: 새 파일명을 주세요")
    d.save(out); check(out)
def check(f):
    d = open_(f); rep = d.validate()
    with zipfile.ZipFile(f) as z: bad = z.testzip()
    ok = not rep.issues and not bad
    print(json.dumps({"file": str(f), "ok": ok, "issues": [str(i) for i in rep.issues][:10]}, ensure_ascii=False))
    if not ok: sys.exit(1)

def info(f):
    d = open_(f)
    imgs = []
    if zipfile.is_zipfile(f):
        with zipfile.ZipFile(f) as z: imgs = [n for n in z.namelist() if n.startswith("BinData/")]
    out = {"sections": len(d.sections), "paragraphs": len(d.paragraphs),
           "tables": [f"t{i}: {t.row_count}x{t.column_count}" for i, t in enumerate(all_tables(d))],
           "images": len(imgs), "footnotes": len(d.notes.footnotes)}
    print(json.dumps(out, ensure_ascii=False, indent=1))

def new(spec, out):
    s = json.loads(Path(spec).read_text(encoding="utf-8")); base = Path(spec).parent
    d = HwpxDocument.new(); U = lambda mm: int(round(mm * 7200 / 25.4))
    m = s.get("margins_mm", {"left": 20, "right": 20, "top": 15, "bottom": 15, "header": 10, "footer": 10})
    d.page.set_margins(**{k: U(v) for k, v in m.items()})
    # 수준: (글꼴, 크기, 굵게, 왼쪽pt, 내어쓰기pt, 위간격pt, 줄간격%, 정렬)
    L = {"title": ("HY헤드라인M", 20, False, 0, 0, 0, 130, "CENTER"), "□": ("HY헤드라인M", 15, False, 0, 20, 10, 150, "JUSTIFY"),
         "ㅇ": ("휴먼명조", 15, False, 6, 20, 5, 150, "JUSTIFY"), "-": ("휴먼명조", 15, False, 20, 13, 2, 145, "JUSTIFY"),
         "*": ("한양중고딕", 12, False, 30, 11, 0, 130, "JUSTIFY"), "※": ("한양중고딕", 12, False, 28, 14, 0, 130, "JUSTIFY"),
         "text": ("휴먼명조", 15, False, 0, 0, 2, 150, "JUSTIFY"), "th": ("맑은 고딕", 11, True, 0, 0, 0, 130, "CENTER"),
         "td": ("맑은 고딕", 11, False, 0, 0, 0, 130, "CENTER")}
    cache = {}
    def st(k):
        if k not in cache:
            font, size, bold, left, hang, prev, ls, al = L[k]
            cp = d.styles.ensure_run(font=font, size=size, bold=bold)
            pp = d.styles.ensure_paragraph_format(alignment=al, line_spacing=ls,
                 margins={"left": left*100, "intent": -hang*100, "prev": prev*100, "right": 0, "next": 0})
            cache[k] = (pp, cp)
        return cache[k]
    def para(k, text, brk=False):
        pp, cp = st(k)
        p = d.add_paragraph(text, para_pr_id_ref=pp, char_pr_id_ref=cp, inherit_style=False)
        if brk: p.page_break = True
        return p
    brk = False
    if s.get("title"): para("title", s["title"])
    for b in s.get("body", []):
        if b.get("pagebreak"): brk = True; continue
        if "table" in b:
            rows = b["table"]; nc = max(map(len, rows))
            avail = 59528 - U(m["left"]) - U(m["right"])
            pp, cp = st("td")
            t = d.add_table(len(rows), nc, width=avail - 600, para_pr_id_ref=pp, char_pr_id_ref=cp, treat_as_char=True, header_rows=1)
            for r, row in enumerate(rows):
                for c in range(nc):
                    k = "th" if r == 0 else "td"; cell = t.cell(r, c); cell.set_text(row[c] if c < len(row) else "")
                    for p in cell.paragraphs:
                        p.para_pr_id_ref = st(k)[0]
                        for run in p.runs: run.char_pr_id_ref = st(k)[1]
                if r == 0:
                    for c in range(nc): t.set_cell_shading(0, c, "#DFE6F2")
            if b.get("widths"): t.set_column_widths(b["widths"])
            for rg in b.get("merge", []): t.merge_cells(*rg)
        elif "image" in b:
            f = base / b["image"]; ext = f.suffix.lstrip(".").lower().replace("jpeg", "jpg")
            d.add_picture(f.read_bytes(), ext, width_mm=b.get("width_mm", 120), keep_aspect=True, alignment="CENTER")
        else:
            k = b.get("level", "text"); mark = "" if k in ("text", "title") else k + " "
            p = para(k, mark + b["text"], brk); brk = False
            if b.get("footnote"): d.notes.add_footnote(b["footnote"], paragraph=p)
    if s.get("header"): d.page.set_header(text=s["header"])
    if s.get("page_number", True): d.page.set_page_number(position="BOTTOM_CENTER", prefix="- ", suffix=" -")
    save(d, out)

def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    cmd, *a = a
    if cmd == "info": info(a[0])
    elif cmd == "text": print("\n".join(lines(open_(a[0]))))
    elif cmd == "replace":
        d = open_(a[0]); pairs = json.loads(Path(a[2]).read_text(encoding="utf-8")); miss = []
        for old, new_, *n in pairs:
            got = d.text.replace(old, new_, everywhere=True, limit=None)
            want = n[0] if n else 1
            print(f"{got}건: {old!r} → {new_!r}")
            if got != want: miss.append((old, want, got))
        if miss: sys.exit(f"건수 불일치(저장 안 함) (원문, 예상, 실제): {miss}")
        save(d, a[1], a[0])
    elif cmd == "cell":
        d = open_(a[0]); all_tables(d)[int(a[2])].set_cell_text(int(a[3]), int(a[4]), a[5], logical=True); save(d, a[1], a[0])
    elif cmd == "new": new(a[0], a[1])
    elif cmd == "convert":
        d = open_(a[0]); print("변환 누락 보고:", d.conversion_report); save(d, a[1], a[0])
    elif cmd == "check": check(a[0])
    elif cmd == "diff":
        print("\n".join(difflib.unified_diff(list(lines(open_(a[0]))), list(lines(open_(a[1]))), a[0], a[1], lineterm="", n=0)) or "글자 차이 없음(서식 차이는 비교하지 않음)")
    elif cmd == "render":
        subprocess.run(["node", str(Path(__file__).with_name("render.js")), a[0], a[1], a[2] if len(a) > 2 else "all"], check=True)
    else: sys.exit(__doc__)
if __name__ == "__main__": main()
