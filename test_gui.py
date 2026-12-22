import os, sys, tempfile
os.environ['FDB_HOME'] = os.path.join(tempfile.mkdtemp(), 'home')
os.environ['FDB_CLI'] = os.path.abspath('dist/fuck-data-brokers.exe')
import fdb_gui
app = fdb_gui.App()
log = lambda: app.log.get('1.0', 'end')
steps = []
def step(n=0):
    if n == 0:
        print('commands loaded:', len(app.commands)); app.launch(['setup'])
    elif n == 1:
        print('prompting:', app.prompting, '| state:', app.state.cget('text'), '| bar:', app.ans.cget('state'))
        print('LOG SO FAR:\n' + log()[-400:])
        app.ans_var.set('Test Person'); app.answer()
    elif n == 2:
        print('after answer prompting:', app.prompting)
        print('LOG:\n' + log()[-500:])
        app.runner.stop()
    elif n == 3:
        # advanced form
        app.cmd_list.selection_set(1); app.select_command()
        print('form for', app.current['name'], 'fields', list(app.fields))
        names = [c['name'] for c in app.commands]
        i = names.index('find'); app.cmd_list.selection_clear(0,'end'); app.cmd_list.selection_set(i); app.select_command()
        app.fields['text'][1][0].set('acxiom'); print('argv:', app.form_args()); app.run_form()
    elif n == 4:
        print('LOG:\n' + log()[-300:]); print('summary:', app.summary.get('1.0','end')[:200]); app.destroy(); return
    app.after([3000,3000,2500,3500,1][n] if False else 3000, lambda: step(n+1))
app.after(500, step)
app.report_callback_exception = lambda *a: (print("ERR", a[1]), app.destroy())
app.mainloop()
