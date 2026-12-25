"""Build standalone index.html from index.template, fusion.json, runs.json, and lab.js."""
import sys
import webbrowser
from pathlib import Path
from subprocess import run

folder = Path(__file__).resolve().parent
if '--recompute' in sys.argv or not (folder / 'runs.json').exists():
    run([sys.executable, str(folder / 'pitchphysics.py')], check=True)
page = (folder / 'index.template').read_text()
for key, filename in [('MESH', 'fusion.json'), ('RUNS', 'runs.json'), ('ENGINE', 'lab.js')]:
    page = page.replace('__' + key + '__', (folder / filename).read_text())
file = folder / 'index.html'
file.write_text(page)
print('V9 · Benchtop prototype (179 CAD parts) · 243 NumPy cases ->', file, f'({file.stat().st_size / 1e6:.2f} MB)')
if '--build' not in sys.argv:
    webbrowser.open(file.as_uri(), new=2)
