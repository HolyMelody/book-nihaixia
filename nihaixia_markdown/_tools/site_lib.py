# -*- coding: utf-8 -*-
"""倪海厦文库站点构建公共库：路径、解析、指标、分类、样式。

被 build_registry.py / build_books.py / build_index.py 复用。
"""
from __future__ import annotations
import html
import json
import re
from pathlib import Path

ROOT = Path(r"D:\Book\nihaixia")
MD_ROOT = ROOT / "nihaixia_markdown"
SITE = ROOT / "文库"
BOOKS = SITE / "books"
STATE = MD_ROOT / "_state.json"
REGISTRY = SITE / "_registry.json"

CJK = r"一-鿿㐀-䶿"
CJK_RE = re.compile(f"[{CJK}]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]{4,}")
PAGE_OLD_RE = re.compile(r"<!--\s*page\s+(\d+)\s*/\s*(\d+)\s*-->")
PAGE_NEW_RE = re.compile(r"<!--\s*PDF\s*第\s*(\d+)\s*页\s*-->")
LEADER_RE = re.compile(r"\.{4,}|…{2,}|-{3,}|·{3,}")
HEAD_NUM_RE = re.compile(r"^第\s*[一二三四五六七八九十百千零〇\d]+\s*[章节篇部卷回讲集]")
HEAD_PAREN_RE = re.compile(r"^[（(][一二三四五六七八九十百\d]+[）)]")
HEAD_DATE_RE = re.compile(r"^\d{4}\s*年\s*\d{1,2}\s*月(\s*\d{1,2}\s*日)?")
FM_RE = re.compile(r"^---\s*$")


# ─────────────────────────── 分类 ───────────────────────────

CATEGORIES = [
    ("renji", "人纪教程", "倪师讲解的人纪定本：黄帝内经、针灸、伤寒、金匮、神农本草经。"),
    ("tianji", "天纪系列", "天机道、人间道、地脉道——易经、风水、面相与天机推演。"),
    ("diji", "地纪游记", "地纪出发前后的自述、见闻与行路记录。"),
    ("classic", "原著经典", "课程所依傍的原始典籍：伤寒杂病论、金匮、本草经、内经、难经等。"),
    ("case", "临床医案与日志", "诊疗日志、临床合订本、内部案例、学员跟诊记录。"),
    ("essay", "文集与评论", "专题文章、事实评论、疾病专题、讲稿随笔与真言。"),
    ("formula", "方剂与药方集", "经方、汉唐处方、秘方验方、方剂讲解与配伍研究。"),
    ("reference", "中医参考书籍", "收录的其他医家著作、针灸奇穴、火神派、诊法与方药参考。"),
    ("transcript", "视频实录与文稿", "课程同步文稿与视频文字实录。"),
]
CAT_BY_ID = {c[0]: c for c in CATEGORIES}

# 与倪海厦 / 中医无关，剔除出文库、不进 OCR 队列的书目（按 rel_pdf 路径精确匹配，
# 路径分隔符正反斜杠均兼容）。新增无关书目录到这里即可。
EXCLUDED_REL = {
    "【14】倪海厦电子文档-2.74G/【04】倪海厦医案及推荐文档（179本）/【07】其他中医书籍/guan=yin功法.pdf",
    "【14】倪海厦电子文档-2.74G/【04】倪海厦医案及推荐文档（179本）/【07】其他中医书籍/《说通》当下解脱生死.pdf",
    "【14】倪海厦电子文档-2.74G/【04】倪海厦医案及推荐文档（179本）/【07】其他中医书籍/人脉就是钱脉，培养人脉的100个技巧.pdf",
    "【14】倪海厦电子文档-2.74G/【04】倪海厦医案及推荐文档（179本）/【07】其他中医书籍/全世界成功人士都在用的100个博弈智慧.pdf",
}


def is_excluded(rel_pdf: str) -> bool:
    if not rel_pdf:
        return False
    norm = rel_pdf.replace("\\", "/")
    return norm in EXCLUDED_REL


