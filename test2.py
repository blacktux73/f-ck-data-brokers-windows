import os, tempfile
os.environ['FDB_HOME']=os.path.join(tempfile.mkdtemp(),'h'); os.environ['FDB_CLI']=os.path.abspath('dist/fuck-data-brokers.exe')
import fdb_gui
app=fdb_gui.App()
def go():
    app.step('letters', [])
    print('tab:', app.book.index(app.book.select()), 'form:', app.current['name'], list(app.fields))
    app.fields['--limit'][1][0].set('5'); app.fields['--match'][1][0].set('acxiom'); print(app.form_args())
    app.step('chase', []); print('chase ran:', app.runner.running or 'finished')
    app.after(2500, app.destroy)
app.report_callback_exception=lambda *a:(print('ERR',a[1]),app.destroy())
app.after(500,go); app.mainloop()
