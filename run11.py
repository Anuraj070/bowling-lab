"""Run with python3 simulate.py from VS Code. No network needed."""
import sys
import webbrowser
from pathlib import Path
from subprocess import run

folder = Path(__file__).resolve().parent
if '--recompute' in sys.argv or not (folder/'runs.json').exists():
    run([sys.executable, str(folder/'physics.py')],check=True)
page=(folder/'index.template').read_text()
for key,filename in [('MESH','fusion.json'),('RUNS','runs.json'),('ENGINE','lab.js')]:
    page=page.replace('__'+key+'__',(folder/filename).read_text())
file=folder/'BowlingLab_V11.html'
file.write_text(page)
print('V11 • Fusion assembly • 240 NumPy cases',file)
if '--build' not in sys.argv:
    webbrowser.open(file.as_uri(),new=2)