def categorize(rel: str, title: str) -> str:
    r = rel
    # 标题级强制归位：被目录路径误挂到「其他中医书籍」的倪本人短文 / 表单 / 处方案例
    TITLE_OVERRIDE = {
        "医案": "case",
        "腦瘤及肺癌處方": "formula",
        "高血压症状及药方": "essay",
        "生姜泻心汤": "formula",
        "十问问诊单": "essay",
        "六经归纳": "essay",
    }
    if title in TITLE_OVERRIDE:
        return TITLE_OVERRIDE[title]
    if "地纪" in r:
        return "diji"
    if any(k in title for k in ("天机道", "人间道", "地脉道")) or "天纪" in r:
        return "tianji"
    if "各课程用到的原著" in r:
        return "classic"
    # 其他中医书籍 / 更新资料目录下的一律归参考医籍（含他人主讲的实录、验方）
    if "其他中医书籍" in r or "更新资料" in r:
        return "reference"
    if "文字实录" in r or "同步文稿" in r or "实录" in title:
        return "transcript"
    if any(k in r for k in ("诊疗日志", "临床医案", "内部案例", "学员医案")) or "医案" in title or "医桉" in title:
        return "case"
    if any(k in title for k in ("药方", "配方", "秘方", "奇方", "方剂", "验方", "单方")):
        return "formula"
    if "处方" in title and ("奇穴" in title or "穴" in title or "针" in title):
        return "reference"
    if "处方" in title:
        return "formula"
    if any(k in title for k in ("思考中医",)):
        return "reference"
    if any(k in r for k in ("专题", "事实评论", "相关文集", "文集", "文章", "国学堂")):
        return "essay"
    return "renji"


# 核心读本识别（用于索引首页骨架）
CORE_RULES = [
    ("renji_neijing", "人纪 · 黄帝内经", ["黄帝内经"]),
    ("renji_zhenjiu", "人纪 · 针灸教程", ["针灸", "针炙"]),
    ("renji_shanghan", "人纪 · 伤寒论", ["伤寒论"]),
    ("renji_jinkui", "人纪 · 金匮要略", ["金匮"]),
    ("renji_bencao", "人纪 · 神农本草经", ["神农本草", "本草经"]),
    ("tianji_dao", "天纪 · 三道", ["天机道", "人间道", "地脉道"]),
]


def core_key(title: str) -> str | None:
    for key, _label, kws in CORE_RULES:
        if any(k in title for k in kws):
            return key
    return None


# 标题规范化：只做显示层清理，不改写正文、不发明新书名。
_AUTHOR_FIX = [
    ("倪海夏", "倪海厦"), ("倪海廈", "倪海厦"), ("倪師", "倪师"),
    ("医桉", "医案"),
]
_LEAD_TAG_RE = re.compile(r"^【[^】]*】")
_TRAIL_TAG_RE = re.compile(r"(?:\s*档|\[1\]|\+|\.电子书|_无注音|\.{2,}|…+)\s*$")

# 繁体→简体（显示层转换，不改写 MD 源文件）；OpenCC 纯 Python 延迟加载
_T2S_CC = None


def trad_to_simp(text: str) -> str:
    if not text:
        return text
    global _T2S_CC
    try:
        if _T2S_CC is None:
            from opencc import OpenCC
            _T2S_CC = OpenCC("t2s")
        return _T2S_CC.convert(text)
    except Exception:
        return text


def normalize_title(title: str) -> str:
    if not title:
        return title
    s = title.strip()
    for a, b in _AUTHOR_FIX:
        s = s.replace(a, b)
    # 去掉开头的来源标签，如【文】【视频同步文稿】
    prev = None
    while prev != s:
        prev = s
        s = _LEAD_TAG_RE.sub("", s).strip()
    # 合并重复空白
    s = re.sub(r"\s+", " ", s).strip()
    # 去掉尾部来源/截断标记，循环到稳定
    prev = None
    while prev != s:
        prev = s
        s = _TRAIL_TAG_RE.sub("", s).strip()
    return s


