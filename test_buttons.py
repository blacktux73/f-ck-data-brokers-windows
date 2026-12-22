"""Checks that the GUI's buttons come back after a command ends, is stopped, or leaves its output pipe open.

    python test_buttons.py [path to fuck-data-brokers.exe]

Uses a throwaway data folder. No network, no mail, no saved credentials.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fdb_gui as g  # noqa: E402

CLI = sys.argv[1] if len(sys.argv) > 1 else str(HERE / 'dist' / 'fuck-data-brokers.exe')
DATA = tempfile.mkdtemp(prefix='fdb_test_')
g.SETTINGS['paths']['data_dir'] = DATA
g.SETTINGS['paths']['cli'] = CLI

app = g.App()
failures = []


def wait(cond, seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        if cond():
            return True
        time.sleep(0.03)
    return False


def buttons_ok():
    return (all(str(b.cget('state')) == 'normal' for b in app.step_buttons)
            and str(app.stop_btn.cget('state')) == 'disabled' and not app.active)


def check(name, ok):
    print(('PASS ' if ok else 'FAIL ') + name)
    if not ok:
        failures.append(name)


# 1. A quick command ends by itself.
app.launch(['--version'])
check('buttons disabled while running', not buttons_ok() or not app.runner.running)
check('quick command: buttons come back', wait(buttons_ok, 20))

# 2. Stop while the tool waits for an answer.
app.launch(['setup'])
check('setup reaches a prompt', wait(lambda: app.prompting, 20))
app.stop_clicked()
check('stop at a prompt: buttons come back', wait(buttons_ok, 5))
check('stop at a prompt: process is gone', wait(lambda: not app.runner.running, 5))

# 3. Process exits but something it started still holds the output pipe.
real_cli = list(app.runner.cli)
code = ("import subprocess, sys; "
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(12)'], stdout=sys.stdout, stderr=sys.stderr)")
app.runner.cli = [sys.executable, '-c', code]
app.launch(['x'])
started = time.time()
check('pipe held open: buttons still come back', wait(buttons_ok, 8))
check('pipe held open: within 5 seconds', time.time() - started < 5)
app.runner.cli = real_cli

# 4. A new run after all that works normally.
app.launch(['--version'])
check('run after the above: buttons come back', wait(buttons_ok, 20))

wait(lambda: False, 2)  # let the background status refresh finish before the window goes
app.runner.stop()
app.destroy()
import shutil  # noqa: E402
shutil.rmtree(DATA, ignore_errors=True)
print('\n%d failure(s)' % len(failures))
sys.exit(1 if failures else 0)
