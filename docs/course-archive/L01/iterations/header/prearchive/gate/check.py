from pathlib import Path
import json, course_domain as mar, hashlib,sys
root=Path(__file__).parent.parent
html=(root/'builder/preview.html').read_bytes()
rows=[json.loads(row) for row in (root/'smoke'/sys.argv[1]/'browser.jsonl').read_text().splitlines()]
assert rows[0]['result']['sha256']==hashlib.sha256(html).hexdigest()
mar.validate_smoke(rows,html)
print('PASS',sys.argv[1],len(rows),sum(row['step']=='header' for row in rows),rows[0]['result']['sha256'])
