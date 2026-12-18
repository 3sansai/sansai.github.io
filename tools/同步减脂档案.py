"""从公开正文提取看板所需字段，不嵌入 Markdown 原文。只需 Python 3.8+。"""
from datetime import date, timedelta
import json
import re
from statistics import mean

SUMMARY = re.compile(r'<!-- 摘要开始 -->.*?<!-- 摘要结束 -->', re.S)
PAYLOAD = re.compile(r'<script id="archive" type="application/json">.*?</script>', re.S)
COUNTS = {'周测': 10, '每日汇总': 10, '逐餐记录': 5, '手环训练': 7,
          '核对说明': 3, '当前计划': 3, '阶段目标': 4, '食物速查': 5, '饮食搭配': 3,
          '小煮锅和采购': 3, '训练与恢复': 3, '历程': 2}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def bounds(raw):
    values = [float(v) for v in re.split('[–~-]', raw.lstrip('~'))]
    check(len(values) <= 2 and 0 <= values[0] <= values[-1] < 1e6, '请检查范围 ' + raw)
    return values[0], values[-1]


def average(rows, col):
    if not rows:
        return '暂无'
    low, high = [round(mean(nums)) for nums in zip(*(bounds(row[col]) for row in rows))]
    return str(low) if low == high else f'{low}–{high}'


def read_tables(md):
    tables = {}
    for key, size in COUNTS.items():
        section = md.split('### ' + key + '\n')
        check(len(section) == 2, '请检查标题 ' + key)
        lines = section[1].strip().split('\n\n')[0].splitlines()
        cells = [[v.strip() for v in ln.strip('|').split('|')] for ln in lines]
        check(len(cells) >= 3 and all(len(row) == size and all(row) for row in cells),
              key + ' 有空单元格或列数不符，请用 — 表示缺失')
        tables[key] = cells[2:]
    for key in ['周测', '每日汇总', '逐餐记录', '手环训练']:
        dates = [date.fromisoformat(r[0]) for r in tables[key]]
        check(dates == sorted(dates), key + ' 日期应从早到晚')
        if key in ['每日汇总', '周测']:
            check(len(dates) == len(set(dates)), key + ' 同日重复')
        elif key in ['逐餐记录', '手环训练']:
            check({r[0] for r in tables[key]} <= {r[0] for r in tables['每日汇总']},
                  key + ' 有日期缺少每日汇总')
    for row in tables['每日汇总']:
        check(row[1] in ['部分', '未记', '估算', '待核'], '请检查记录状态 ' + row[0])
        if row[1] in ['估算', '待核']:
            bounds(row[2])
            bounds(row[3])
        check(row[4] == '—' or row[4].isdigit(), '请检查日常步数 ' + row[0])
    for row in tables['周测']:
        check(0 < float(row[1]) < 500, '请检查体重 ' + row[0])
        for i in [2, 3, 4, 5, 6]:
            check(row[i] == '—' or re.fullmatch(r'~?\d+(?:\.\d+)?', row[i]), '请检查周测 ' + row[0])
    return tables


def update(md, html):
    t = read_tables(md)
    first, last = t['周测'][0], t['周测'][-1]
    days = t['每日汇总']
    now = date.fromisoformat(max(days[-1][0], last[0]))
    n = (now - date.fromisoformat(first[0])).days + 1
    since = (now - timedelta(days=now.weekday())).isoformat()
    sat = now + timedelta(days=(5 - now.weekday()) % 7)
    if sat.isoformat() <= last[0]:
        sat += timedelta(days=7)
    week = [r for r in days if r[0] >= since]
    nutrition = [r for r in week if r[1] in ('估算', '待核')]
    stats = dict(kcal=average(nutrition, 2), protein=average(nutrition, 3),
                 count=len(nutrition), pending=sum(r[1] == '待核' for r in nutrition),
                 core=sum(bool(re.fullmatch(r'\d+:[0-5]\d', r[5])) for r in week),
                 rehab=sum(r[6] == '已做' for r in week))
    steps = [int(r[4]) for r in week if r[4].isdigit() and r[1] != '部分']
    stats.update(steps=round(mean(steps)) if steps else None, stepDays=len(steps))
    weight = float(last[1])
    delta = weight - float(first[1])
    height = float(re.search(r'身高 (\d+(?:\.\d+)?) cm', md)[1])
    bmi = weight / (height / 100) ** 2
    meals = '，'.join(r[1] + r[2] for r in t['逐餐记录'] if r[0] == now.isoformat())
    note = days[-1][-1] if days[-1][0] == now.isoformat() else ''
    plan = {r[0]: r[1] for r in t['当前计划']}
    active = f"每天 {plan['热量']}，蛋白质 {plan['蛋白质']}，{plan['步行']}，核心训练{plan['核心']}"
    fat = last[2] + '%' if last[2] != '—' else '未记'
    muscle = last[5] + ' kg' if last[5] != '—' else '未记'
    summary = [
        f"截至 {now} 周{'一二三四五六日'[now.weekday()]} · 第 {n} 天 · 下次称重 {sat} 周六",
        f"最近周测 {last[0]}，{weight:.1f} kg（{weight * 2:.1f} 斤），较起点 {first[1]} kg {'减少' if delta < 0 else '增加'} {abs(delta):.1f} kg。BMI {bmi:.1f}，体脂率 {fat}，骨骼肌 {muscle}。",
        f"个人计划为每周{plan['每周变化']}，{active}。",
        f"本周有 {stats['count']} 天饮食估算，其中 {stats['pending']} 天待核。日均 {stats['kcal']} kcal，蛋白质 {stats['protein']} g。已记核心 {stats['core']} 次、髋膝练习 {stats['rehab']} 天。" if nutrition else '本周暂无全天饮食估算。',
        (meals + '。' if meals else '') + note
    ]
    block = '<!-- 摘要开始 -->\n## ' + summary[0] + '\n\n' + '\n'.join('- ' + line for line in summary[1:] if line) + '\n<!-- 摘要结束 -->'
    check(len(SUMMARY.findall(md)) == len(PAYLOAD.findall(html)) == 1, '找不到唯一的摘要或网页数据区')
    md = SUMMARY.sub(lambda _: block, md)
    headings = {key: md.split('### ' + key + '\n')[1].strip().splitlines()[0].strip('|').split('|')
                for key in COUNTS}
    notes = md.split('### 周测\n')[1].split('\n## ')[0].split('\n- ')[1:]
    links = re.findall(r'\[([^\]]+)\]\((https://[^)]+)\)', md.split('### 参考资料')[1])
    data = dict(rows=t, headings={k: [v.strip() for v in vs] for k, vs in headings.items()},
                notes=notes, links=links, planNote=next((v for v in md.splitlines() if v.startswith('以上为')), ''),
                intro=md.split('## 目前怎么安排\n')[1].strip().splitlines()[0],
                summary=summary, asOf=str(now), day=n, saturday=str(sat),
                stats=stats, height=height)
    encoded = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    html = PAYLOAD.sub(lambda _: '<script id="archive" type="application/json">' + encoded + '</script>', html)
    return md, html
