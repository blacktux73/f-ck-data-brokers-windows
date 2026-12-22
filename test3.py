import os, tempfile, tkinter as tk
tmp = tempfile.mkdtemp(); os.environ['APPDATA'] = tmp
data = os.path.join(tmp, 'mydata'); os.environ.pop('FDB_HOME', None)
os.environ['FDB_CLI'] = os.path.abspath('dist/fuck-data-brokers.exe')
import fdb_gui
app = fdb_gui.App()
def go():
    app.open_settings()
    win = [w for w in app.winfo_children() if isinstance(w, tk.Toplevel)][0]
    # find entries, set data dir, press Save
    from tkinter import ttk
    def walk(w):
        for c in w.winfo_children():
            yield c; yield from walk(c)
    entries = [w for w in walk(win) if isinstance(w, ttk.Entry)]
    entries[0].delete(0,'end'); entries[0].insert(0, data)
    [w for w in walk(win) if isinstance(w, ttk.Button) and w.cget('text')=='Save'][0].invoke()
    print('ini exists:', fdb_gui.settings_path().exists()); print(fdb_gui.settings_path().read_text())
    app.launch(['status'])
    app.after(4000, check)
def check():
    print('data dir created by tool:', os.path.isdir(data), os.listdir(data) if os.path.isdir(data) else '')
    app.destroy()
app.report_callback_exception = lambda *a: (print('ERR', a[1]), app.destroy())
app.after(500, go); app.mainloop()
