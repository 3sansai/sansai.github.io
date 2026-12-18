"""只读取公开博客正文，刷新摘要和公开看板。"""
import argparse
import json
from pathlib import Path
import runpy

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
post = root / 'source/_posts/fat-loss-log.md'
dashboard = root / 'source/downloads/fat-loss-dashboard.html'


def read(path):
    return path.read_text(encoding='utf8')


generator = runpy.run_path(str(root / 'tools/同步减脂档案.py'))
article, html = generator['update'](read(post), read(dashboard))
payload = generator['PAYLOAD'].search(html).group()
data = json.loads(payload.split('>', 1)[1].split('</script>', 1)[0])
if 'md' in data or data['rows'] != generator['read_tables'](article):
    raise SystemExit('看板数据与公开正文不一致')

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
