"""Create a per-Windows-user Python environment for SUDA Download."""
import os, sys, subprocess, venv
from pathlib import Path

if sys.platform != 'win32' or sys.version_info < (3,11):
    sys.exit('Requires Windows and Python 3.11+')
base=Path(os.environ['LOCALAPPDATA'])/'AcademicHarness'/'SudaRuntime'
py=base/'Scripts'/'python.exe'
here=Path(__file__).resolve().parent
if not py.exists():
    venv.EnvBuilder(with_pip=True).create(base)
subprocess.run([str(py),'-m','pip','install','-r',str(here/'requirements.txt')],check=True)
subprocess.run([str(py),'-B','-X','utf8',str(here/'run.py'),'--help'],check=True)
print('Runtime ready:', py)