# ─────────────────────────── 解析 ───────────────────────────

def parse_front_matter(text: str) -> tuple[dict, str]:
    lines = text.splitlines()
    if lines and FM_RE.match(lines[0].strip()):
        for i in range(1, len(lines)):
            if FM_RE.match(lines[i].strip()):
                meta = {}
                for line in lines[1:i]:
                    m = re.match(r'^(\w+):\s*(.*)$', line)
                    if m:
                        v = m.group(2).strip()
                        if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
                            v = v[1:-1]
                        meta[m.group(1)] = v
                return meta, "\n".join(lines[i + 1:])
    return {}, text


def split_pages(body: str) -> list[tuple[int | None, list[str]]]:
    """按页码标记切页，返回 [(页码, 行列表)]。无标记时整书一页。"""
    pages: list[tuple[int | None, list[str]]] = []
    cur: list[str] = []
    pno: int | None = None
    for line in body.splitlines():
        m = PAGE_OLD_RE.search(line) or PAGE_NEW_RE.search(line)
        if m:
            pages.append((pno, cur))
            cur = []
            pno = int(m.group(1))
            continue
        cur.append(line)
    pages.append((pno, cur))
    return pages


def is_heading_line(s: str) -> str | None:
    """返回级别：h2 / h3，非标题返回 None。"""
    if HEAD_NUM_RE.match(s):
        return "h2"
    if HEAD_PAREN_RE.match(s) or HEAD_DATE_RE.match(s):
        return "h3"
    return None


def clean_line(s: str) -> str:
    s = s.strip()
    # 行首 OCR 装饰符号残留（¾ ①② 等）
    s = re.sub(r"^[¾½¼¬®©°·•▪◆■□○●☆★※§]+[\s　]*", "", s)
    # 目录点线：去掉前导点引线后若只剩标题则保留标题
    if LEADER_RE.search(s):
        s = re.sub(r"[.…·\s]+\d+\s*$", "", s)
        s = LEADER_RE.sub("", s).strip(" .…·")
    return s


RULE_RE = re.compile(r"^[-*_]{3,}$")
# 跨页装饰横幅/页脚口号：同行出现 ≥2 个固定装饰词缀即判为页眉页脚残片
_RUNNING_TOKENS = ("勤求古訓", "博采眾方", "群龙无首", "小桂枝", "校排")
# 连贯行文里独立成行的小节标题：短行、以古典篇目后缀收尾、句中无标点
TITLE_SUF_RE = re.compile(r"[一-鿿㐀-䶿]{2,17}(篇|方|汤|散|丸|膏|丹|序|论|道|证|脉|经|穴|章|节|集|案|说|解|卷|部|法|饮|煎)$")
BIAN_RE = re.compile(rf"^辨[{CJK}]+病[{CJK}]+(篇|法)$")
# 经典篇目：藏府经络先后病脉证第一 / 痉湿暍病脉证治法第二 …
PIANMU_RE = re.compile(rf"^[{CJK}]+(病脉证|病脉|脉证|病)[^第]*第[一二三四五六七八九十百零〇0-9]+$")
# 宽松目录线索：诊疗日志日期行 / 汉唐方号 / 中文序号小节（仅用于无标题的册）
DATE_LINE_RE = re.compile(
    r"^(?:\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日|\d{4}[/.]\d{1,2}[/.]\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})"
    r"(?:\s*[（(][^）)]{0,24}[)）])?$"
)
HT_NO_RE = re.compile(r"^(汉唐\s*\d{1,3}\s*号)")
ORD_RE = re.compile(r"^[一二三四五六七八九十]{1,3}\s*[、.．]\s*\S{1,14}$")
# 天纪听课笔记的讲次标题：《天纪》—天机道02 听课笔记
SKY_RE = re.compile(r"^《?天纪》?\s*[—\-－–]?\s*[^，。]{0,14}听课笔记")
TITLE_PUNCT = set("。！？，,；:、!?；")

