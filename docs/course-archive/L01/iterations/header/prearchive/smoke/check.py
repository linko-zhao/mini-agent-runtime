from pathlib import Path
from collections import Counter
import json
from course_domain import validate_smoke
base = Path('/workspace/work/header/smoke/final')
rows = [json.loads(x) for x in (base / 'browser.jsonl').read_text().splitlines()]
print(Counter(row['step'] for row in rows))
for row in rows:
    r = row['result']
    if row['step'] == 'scroll':
        print(r['width'], r['height'], len(r['frames']), r['error'], r['maxOffset'],r['maxLeft'] - r['minLeft'])
    if row['step'] == 'header' and r['phase'] in ['toc','fragment']:
        print(r['width'],r['height'],r['noJS'],r['phase'],r['position'],r['target'],r['focused'],r['rect'][1]-max(0,r['header'][3]))
validate_smoke(rows, Path('/workspace/work/header/builder/preview.html').read_bytes())
print('validated')
