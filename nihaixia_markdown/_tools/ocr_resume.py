# -*- coding: utf-8 -*-
"""按 ocr-lowload 技能流水线续跑 _state.json 中待识别的扫描 PDF。

- 单个 PDF 一次技能进程，输出 Markdown 落到现有 MD 镜像树（与旧脚本同布局）。
- 档位 chill（1 并发）：本机已有另一个 OCR 实例在跑，双实例靠闸门共享占用。
- 断点续跑：技能侧缓存命中已识别页；本脚本按 md 内的「提前停止 / 未处理」标记判定状态。
- 整体墙钟上限默认 50 分钟，到点留待下一轮续跑。

用法：
  python ocr_resume.py                 # 续跑全部 pending
  python ocr_resume.py --max-minutes 30
  python ocr_resume.py --dry-list      # 只列待跑清单
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(r"D:\Book\nihaixia")
OUT = Path(r"D:\Book\nihaixia\nihaixia_markdown")
STATE = OUT / "_state.json"
LOG = OUT / "_ocr_resume.log"
SKILL = Path(r"C:\Users\xyh\DoubaoWork\skills\ocr-lowload\scripts\ocr_lowload.py")
PY = r"C:\Users\xyh\AppData\Local\Programs\Python\Python313\python.exe"

CJK_RE = re.compile(r"[一-鿿㐀-䶿]")
ABORT_RE = re.compile(r"本次提前停止|本次未处理|中途停止或超时")

# A 档白名单（倪海厦本人讲稿/医案，basename 子串匹配）。B/C 档与重复册不跑、不删。
A_WHITELIST = [
    "医案第一册B5", "医案第二册B5", "医案第三册B5", "医案第四册B5",
    "扶阳讲义", "汉唐中医方剂讲解.pdf", "汉唐处方临床案例", "汉唐中医倪海厦合集",
]


def log(msg: str) -> None:
    line = time.strftime("[%H:%M:%S] ") + str(msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def md_path(rel: str) -> Path:
    return OUT / (os.path.splitext(rel)[0] + ".md")


def cjk_count(text: str) -> int:
    return len(CJK_RE.findall(text))


def classify_md(p: Path) -> tuple[str, dict]:
    """返回 (状态, 指标)。状态：done_ocr / incomplete / bad / missing。"""
    if not p.exists():
        return "missing", {"cjk": 0, "abort": True}
    text = p.read_text(encoding="utf-8", errors="ignore")
    cjk = cjk_count(text)
    abort = bool(ABORT_RE.search(text))
    if abort:
        return "incomplete", {"cjk": cjk, "abort": True}
    if cjk < 30:
        return "bad", {"cjk": cjk, "abort": False}
    return "done_ocr", {"cjk": cjk, "abort": False}


def kill_tree(pid: int) -> None:
    """强杀进程及其全部子孙（含 multiprocessing.spawn 孤儿）。"""
    try:
        p = psutil.Process(pid)
        for c in p.children(recursive=True):
            try:
                c.kill()
            except psutil.Error:
                pass
        try:
            p.kill()
        except psutil.Error:
            pass
    except psutil.Error:
        pass


def reap_stale_orphans() -> int:
    """清理上一轮残留、父进程已死的 spawn 孤儿子进程。"""
    killed = 0
    for p in psutil.process_iter(["pid", "ppid", "cmdline"]):
        try:
            cl = " ".join(p.cmdline() or [])
            if "spawn_main" not in cl:
                continue
            try:
                psutil.Process(p.ppid()).name()
            except psutil.NoSuchProcess:
                p.kill()
                killed += 1
        except psutil.Error:
            pass
    return killed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-minutes", type=float, default=50)
    ap.add_argument("--profile", default="chill")
    ap.add_argument("--dry-list", action="store_true")
    ap.add_argument("--only", help="只跑文件名包含该子串的一项")
    args = ap.parse_args()

    state = json.loads(STATE.read_text(encoding="utf-8"))
    def in_whitelist(x: dict) -> bool:
        base = os.path.basename(x["rel"])
        return any(w in base for w in A_WHITELIST)
    todo = [x for x in state if str(x["status"]) in ("pending", "incomplete", "missing") and in_whitelist(x)]
    if args.only:
        todo = [x for x in todo if args.only in x["rel"]]
    # 页数少的先跑，快速清掉长尾；大书留后面多轮续
    todo.sort(key=lambda x: x.get("pages") or 0)

    log(f"待跑 {len(todo)} 份；整体上限 {args.max_minutes} 分钟；档位 {args.profile}")
    for x in todo:
        log(f"  · {x.get('pages')} 页  {x['rel']}")

    if args.dry_list:
        return

    stale = reap_stale_orphans()
    if stale:
        log(f"启动清理残留孤儿进程 {stale} 个")

    t0 = time.time()
    done = fix = fail = 0
    for i, item in enumerate(todo, 1):
        elapsed = (time.time() - t0) / 60
        if elapsed > args.max_minutes:
            log(f"⏹ 已达整体上限 {args.max_minutes:.0f} 分钟，剩余 {len(todo) - i + 1} 份下轮续跑。")
            break

        src = Path(item["src"])
        out = md_path(item["rel"])
        if not src.exists():
            item["status"] = "error_ocr: 源文件缺失"
            fail += 1
            log(f"[{i}/{len(todo)}] 源文件缺失，跳过：{item['rel']}")
            STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
            continue

        # 已存在且完整 → 直接补记状态
        existing, met = classify_md(out)
        if existing == "done_ocr":
            item["status"] = "done_ocr"
            item["cjk"] = met["cjk"]
            done += 1
            log(f"[{i}/{len(todo)}] 已有完整 md，补记完成：{out.name}（{met['cjk']} 汉字）")
            STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
            continue

        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = [PY, "-X", "utf8", str(SKILL), str(src), str(out),
               "--profile", args.profile, "--no-auto"]
        log("")
        log("=" * 60)
        log(f"[{i}/{len(todo)}] {item['rel']}（{item.get('pages')} 页）")
        log("=" * 60)
        # 用文件重定向替代管道：worker 主进程崩溃时，残留 spawn 子进程不再
        # 占住 stdout 管道导致 wrapper 永久阻塞；进程树回收交给 kill_tree。
        logdir = OUT / "_ocr_logs"
        logdir.mkdir(exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9_-]+", "_", item["rel"])[:80]
        logpath = logdir / (safe + ".log")
        proc = None
        logf = None
        try:
            logf = open(logpath, "w", encoding="utf-8", errors="ignore")
            proc = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT)
            try:
                proc.wait(timeout=1500)
            except subprocess.TimeoutExpired:
                kill_tree(proc.pid)
                try:
                    proc.wait(timeout=10)
                except psutil.Error:
                    pass
                log("  ✗ 单文件超时（25 分钟），标记 incomplete 待续跑")
                item["status"] = "incomplete"
                fail += 1
                STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
                continue
            kill_tree(proc.pid)
            tail = logpath.read_text(encoding="utf-8", errors="ignore").strip().splitlines()[-6:]
            for t in tail:
                log("  " + t)
            if proc.returncode != 0:
                log(f"  STDERR: 技能进程返回码 {proc.returncode}（详见 {logpath.name}）")
        except Exception as e:
            if proc is not None:
                kill_tree(proc.pid)
            item["status"] = "error_ocr: " + f"{type(e).__name__}: {e}"
            fail += 1
            log(f"  ✗ 异常：{item['status']}")
            STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
            continue
        finally:
            if logf is not None:
                logf.close()

        verdict, met = classify_md(out)
        item["status"] = verdict
        item["cjk"] = met["cjk"]
        if verdict == "done_ocr":
            done += 1
            log(f"  ✓ 完成：{met['cjk']} 汉字")
        elif verdict == "incomplete":
            fix += 1
            log("  ◐ 未跑完（有提前停止标记），下轮续跑可补页")
        else:
            fail += 1
            log(f"  ✗ 质量可疑：仅 {met['cjk']} 汉字")
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")

    summary = {
        "finished": done, "incomplete": fix, "failed": fail,
        "elapsed_min": round((time.time() - t0) / 60, 1),
        "pending_left": sum(1 for x in state if not str(x["status"]).startswith("done")),
    }
    (OUT / "_ocr_resume_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"本轮结束：{summary}")


if __name__ == "__main__":
    main()
