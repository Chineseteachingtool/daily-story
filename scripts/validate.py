"""Check daily.json before pushing. Exit code 1 and a list of problems if anything is wrong.
Usage: python3 scripts/validate.py
"""
import json, re, sys, datetime

LEVELS = ["k", "p1", "p2", "m"]
PIRLS_FROM = "2026-12-05"   # 從這天起：每部影片 5 題，依 PIRLS 四層次，附拼音與英文
PIRLS = {"retrieve": "直接提取", "infer": "直接推論", "interpret": "詮釋整合", "evaluate": "比較評估"}
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
problems = []

def bad(msg):
    problems.append(msg)

try:
    data = json.load(open("daily.json", encoding="utf-8"))
except Exception as e:
    print("daily.json 無法讀取：", e); sys.exit(1)

days = data.get("days")
if not isinstance(days, list) or not days:
    bad("days 必須是非空的陣列")
    days = []

dates = [d.get("date") for d in days]
if dates != sorted(dates, reverse=True):
    bad("days 必須依日期由新到舊排列")
if len(set(dates)) != len(dates):
    bad("days 裡有重複的日期")
if len(days) > 14:
    bad("days 最多保留 14 天")
if data.get("updated") != (dates[0] if dates else None):
    bad("updated 必須等於最新一天的日期")

seen_today = set()
for d in days:
    try:
        datetime.date.fromisoformat(d["date"])
    except Exception:
        bad(f"日期格式錯誤：{d.get('date')}")
    picks = d.get("picks", {})
    for lv in LEVELS:
        v = picks.get(lv)
        where = f"{d.get('date')} / {lv}"
        if not v:
            bad(f"{where}：缺少影片"); continue
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", v.get("id", "")):
            bad(f"{where}：影片 ID 格式錯誤 {v.get('id')}")
        for key in ("title", "channel", "topic", "why"):
            if not str(v.get(key, "")).strip():
                bad(f"{where}：缺少 {key}")
        if d is days[0]:
            if v.get("id") in seen_today:
                bad(f"{where}：同一天重複使用影片 {v.get('id')}")
            seen_today.add(v.get("id"))
        quiz = v.get("quiz", [])
        strict = d.get("date", "") >= PIRLS_FROM
        if strict and len(quiz) != 5:
            bad(f"{where}：quiz 必須剛好 5 題（目前 {len(quiz)}）")
        if not strict and len(quiz) not in (3, 5):
            bad(f"{where}：quiz 必須是 3 或 5 題（目前 {len(quiz)}）")
        if strict:
            levels = [q.get("level") for q in quiz]
            for lvname in PIRLS:
                if lvname not in levels:
                    bad(f"{where}：缺少 PIRLS 層次 {lvname}（{PIRLS[lvname]}）")
            order = [list(PIRLS).index(x) for x in levels if x in PIRLS]
            if order != sorted(order):
                bad(f"{where}：題目要由淺到深排列（提取→推論→詮釋→評估）")
        for i, q in enumerate(quiz, 1):
            if q.get("type") not in ("fact", "open"):
                bad(f"{where} 第{i}題：type 必須是 fact 或 open")
            if not str(q.get("q", "")).strip():
                bad(f"{where} 第{i}題：缺少題目 q")
            if q.get("type") == "fact":
                if not q.get("keywords") or not all(isinstance(k, str) and k for k in q["keywords"]):
                    bad(f"{where} 第{i}題：fact 題必須有 keywords")
                for key in ("answer", "hint"):
                    if not str(q.get(key, "")).strip():
                        bad(f"{where} 第{i}題：fact 題缺少 {key}")
            if q.get("type") == "open" and not str(q.get("sample", "")).strip():
                bad(f"{where} 第{i}題：open 題缺少 sample")
            if strict:
                if q.get("level") not in PIRLS:
                    bad(f"{where} 第{i}題：level 必須是 {', '.join(PIRLS)}")
                if q.get("level") == "evaluate" and q.get("type") != "open":
                    bad(f"{where} 第{i}題：evaluate（比較評估）題必須是 open 題")
                if not str(q.get("q_en", "")).strip():
                    bad(f"{where} 第{i}題：缺少英文翻譯 q_en")
                han = HAN.findall(q.get("q", ""))
                syl = str(q.get("q_py", "")).split()
                if len(han) != len(syl):
                    bad(f"{where} 第{i}題：拼音數量（{len(syl)}）和漢字數量（{len(han)}）不一致：{q.get('q')}")
                elif any(not re.fullmatch(r"[a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]+", s) for s in syl):
                    bad(f"{where} 第{i}題：拼音格式錯誤（要用小寫、帶聲調符號，例如 shī zi）")

if problems:
    print("發現問題：")
    for p in problems:
        print(" -", p)
    sys.exit(1)
print(f"daily.json 檢查通過：{len(days)} 天，最新 {dates[0]}")
