"""从相邻的 money 目录生成博客文件，原始档案只读。"""
import argparse
import json
import os
from pathlib import Path
import runpy

root = Path(__file__).resolve().parents[1]
archive = Path(os.environ.get('FAT_LOSS_DIR', root.parent / 'money'))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
post = root / 'source/_posts/fat-loss-log.md'
dashboard = root / 'source/downloads/fat-loss-dashboard.html'


def read(path):
    return path.read_text(encoding='utf8')


generator = runpy.run_path(str(archive / '同步减脂档案.py'))
md, html = generator['update'](read(archive / '减脂日志.md'), read(archive / '减脂数据档案.html'))
payload = generator['PAYLOAD'].search(html).group()
if json.loads(payload.split('>', 1)[1].split('</script>', 1)[0])['md'] != md:
    raise SystemExit('看板内嵌日志与正文不一致')

header, separator, _ = read(post).partition('\n---\n')
if not separator or not header.startswith('---\n') or not md.startswith('# '):
    raise SystemExit('请检查文章头部及原始日志标题')
title, body = md.split('\n', 1)
article = (header + separator + '\n> ' + title[2:] +
           ' · [打开离线看板](/downloads/fat-loss-dashboard.html)\n' + body)
changes = {p: data for p, data in [(post, article), (dashboard, html)]
           if not p.exists() or read(p) != data}
if changes and args.check:
    raise SystemExit('需要同步 ' + ', '.join(p.name for p in changes))
for path, data in changes.items():
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(data, encoding='utf8')
    temp.replace(path)
    print('已更新', path.name)
print('减脂日志、博客正文与看板一致')
