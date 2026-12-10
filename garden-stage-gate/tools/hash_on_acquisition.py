"""采集即锁定（Hash-on-Acquisition）守护进程（G0）。

监视仪器落盘目录；新文件在出现后 5 秒内计算 sha256 并追加到台账，
消除「入库前人工挑拣最优曲线」的时间窗。远端只读推送（如 git push）作为可选钩子。
用法：python tools/hash_on_acquisition.py --watch D:\scope_dumps --ledger ledger/ledger.csv
"""
import argparse
import csv
import hashlib
import time
from datetime import datetime, timezone


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", required=True)
    ap.add_argument("--ledger", default="ledger/ledger.csv")
    ap.add_argument("--project", required=True)
    ap.add_argument("--research-phase", choices=["Exploratory", "Confirmatory"], required=True)
    ap.add_argument("--operator", required=True)
    ap.add_argument("--poll", type=float, default=1.0, help="轮询间隔秒")
    a = ap.parse_args()

    header = open(a.ledger, encoding="utf-8").readline().strip().split(",")
    seen = set()
    print("watching", a.watch, "->", a.ledger)
    while True:
        for name in sorted(os.listdir(a.watch)) if (os := __import__("os")) else []:
            if name in seen or name.startswith("~"):
                continue
            p = a.watch.rstrip("/\\") + "\\" + name
            try:
                time.sleep(5 - a.poll if 5 > a.poll else 0)  # 落盘 5 秒内锁定
                d = sha256_file(p)
            except (PermissionError, OSError):
                continue  # 文件仍在写入
            seen.add(name)
            row = ["%s-%s" % (a.project[:8], d[:8]),
                   datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   a.project, "", name.split("_")[0] if "_" in name else name,
                   a.research_phase, "", "", a.operator, "", p, d, "未运行",
                   "hash-on-acquisition 自动登记（判定待预注册流程）"]
            with open(a.ledger, "a", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                if len(header) != len(row):
                    print("header/row mismatch; fix ledger", len(header), len(row))
                    return 1
                w.writerow(row)
            print("locked:", name, d[:12])
        time.sleep(a.poll)


if __name__ == "__main__":
    sys_exit = main()
