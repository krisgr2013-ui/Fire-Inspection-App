"""Record the working app changes for review in the outer repository."""
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
app = root / 'app'
if not (app / '.git').is_dir():
    raise SystemExit('Run python3 setup_app.py first.')
patch = subprocess.check_output(['git','-C',str(app),'diff','--binary','--no-ext-diff','HEAD','--','.'])
destination = root / 'app-changes.patch'
if patch:
    temporary = destination.with_suffix('.patch.tmp')
    temporary.write_bytes(patch)
    temporary.replace(destination)
    print('Saved app-changes.patch for review.')
else:
    destination.unlink(missing_ok=True)
    print('No app changes to record.')
