# Builds every component model and writes them to public/models/components/<name>.glb, with their labels in
# src/site/three/componentLabels.json.
#   blender --background --factory-startup --python blender/build.py -- [names...]
import sys, os, json, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib
import importlib
import engines
import models
importlib.reload(lib); importlib.reload(engines); importlib.reload(models)

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'public', 'models', 'components')
LABELS = os.path.join(ROOT, 'src', 'site', 'three', 'componentLabels.json')
os.makedirs(OUT, exist_ok=True)
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

labels = json.load(open(LABELS)) if os.path.exists(LABELS) else {}
failed = []
for name, build in models.MODELS.items():
    if only and name not in only:
        continue
    try:
        lib.reset()
        labels[name] = build()
        lib.export(os.path.join(OUT, name + '.glb'))
        size = os.path.getsize(os.path.join(OUT, name + '.glb'))
        print(f'BUILT {name} {size // 1024} KB')
    except Exception:
        traceback.print_exc()
        failed.append(name)
json.dump(labels, open(LABELS, 'w'), indent=1)
print('FAILED', failed)
