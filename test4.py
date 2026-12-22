import os, tempfile, re
tmp = tempfile.mkdtemp(); os.environ['APPDATA'] = tmp
os.environ['FDB_HOME'] = os.path.join(tmp, 'h')
os.environ['FDB_CLI'] = os.path.abspath('dist/fuck-data-brokers.exe')
import fdb_gui
app = fdb_gui.App()
print(fdb_gui.mail_status())
seen = []
def answer_for(prompt):
    p = prompt.lower()
    if 'legal name' in p: return 'Test Person'
    if 'email address' in p: return 'fdbtest@gmail.example'
    if 'server' in p and 'smtp' in p: return 'smtp.gmail.com:587'
    if 'server' in p and 'imap' in p: return 'imap.gmail.com:993'
    if 'security' in p: return ''
    if 'username' in p: return ''
    if 'certificate' in p: return ''
    if 'smtp app' in p: return 'fake-app-password'
    if 'imap password' in p: return ''
    return ''
def tick():
    if app.prompting and app.runner.running:
        prompt = app.tail.rsplit('\n', 1)[-1]
        seen.append(prompt)
        if 'password' in prompt.lower(): print('MASKED' if app.ans.cget('show') == '*' else 'NOT MASKED', '<-', prompt.strip())
        app.ans_var.set(answer_for(prompt)); app.answer()
    if not app.runner.running and seen:
        app.update(); print('prompts:', len(seen)); print(app.log.get('1.0','end')[-260:]); print(fdb_gui.mail_status()); app.destroy(); return
    app.after(300, tick)
app.report_callback_exception = lambda *a: (print('ERR', a[1]), app.destroy())
app.after(500, lambda: (app.step('setup', ['--mail', 'smtp', '--remember']), tick()))
app.mainloop()
