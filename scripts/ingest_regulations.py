"""Parse the regulation PDFs into articles, align AR/EN by article number, build the search index.

Usage: .venv\\Scripts\\python scripts\\ingest_regulations.py
Outputs: data/regulations/articles.json, data/index/{chunks.json, embeddings.npy}
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

import fitz  # noqa: E402

from app.config import path  # noqa: E402
from app.pipeline.normalize import light_normalize, normalize_ar  # noqa: E402

EN_ORD = {w: i for i, w in enumerate(
    "One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen Sixteen "
    "Seventeen Eighteen Nineteen Twenty".split(), start=1)}
EN_ORD.update({f"Twenty-{w}": 20 + i for w, i in list(EN_ORD.items())[:9]})
EN_ORD["Thirty"] = 30

# Arabic ordinals (normalized form: alef/taa marbuta folded)
_AR_UNITS = ["الاولي", "الثانيه", "الثالثه", "الرابعه", "الخامسه", "السادسه", "السابعه", "الثامنه", "التاسعه", "العاشره"]
AR_ORD = {w: i for i, w in enumerate(_AR_UNITS, start=1)}
AR_ORD.update({"الحاديه عشره": 11, "الثانيه عشره": 12, "الثالثه عشره": 13, "الرابعه عشره": 14, "الخامسه عشره": 15,
               "السادسه عشره": 16, "السابعه عشره": 17, "الثامنه عشره": 18, "التاسعه عشره": 19, "العشرون": 20,
               "الثلاثون": 30})
for i, w in enumerate(["الحاديه", *_AR_UNITS[1:9]], start=1):
    AR_ORD[f"{w} والعشرون"] = 20 + i

EN_HEAD = re.compile(r"^Article\s+(?:\((\d+)\)|([A-Za-z\-]+))\s*:\s*(.+)$")
AR_HEAD = re.compile(r"^المادة\s+(?:\(?(\d+)\)?|([؀-ۿ ]+?))\s*[:：]\s*(.*)$")


def page_lines(pdf: Path) -> list[tuple[int, str]]:
    """(page_no, line) in reading order; running headers/footers and section covers removed."""
    doc = fitz.open(pdf)
    out = []
    for pno in range(doc.page_count):
        page = doc[pno]
        h = page.rect.height
        blocks = [b for b in page.get_text("blocks", sort=False) if b[6] == 0]
        blocks.sort(key=lambda b: (round(b[1]), b[0]))
        for b in blocks:
            if b[1] < 0.075 * h or b[1] > 0.95 * h:  # running header / page number
                continue
            for line in b[4].splitlines():
                line = light_normalize(line.replace("\t", " ").replace("‌", ""))
                if line:
                    out.append((pno + 1, line))
    return out


def parse(lines: list[tuple[int, str]], lang: str) -> dict[int, dict]:
    head_re = EN_HEAD if lang == "en" else AR_HEAD
    arts: dict[int, dict] = {}
    cur: dict | None = None
    started = False
    for pno, line in lines:
        if pno <= 3 and lang == "en":  # cover + table of contents
            continue
        if re.match(r"^(Section|الباب|الفصل)\b", line):
            continue
        m = head_re.match(line)
        num = None
        if m:
            if m.group(1):
                num = int(m.group(1))
            else:
                key = m.group(2).strip()
                num = EN_ORD.get(key) if lang == "en" else AR_ORD.get(normalize_ar(key))
        if num and num not in arts:
            cur = {"number": num, "title": m.group(3).strip(), "page": pno, "lines": []}
            arts[num] = cur
            started = True
            continue
        if not started and (line.startswith("First:") or line.startswith("أولاً") or line.startswith("أولا")):
            # Article One's heading is not in the text layer of the EN PDF
            cur = {"number": 1, "title": "Definitions" if lang == "en" else "التعريفات", "page": pno, "lines": []}
            arts[1] = cur
            started = True
        if cur is not None:
            cur["lines"].append(line)
    for a in arts.values():
        a["text"] = _join(a.pop("lines"))
    return arts


def _join(lines: list[str]) -> str:
    """Re-flow wrapped lines; keep list items (1. / a. / أ-) on their own line."""
    out: list[str] = []
    item = re.compile(r"^(\d+\.|[a-z]\.|[أ-ي][-–)]|\(\w+\)|First:|Second:|Third:|أولا|ثانيا|ثالثا)")
    for ln in lines:
        if out and not item.match(ln):
            out[-1] = out[-1] + " " + ln
        else:
            out.append(ln)
    return "\n".join(out)


def chunk_article(text: str, max_chars: int = 900) -> list[str]:
    chunks, buf = [], ""
    for para in text.split("\n"):
        if len(buf) + len(para) > max_chars and buf:
            chunks.append(buf.strip())
            buf = ""
        buf += para + "\n"
    if buf.strip():
        chunks.append(buf.strip())
    return chunks


def main() -> int:
    reg = path("regulations_dir")
    en_pdf, ar_pdf = reg / "prpr_en.pdf", reg / "prpr_ar.pdf"
    if not en_pdf.exists():
        print(f"Missing {en_pdf}. Download it manually (see README).")
        return 1
    en = parse(page_lines(en_pdf), "en")
    ar = parse(page_lines(ar_pdf), "ar") if ar_pdf.exists() else {}
    if not ar:
        print("WARNING: Arabic PDF missing or unparsed; building EN-only index for now.")
    print(f"EN articles: {len(en)}  {sorted(en)}")
    print(f"AR articles: {len(ar)}  {sorted(ar)}")

    articles = []
    for n in sorted(set(en) | set(ar)):
        e, a = en.get(n, {}), ar.get(n, {})
        articles.append({
            "id": f"art_{n}", "number": n,
            "title_en": e.get("title", ""), "text_en": e.get("text", ""), "page_en": e.get("page"),
            "title_ar": a.get("title", ""), "text_ar": a.get("text", ""), "page_ar": a.get("page"),
        })
    out = path("articles_json")
    out.write_text(json.dumps(articles, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Saved {out}")

    from app.retrieval.index import build_index
    n_chunks = build_index(articles)
    print(f"Index built: {n_chunks} chunks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
