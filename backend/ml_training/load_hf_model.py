import urllib.request
import json
from pathlib import Path

url = 'https://huggingface.co/linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification/raw/main/config.json'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    cfg = json.loads(resp.read().decode())
    id2label = cfg.get('id2label', {})

out_file = Path('trained_models/disease_detection/labels.json')
out_file.parent.mkdir(parents=True, exist_ok=True)
with open(out_file, 'w') as f:
    json.dump(id2label, f, indent=2)

print(f"Saved {len(id2label)} labels to {out_file}")
for i in range(min(10, len(id2label))):
    print(f"{i}: {id2label[str(i)]}")
