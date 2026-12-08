# -*- coding: utf-8 -*-
import json, os, re
import fitz  # pymupdf
BASE = r"D:\Book\nihaixia"
MD = os.path.join(BASE, "nihaixia_markdown")
st = json.load(open(os.path.join(MD, "_state.json"), encoding="utf-8"))
todo = [i for i in st if str(i.get("status","")) in ("pending","missing","incomplete")]
todo.sort(key=lambda i: i.get("pages") or 0)
print(f"待识别 {len(todo)} 册\n")
for i in todo:
    rel = i.get("rel","")
    src = os.path.join(BASE, rel)
    pages = i.get("pages")
    if not os.path.exists(src):
        print(f"[缺文件] {os.path.basename(rel)}"); continue
    try:
        doc = fitz.open(src)
        n = doc.page_count
        # 抽前 12 页与中间 3 页采样文字层
        sample = list(range(min(12, n))) + ([n//2] if n > 24 else [])
        chars = 0; imgpages = 0
        for p in sample:
            t = doc[p].get_text()
            cjk = len(re.findall(r"[一-鿿]", t))
            chars += cjk
            if cjk < 5: imgpages += 1
        tag = "文字层" if chars > 40 else ("弱/扫描" if chars > 0 else "纯扫描")
        print(f"[{str(i.get('status')):10}] {pages:5}p | 采样汉字 {chars:5} | {tag} | {os.path.basename(rel)}")
        doc.close()
    except Exception as e:
        print(f"[读取失败] {os.path.basename(rel)}: {e}")