# 免责声明 / 手打校正名单 / 出版版权页 / 新闻署名等应剔除的噪声行
NOISE_RE = re.compile(
    r"24\s*小时内删除|网络测试|商业行为|法律问题|购买原版|不收取任何费用|"
    r"无偿的自发行为|善心人士|爱好者敬校|敬校庚寅|手打|校狀態|校正人員|"
    r"校人员|统筹排版|统稿排版|校正發起|校正发起|完成英年早肥|文字录入|"
    r"一校二校|三校定稿|guyizhou|一舟书库|zhongyimingjia|下载地址：http|"
    r"内部学习交流|自觉销毁|仅供学习研究|訪客公告|登入回首頁|馬上註冊|"
    r"遺失密碼|主選單|本站聲明|本站純為推廣|"
    r"天行健君子以自強不息|(倪海[厦廈]\s*){3,}|(人間道|天紀|地脈道|天機道){2,}|"
    r"ISBN|CIP\s*数据核字|图书在版编目|版本图书馆|人民军医出版社|"
    r"主编\.\s*—|策划编辑|文字编辑|责任编辑|责任审读|出版人|出版发行|"
    r"经销：|通信地址|质量反馈电话|邮购电话|开本：|印张：|版、印次|印数：|"
    r"版权所有|侵权必究|翻版必究|负责调换|封面设计|版式设计|责任校对|排版设计|"
    r"印刷：|装订：|定价：|字数：|页数：|开本大|地址：|旺旺|智慧知识产权|"
    r"更新日期[:：]|记者.{0,14}(报导|报道)|"
    r"民间中医爱好者|校勘序|校排|V\d+-\d{6,}|庚寅年|辛卯年|敬校"
)
# 页脚式页码：第 N 页共 M 页（常与书店/教材系列署名粘连在同一行）
FOOTER_RE = re.compile(r"第\s*\d{1,4}\s*页\s*[，,、]?\s*共\s*\d{1,4}\s*页")
# 页脚旁固定署名 / 口号 / 印刷批次
FOOTER_MARK_RE = re.compile(
    r"守候诚实国学书店|内部中医教材系列|精进学习为往圣继绝学|"
    r"上以疗君亲之疾[，,]?\s*下以救贫贱之厄[，,]?\s*中以保身长全[。.]?|"
    r"\d{4}\s*元宵完工"
)
# 正文里粘连的网页链接（按子串剥离，不整段删除）
URL_RE = re.compile(
    r"https?://[^\s，。；、）)】」』\"'<>]+"
    r"|www\.[^\s，。；、）)】」』\"'<>]+"
    r"|http：//[^\s，。；、）)】」』\"'<>]+"
)
TERMINAL_RE = re.compile(r"[。！？!?；;”）)」』…:：]\s*$")
GLUED_DIGITS_RE = re.compile(r"([。！？!?”）)」』])\s*\d{3,}\s*$")
SINGLE_CJK_RE = re.compile(rf"^[{CJK}]$")
# 转 PDF 工具水印：整段或被双栏 OCR 打散成碎片，均按固定子串剥离
WATERMARK_RE = re.compile(
    r"WORD\s*批量转\s*PDF\s*工具-?未注册注册码购买"
    r"|批量转\s*PDF\s*工具"
    r"|WORD\s*[-–—]\s*\(\s*\)"
    r"|QQ\s*：?\s*3049816538"
    r"|3049816538"
    r"|注册后本文字和以下内容消?失?\)?"
    r"|点击我获得好?[运脉]?象?"
    r"|未注册注册码购买"
)


