# -*- coding: utf-8 -*-
"""nihaixia 过夜看守：机器出现空闲窗口后自动续跑 A 档 OCR，脱离会话常驻。

骨架复用技能 watch_and_batch.py 的「等空闲 → 跑一轮 → 复查 → 再等空闲」循环：
  - 空闲门槛：无其他 ocr_lowload 主进程 + 整机占用 <45% + CPU 温度 <80℃（温度取不到则降级不拦）
  - 每轮调用本项目 ocr_resume.py（自带 A 档白名单、断点缓存、单轮 55 分钟封顶）
  - 完成判定：_state.json 白名单内 8 册状态全部 done 开头
  - 硬截止：启动后 8 小时，到点退出留待下次；锁文件防双开
  - 心跳每 5 分钟一条；所有异常写日志后继续，不因单次错误退出
"""
import json
import os
import subprocess
import sys
import time
import traceback

import psutil

ROOT = r"D:\Book\nihaixia"
OUT = os.path.join(ROOT, "nihaixia_markdown")
STATE = os.path.join(OUT, "_state.json")
RESUME = os.path.join(OUT, "_tools", "ocr_resume.py")
PY = r"C:\Users\xyh\AppData\Local\Programs\Python\Python313\python.exe"
SKILL_DIR = r"C:\Users\xyh\DoubaoWork\skills\ocr-lowload\scripts"
LOG = os.path.join(OUT, "_ocr_watchdog.log")
LOCK = os.path.join(OUT, "_ocr_watchdog.lock")
DONE = os.path.join(OUT, "_ocr_done.flag")

A_WHITELIST = [
    "医案第一册B5", "医案第二册B5", "医案第三册B5", "医案第四册B5",
    "扶阳讲义", "汉唐中医方剂讲解.pdf", "汉唐处方临床案例", "汉唐中医倪海厦合集",
]

IDLE_STREAK = 5          # 连续 5 次 ×30s = 2.5 分钟空闲才开跑
CHECK_INTERVAL = 30
CPU_IDLE_LIMIT = 45
TEMP_LIMIT = 80.0
RUN_LIMIT_H = 8          # 过夜硬截止 8 小时
CREATE_NO_WINDOW = 0x08000000

sys.path.insert(0, SKILL_DIR)
try:
    import thermal  # 技能温度源封装
except Exception as e:  # 温度源不可用降级
    thermal = None
    print("thermal 导入失败，温度判定降级: %s" % e, flush=True)


def log(msg: str) -> None:
    line = "[%s] %s" % (time.strftime("%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def other_ocr_pids():
    """别的项目/实例的 ocr_lowload 主进程（不含自己看守链路上的）。"""
    me = os.getpid()
    found = []
    for p in psutil.process_iter(["pid", "cmdline"]):
        try:
            if p.info["pid"] == me:
                continue
            args = p.info["cmdline"] or []
            if any(a.replace("\\", "/").endswith("ocr_lowload.py") for a in args):
                found.append(p.info["pid"])
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
        except Exception:
            pass
    return found


def read_temp():
    if thermal is None:
        return None
    try:
        return thermal.read_temp({})
    except Exception:
        return None


def idle_ok():
    try:
        cpu = psutil.cpu_percent(interval=1)
    except Exception:
        cpu = 100.0
    others = other_ocr_pids()
    temp = read_temp()
    temp_ok = (temp is None) or (temp < TEMP_LIMIT)
    return (not others) and cpu < CPU_IDLE_LIMIT and temp_ok, cpu, len(others), temp


def load_state():
    try:
        return json.loads(open(STATE, encoding="utf-8").read())
    except Exception:
        return []


def a_items(state):
    out = []
    for i in state:
        base = os.path.basename(i.get("rel", ""))
        if any(w in base for w in A_WHITELIST):
            out.append(i)
    return out


def all_done(state):
    items = a_items(state)
    if not items:
        return False
    return all(str(x.get("status", "")).startswith("done") for x in items)


def done_summary(state):
    parts = []
    for x in a_items(state):
        parts.append("%s=%s" % (os.path.basename(x["rel"])[:18], x.get("status")))
    return " ; ".join(parts)


def main():
    if os.path.exists(LOCK):
        log("锁文件存在，视为已有看守实例，退出 rc=1")
        return 1
    with open(LOCK, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))

    t0 = time.time()
    run_limit = t0 + RUN_LIMIT_H * 3600
    log("=== 看守启动（硬截止 %dh，空闲门槛 占用<%d%% / 温度<%.0f℃ / 无他实例）==="
        % (RUN_LIMIT_H, CPU_IDLE_LIMIT, TEMP_LIMIT))

    try:
        attempt = 0
        while time.time() < run_limit:
            state = load_state()
            if all_done(state):
                log("A 档 8 册全部完成：%s" % done_summary(state))
                with open(DONE, "w", encoding="utf-8") as f:
                    f.write("done=%s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
                return 0

            # ---- 等空闲窗口 ----
            streak = 0
            last_hb = 0.0
            triggered = False
            while time.time() < run_limit:
                try:
                    ok, cpu, n_other, temp = idle_ok()
                    if ok:
                        streak += 1
                        if streak >= IDLE_STREAK:
                            log("空闲达标(%d 次, 占用%.0f%%, 温度%s)，进入续跑"
                                % (streak, cpu, "%.0f℃" % temp if temp is not None else "NA"))
                            triggered = True
                            break
                        if streak == 1:
                            log("开始累计空闲窗口 1/%d" % IDLE_STREAK)
                    else:
                        if streak:
                            log("空闲被打断（占用%.0f%%, 他实例%d, 温度%s），计数清零"
                                % (cpu, n_other, "%.0f℃" % temp if temp is not None else "NA"))
                        streak = 0
                    now = time.time()
                    if now - last_hb >= 300:
                        log("心跳：等待中（空闲计数 %d/%d，占用 %.0f%%）" % (streak, IDLE_STREAK, cpu))
                        last_hb = now
                except Exception:
                    log("等待循环异常，继续:\n" + traceback.format_exc())
                    streak = 0
                time.sleep(CHECK_INTERVAL)

            if not triggered:
                log("达到硬截止，退出 rc=2")
                return 2

            # ---- 跑一轮续跑 ----
            attempt += 1
            log("第 %d 轮调用 ocr_resume.py（单轮 55 分钟封顶）" % attempt)
            with open(LOG, "a", encoding="utf-8") as lf:
                p = subprocess.Popen(
                    [PY, "-X", "utf8", RESUME, "--max-minutes", "55", "--profile", "chill"],
                    stdout=lf, stderr=subprocess.STDOUT, creationflags=CREATE_NO_WINDOW)
                log("续跑 pid=%d" % p.pid)
                rc = p.wait()
            log("第 %d 轮结束 rc=%d" % (attempt, rc))

            state = load_state()
            log("当前进度：%s" % done_summary(state))
            if all_done(state):
                log("A 档全部完成，写 done flag")
                with open(DONE, "w", encoding="utf-8") as f:
                    f.write("done=%s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
                return 0
            time.sleep(60)

        log("8 小时硬截止，仍有未完成册，退出 rc=2")
        return 2
    finally:
        try:
            os.remove(LOCK)
        except Exception:
            pass


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        log("致命异常:\n" + traceback.format_exc())
        sys.exit(3)
