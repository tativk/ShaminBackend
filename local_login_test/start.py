r"""Run from PowerShell: py -3.14 .\local_login_test\start.py"""
from pathlib import Path
import os
import subprocess
import sys

here = Path(__file__).resolve().parent
root = here.parent
os.chdir(root)
req = root / 'requirements.txt'
if not (req.is_file() and (root / 'manage.py').is_file() and (root / 'config/settings.py').is_file()):
    sys.exit('Extract local_login_test next to manage.py and requirements.txt first.')
python = here / '.venv/Scripts/python.exe'
marker = here / '.venv/installed-requirements.txt'

def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)

try:
    if not python.is_file():
        run(sys.executable, '-m', 'venv', here / '.venv')
    if not marker.exists() or marker.read_bytes() != req.read_bytes():
        run(python, '-m', 'pip', 'install', '-r', req)
        marker.write_bytes(req.read_bytes())
    os.environ.update(DJANGO_SETTINGS_MODULE='local_login_test.settings', DJANGO_DEBUG='True', USE_SQLITE='True', PAYMENT_SERVICE='mock', SMS_PROVIDER='console')
    check = "from pathlib import Path; from django.conf import settings as s; d=s.DATABASES; ok=set(d)=={'default'} and d['default']['ENGINE']=='django.db.backends.sqlite3' and Path(d['default']['NAME']).resolve()==Path('local_login_test/db-local.sqlite3').resolve() and s.PAYMENT_SERVICE=='mock' and s.SMS_PROVIDER=='console'; raise SystemExit(0 if ok else 'Unsafe settings: stopped')"
    run(python, '-c', check)
    run(python, 'manage.py', 'migrate', '--noinput', '--settings=local_login_test.settings')
    run(python, 'manage.py', 'runserver', '127.0.0.1:8000', '--settings=local_login_test.settings')
except subprocess.CalledProcessError as error:
    sys.exit(error.returncode)
except KeyboardInterrupt:
    pass