def body_blocks(body: str, loose: int = 0) -> tuple[list[dict], list[dict]]:
    """把正文解析为块序列。

    返回 (blocks, toc)；block: {kind: h2|h3|p|quote|marker, text/lines, anchor}
    toc: {level, text, anchor}

    loose=0 只用强标题判定；1 额外认可日期 / 方号 / 序号行；2 再放开「无标点短题行」。
    无标题的书会自动走 body_blocks_auto 的宽松档，避免目录全空。
    """
    blocks: list[dict] = []
    toc: list[dict] = []
    seen_titles: set[str] = set()
    anchor_n = 0
    pages = split_pages(body)

    # 第一遍：统计短行频次，识别跨页重复出现的页眉 / 标语
    short_freq: dict[str, int] = {}
    for _pno, lines in pages:
        for raw in lines:
            s = clean_line(raw.strip())
            if s and len(CJK_RE.findall(s)) <= 18 and len(s) <= 24:
                short_freq[s] = short_freq.get(s, 0) + 1

    def is_running_header(s: str) -> bool:
        return short_freq.get(s, 0) >= 4

    para: list[str] = []
    pending_cross = False  # 上一页段落未收尾，跨页续句
    footer_break = False  # 上一行被页脚页码截断，下一行须接回同段
    frag_buf: list[str] = []  # 封面竖排人名残段簇
    cur_pno: int | None = None

    def flush_para() -> None:
        if para:
            blocks.append({"kind": "p", "text": "".join(para)})
        para.clear()

    def resolve_frag() -> None:
        # 不足 4 连的短行簇按普通段落保留；4 连以上视为封面竖排残段整簇丢弃
        if len(frag_buf) < 4:
            for f in frag_buf:
                blocks.append({"kind": "p", "text": f})
        frag_buf.clear()

    FRAG_PUNCT = set("。！？，,；:、（）()「」『』《》/・.．-")

    def is_frag(x: str) -> bool:
        if not x or any(c in FRAG_PUNCT for c in x):
            return False
        if re.search(r"[0-9A-Za-z]", x):
            return False
        cjk = len(CJK_RE.findall(x))
        return 1 <= cjk <= 5 and cjk == len(x)

    def add_heading(lvl: str, text: str) -> None:
        nonlocal anchor_n
        flush_para()
        pending_cross = False
        anchor_n += 1
        anchor = f"sec-{anchor_n}"
        blocks.append({"kind": lvl, "text": text, "anchor": anchor})
        key = re.sub(r"[\s\W_]+", "", text)
        if key not in seen_titles:
            seen_titles.add(key)
            toc.append({"level": lvl, "text": text, "anchor": anchor})

    for pno, lines in pages:
        cur_pno = pno
        if pno is not None:
            # 上一段未收尾则视为跨页续句，保留段落、跳过页码标记；否则落一个页标
            if para and TERMINAL_RE.match(para[-1]) is None:
                pending_cross = True
            else:
                flush_para()
                resolve_frag()
                blocks.append({"kind": "marker", "text": f"第 {pno} 页"})
        for raw in lines:
            s = raw.strip()
            if not s or s.startswith("<!--"):
                continue
            if RULE_RE.match(s):
                continue
            # 目录点引线 dump（标题已由启发式目录生成），在清洗前按原始行判定；
            # 同时清掉挂在它前面的孤立目录标签残段
            if LEADER_RE.search(s):
                flush_para()
                resolve_frag()
                continue
            text = clean_line(s)
            # 剥离转 PDF 工具水印（可能粘在署名行尾）
            text = WATERMARK_RE.sub("", text)
            # 剥离正文粘连的网页链接
            text = URL_RE.sub("", text).strip(" 　,，.。、")
            # 下页「目录」二字粘在上段句末
            if len(text) > 16 and text.endswith(("目录", "目錄")):
                text = text[:-2].rstrip(" 　，,、")
            # 剥离页脚式页码与旁边的书店/口号署名；被打断的半句要接回下一行
            if FOOTER_RE.search(text) or FOOTER_MARK_RE.search(text):
                text = FOOTER_MARK_RE.sub("", text)
                text = FOOTER_RE.sub("", text).strip(" 　,，。、")
                footer_break = True
                if not text:
                    continue
            if not text:
                continue
            # 免责声明 / 手打名单 / 版权页 / 新闻署名
            if NOISE_RE.search(text):
                continue
            # 跨页装饰页眉页脚口号残片
            if sum(tok in text for tok in _RUNNING_TOKENS) >= 2:
                continue
            # 纯拉丁 / 符号残行（OCR 工具残留、空括号碎片），无汉字即丢弃；日期行除外
            if (len(CJK_RE.findall(text)) == 0 and not DATE_LINE_RE.match(text)
                    and len(re.sub(r"[\s\-–—()（）！!？?.,、:：；;·/\\#_\[\]\"'<>*]", "", text)) <= 10):
                continue
            # 竖排封面单字残行
            if SINGLE_CJK_RE.match(text):
                continue
            # 封面（前两页）竖排人名残段簇，缓存待整簇判定
            early_page = cur_pno is None or cur_pno <= 2
            if early_page and is_frag(text):
                frag_buf.append(text)
                continue
            resolve_frag()
            # 重复页眉 / 标语
            if is_running_header(text):
                continue
            # 引号块
            if s.startswith(">"):
                flush_para()
                pending_cross = False
                if blocks and blocks[-1]["kind"] == "quote":
                    blocks[-1].setdefault("lines", [blocks[-1]["text"]]).append(text)
                else:
                    blocks.append({"kind": "quote", "text": text, "lines": [text]})
                continue
            # markdown 标题
            m = re.match(r"^(#{1,4})\s+(.*)$", s)
            if m:
                level = len(m.group(1))
                if level == 1:
                    continue
                add_heading("h2" if level <= 2 else "h3", clean_line(m.group(2)))
                continue
            hl = is_heading_line(s)
            if not hl and PIANMU_RE.match(s) and not any(c in TITLE_PUNCT for c in s):
                hl = "h2"
            if not hl and (TITLE_SUF_RE.match(s) or BIAN_RE.match(s)) and not any(c in TITLE_PUNCT for c in s):
                cjk_n = len(CJK_RE.findall(s))
                if cjk_n >= max(2, len(s) // 2):
                    hl = "h3"
            if hl and len(text) <= 24:
                add_heading(hl, text)
                continue
            # 无标题的册：用日期 / 方号 / 序号行兜底建目录
            if loose:
                if DATE_LINE_RE.match(text):
                    add_heading("h3", text)
                    continue
                mht = HT_NO_RE.match(text)
                if mht:
                    add_heading("h3", re.sub(r"\s+", "", mht.group(1)))
                    continue
                if len(text) <= 24 and ORD_RE.match(text) and not any(c in TITLE_PUNCT for c in text):
                    add_heading("h3", text)
                    continue
                if SKY_RE.match(text):
                    add_heading("h3", text)
                    continue
            # 剔除标点后粘连的 OCR 页码数字
            text = GLUED_DIGITS_RE.sub(r"\1", text)
            # 正文里重复出现的章节名（原书每章首页重复报题）不再作为正文
            if re.sub(r"[\s\W_]+", "", text) in seen_titles:
                continue
            # 仅跨页断句 / 页脚截断才合并；同一页内每行保持独立段落
            if (pending_cross or footer_break) and para:
                para.append(text)
            else:
                flush_para()
                para.append(text)
            pending_cross = False
            footer_break = False
    flush_para()
    resolve_frag()
    return blocks, toc


def body_blocks_auto(body: str) -> tuple[list[dict], list[dict]]:
    """强标题 → 日期/方号兜底 → 原书引线目录反解，逐级补齐目录。"""
    blocks, toc = body_blocks(body)
    if len(toc) >= 6:
        return blocks, toc
    if not toc:
        blocks, toc = body_blocks(body, loose=1)
        if len(toc) >= 6:
            return blocks, toc
    return blocks, harvest_dump_toc(body, blocks, toc)


# ── 原书自带目录（引线 dump）反解 ──────────────────────────────
LEADER_RUN_RE = re.compile(r"[.．·…]{4,}")
DUMP_TAIL_RE = re.compile(r"^(?:[\s.．·…]*\d{1,4}(?:\s*\d{1,4})?)?$")


def _ok_title(head: str) -> bool:
    head = head.strip(" 　.．·…|")
    if not head or len(CJK_RE.findall(head)) < 2 or len(head) > 40:
        return False
    if NOISE_RE.search(head):
        return False
    core = re.sub(r"^[一二三四五六七八九十百]{1,3}[、.．]\s*", "", head)
    if re.search(r"[，。；！？：]", core) or len(CJK_RE.findall(core)) > 22:
        return False
    return True


def _dump_titles(s: str) -> list[str]:
    """一行里可能并排两栏多个条目，逐个引线段取出标题。"""
    s = s.strip()
    runs = list(LEADER_RUN_RE.finditer(s))
    if not runs:
        return []
    out: list[str] = []
    start = 0
    for m in runs:
        head = s[start:m.start()]
        start = m.end()
        # 去掉紧贴标题的页码（双栏 dump 常把页码糊在下一标题前）
        head = re.sub(r"^\s*\d{1,5}\s*", "", head.strip(" 　.．·…|")).strip()
        head = re.sub(r"\s+\d{1,5}$", "", head).strip()
        if _ok_title(head):
            out.append(head)
    return out


def _dump_title(s: str) -> str | None:
    """从「一、丹砂·········12」这类引线行里取出标题（单条）。"""
    s = s.strip()
    m = LEADER_RUN_RE.search(s)
    if not m:
        return None
    head = s[: m.start()].strip(" 　.．·…|")
    tail = s[m.end():].strip(" 　.．·…|")
    if not _ok_title(head):
        return None
    # 尾部必须像页码/时间码，否则可能是被截断的正文
    if tail and not (DUMP_TAIL_RE.match(tail) or re.match(r"^[（(]?\d{1,4}[-:：]\d{2}[:：]\d{2}", tail)):
        if len(tail) > 6:
            return None
    return head


def harvest_dump_toc(body: str, blocks: list[dict], toc: list[dict]) -> list[dict]:
    """把书里原有的「标题……页码」目录页反解成可点目录，并回挂正文锚点。

    只在引线行成簇处采信（真目录页通常是连续几十行），避免把双栏正文里的
    偶然引线误当目录；单行内压着几十条的高度压缩目录则整体采信。
    """
    raw_lines = body.splitlines()
    marks: list[tuple[int, list[str]]] = []
    for i, raw in enumerate(raw_lines):
        ts = _dump_titles(raw.strip())
        if ts:
            marks.append((i, ts))
    if not marks:
        return toc

    # 按行号聚簇：间隔 ≤3 行视为同一段目录
    clusters: list[list[tuple[int, list[str]]]] = []
    cur = [marks[0]]
    for prev, item in zip(marks, marks[1:]):
        if item[0] - prev[0] <= 3:
            cur.append(item)
        else:
            clusters.append(cur)
            cur = [item]
    clusters.append(cur)
    kept = [c for c in clusters if len(c) >= 6 or sum(len(ts) for _, ts in c) >= 20]
    if not kept:
        return toc
    # 优先取「靠前」的目录区（跨页会断成几簇，合并看待），否则退而取最大簇
    total = max(1, len(raw_lines))
    front = [c for c in kept if c[0][0] < total * 0.3]
    kept = front if sum(len(ts) for c in front for _, ts in c) >= 12 else [
        max(kept, key=lambda c: sum(len(ts) for _, ts in c))]

    entries: list[str] = []
    seen: set[str] = set()
    for c in kept:
        for _, ts in c:
            for t in ts:
                key = re.sub(r"[\s\W_]+", "", t)
                if key in seen or key in {"目录", "目錄", "目次"}:
                    continue
                seen.add(key)
                entries.append(t)
    if len(entries) < 6:
        return toc

    def norm(x: str) -> str:
        return re.sub(r"[\s\W_]+", "", trad_to_simp(x))

    idx = [(norm(b.get("text", "")), i) for i, b in enumerate(blocks) if b["kind"] in ("p", "h2", "h3")]
    anchor_n = max((int(b["anchor"].split("-")[1]) for b in blocks if b.get("anchor")), default=0)
    out: list[dict] = []
    for t in entries:
        nt = norm(t)
        level = "h2"
        if re.match(r"^[一二三四五六七八九十百]{1,3}[、.．]", t):
            level = "h3"
        hit = next((i for nt_, i in idx if nt_ and nt_.startswith(nt)), None)
        if hit is None:
            hit = next((i for nt_, i in idx if nt_ and nt in nt_[:60]), None)
        anchor = None
        if hit is not None:
            b = blocks[hit]
            if b.get("anchor"):
                anchor = b["anchor"]
            elif b["kind"] == "p":
                anchor_n += 1
                anchor = f"sec-{anchor_n}"
                # 整块就是标题才升级成小节；行中粘连正文的只挂锚点，不动段落
                if len(b["text"]) <= 90 and norm(b["text"]) == nt:
                    blocks[hit] = {"kind": level, "text": t, "anchor": anchor}
                else:
                    b["anchor"] = anchor
        out.append({"level": level, "text": t, "anchor": anchor})
    linked = [t for t in out if t["anchor"]]
    if len(linked) < 4:
        return toc  # 基本挂不上正文，等于死目录，退回原判定
    if len(linked) < len(out) * 0.5:
        out = linked  # 只留能跳的条目，避免一屏死链
    # 下页小节标题粘在上一段段末（「…艾草味隔盐灸」），按已知标题剥离
    for b in blocks:
        if b["kind"] != "p":
            continue
        for t in out:
            tt = t["text"]
            if len(b["text"]) > len(tt) + 6 and b["text"].endswith(tt):
                b["text"] = b["text"][: -len(tt)].rstrip(" 　，,、")
                break
    return out


# ─────────────────────────── 指标 ───────────────────────────

LATIN_RE = re.compile(r"[A-Za-z]")


def _strip_noise(text: str) -> str:
    """去掉 YAML 头、HTML 注释、引用元信息行，再统计正文指标。"""
    fm, body = parse_front_matter(text)
    out = []
    for l in body.splitlines():
        s = l.strip()
        if not s or s.startswith("<!--") or s.startswith(">"):
            continue
        out.append(l)
    return "\n".join(out)


def metrics(text: str, pages: int, ocr: bool = False) -> dict:
    text = _strip_noise(text)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    cjk = len(CJK_RE.findall(text))
    latin_lines = 0
    for l in lines:
        c = len(CJK_RE.findall(l))
        w = len(LATIN_RE.findall(l))
        # 整行被拉丁字母占据：拉丁字母数多于汉字，且行长 > 8
        if w > c and len(l) > 8:
            latin_lines += 1
    space_split = len(re.findall(rf"[{CJK}]\s+[{CJK}]", text))
    line_n = len(lines)
    latin_ratio = latin_lines / line_n if line_n else 0.0
    density = cjk / pages if pages else 0.0
    # 文字层提取的书混有英文药名/缩写，拉丁行占比偏高不算坏；只有 OCR 册才按乱码判 bad
    latin_bad = latin_ratio >= 0.15 if ocr else latin_ratio >= 0.30
    if density < 100 or latin_bad:
        verdict = "bad"
    elif density < 200 or latin_ratio >= 0.05:
        verdict = "warn"
    else:
        verdict = "ok"
    return {
        "cjk": cjk, "lines": line_n, "latin_lines": latin_lines,
        "latin_ratio": round(latin_ratio, 3), "space_split": space_split,
        "density": round(density, 1), "verdict": verdict,
    }


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def inline(s: str) -> str:
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return s
