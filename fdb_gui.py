#!/usr/bin/env python3
"""A Tkinter front end for the fuck_data_brokers command line tool.

It holds no tool logic: every button runs the CLI (fuck-data-brokers.exe, found next to this program, on PATH, or in
the install folder) as a subprocess, shows its live output, and sends your typed answers to its prompts. The forms for
"All commands" are built from the CLI's own `--dump-commands` description, so they follow the tool when it changes.
"""
import configparser
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk

APP = 'Fuck Data Brokers'
UPSTREAM_URL = 'https://github.com/gary23w/f-ck_data_brokers'
ERROR_LINE = re.compile(r'\b(error|failed|could not|cannot|can.t|traceback|oops|refused|denied)\b', re.I)
EXE = 'fuck-data-brokers.exe' if os.name == 'nt' else 'fuck-data-brokers'
HIDDEN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
SECRET = re.compile(r'pass(word|phrase)|secret|token|app.?password', re.I)
# Not useful in a window: a server that never ends, and a maintainers' tool.
LEFT_OUT = {'mcp', 'update-list'}
# Commands that write to the world: ask first.
RISKY = {'send': 'This sends the waiting drafts from your own mailbox.'}

STEPS = [
    ('1', 'Your details', 'setup', [], 'Your name and address for the letters.'),
    ('2', 'Set up mail (saves password)', 'setup', ['--mail', 'smtp', '--remember'],
     'Gmail, Outlook, etc. Asks for the server and your app password, then stores it in the Windows password manager.'),
    ('3', 'Get the broker list', 'brokers', [], 'Download the public list of data brokers.'),
    ('4', 'Write deletion letters', 'letters', [], 'Draft letters (20 at a time). Nothing is sent yet.'),
    ('5', 'Send the drafts', 'send', [], 'Send the drafts from your own mailbox.'),
    ('6', 'Read replies', 'inbox', [], 'Look through your mailbox for broker replies. It only looks.'),
    ('7', 'Reminders and complaints', 'chase', [], 'Who has not answered, and where to complain.'),
]
# Plain-language notes shown under a command's name in "All commands".
PLAIN = {
    'brokers': 'Downloads the public list of data brokers. Run this before writing letters.',
    'letters': 'Writes up to 20 draft letters at a time from your broker list. Nothing is sent. Look them over, then use Send.',
    'send': 'Sends the waiting drafts from your own mailbox. It asks first if that setting is on.',
    'inbox': 'Looks through your mailbox (spam folder too) for replies from brokers. It only reads; it changes nothing.',
    'chase': 'Shows which brokers have not answered, and where to complain about them.',
    'status': 'Shows where things stand: how many brokers, how many requests, and which are overdue.',
    'setup': 'Saves your name, email and place for the letters, or sets up your mailbox.',
}
HELP = [
    ('h', 'Order to follow'),
    ('p', '1. Your details: your name and email, so the letters can be written.\n'
          '2. Set up mail: your mail server and an app password. The password is kept in the Windows Credential Manager.\n'
          '3. Get the broker list: downloads the public list of data brokers.\n'
          '4. Write deletion letters: makes up to 20 drafts at a time. Nothing is sent yet.\n'
          '5. Send the drafts: sends them from your own mailbox.\n'
          '6. Read replies: looks in your mailbox for broker replies. It only looks.\n'
          '7. Reminders and complaints: who has not answered, and where to complain.'),
    ('h', 'First time'),
    ('p', 'Do steps 1 to 5 in order. Then repeat 4 and 5 until the list is done, and use 6 and 7 every week or two. '
          'You can stop any time; your progress is saved.'),
    ('h', 'Words you will see'),
    ('p', 'Draft: a letter that is written but not sent.\n'
          'Sent, waiting: sent, and the broker has not replied yet.\n'
          'Reply: the broker answered. Step 6 reads these for you.\n'
          'Chase: a reminder to a broker that is late, or a complaint to a regulator.\n'
          'A sent letter is not a deletion. "Done" means the broker said so.'),
    ('h', 'Where your data lives'),
    ('p', 'Your name, requests and settings are stored on this computer only, in the data folder (button below). '
          'Settings can move it. Mail passwords are not in that folder: they are in the Windows Credential Manager.'),
    ('h', 'Gmail (and other mail)'),
    ('p', 'Gmail will not accept your normal password here. Turn on 2-Step Verification in your Google account, then create an '
          '"app password" at myaccount.google.com/apppasswords. Google shows it as 4 groups of 4 letters.\n'
          'In step 2 the tool asks for the mail server (Gmail is filled in for you), then your username, then the app password. '
          'Paste the app password into the Answer box under the status line when it asks. Never type it into a form field.\n'
          'Yahoo, iCloud and Outlook also need an app password. Press Enter to accept the suggested settings.'),
]
# Steps that run straight away even though the command also has options (the options are in "All commands").
DIRECT = {'setup'}


def settings_path():
    base = os.environ.get('APPDATA') or str(Path.home() / '.config')
    return Path(base) / 'FuckDataBrokers' / 'fdb.ini'


DEFAULTS = {'paths': {'data_dir': '', 'cli': ''}, 'behavior': {'confirm_send': 'yes', 'ask_mail_security': 'no'}}
# "SMTP security (starttls or ssl) [starttls]:" - the tool's default is right for normal providers.
SECURITY_PROMPT = re.compile(r'security \(starttls or ssl\) \[(starttls|ssl)\]:?\s*$', re.I)


class Tip:
    """A small hover tooltip."""

    def __init__(self, widget, text):
        self.widget, self.text, self.win, self.job = widget, text, None, None
        widget.bind('<Enter>', self.schedule, add='+')
        widget.bind('<Leave>', self.hide, add='+')
        widget.bind('<ButtonPress>', self.hide, add='+')

    def schedule(self, _event=None):
        self.hide()
        self.job = self.widget.after(500, self.show)

    def show(self):
        x, y = self.widget.winfo_rootx() + 12, self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.win = tk.Toplevel(self.widget)
        self.win.wm_overrideredirect(True)
        self.win.wm_geometry(f'+{x}+{y}')
        tk.Label(self.win, text=self.text, justify='left', background='#ffffe1', relief='solid', borderwidth=1,
                 wraplength=420, padx=6, pady=3).pack()

    def hide(self, _event=None):
        if self.job:
            self.widget.after_cancel(self.job)
            self.job = None
        if self.win:
            self.win.destroy()
            self.win = None


def resource(name):
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    return base / name


def add_edit_menu(widget):
    """Right-click menu plus reliable Ctrl+V / Shift+Insert paste for an Entry (also when its text is masked)."""
    def paste(_event=None):
        if str(widget.cget('state')) != 'normal':
            return 'break'
        try:
            text = widget.clipboard_get().replace('\r', '').replace('\n', '')
        except tk.TclError:
            return 'break'
        try:
            widget.delete('sel.first', 'sel.last')
        except tk.TclError:
            pass
        widget.insert('insert', text)
        return 'break'

    def popup(event):
        widget.focus_set()
        menu = tk.Menu(widget, tearoff=0)
        editable = str(widget.cget('state')) == 'normal'
        masked = bool(widget.cget('show'))
        menu.add_command(label='Cut', command=lambda: widget.event_generate('<<Cut>>'), state='normal' if editable and not masked else 'disabled')
        menu.add_command(label='Copy', command=lambda: widget.event_generate('<<Copy>>'), state='normal' if not masked else 'disabled')
        menu.add_command(label='Paste', command=paste, state='normal' if editable else 'disabled')
        menu.add_separator()
        menu.add_command(label='Select all', command=lambda: widget.selection_range(0, 'end'))
        menu.tk_popup(event.x_root, event.y_root)
    widget.bind('<Control-v>', paste)
    widget.bind('<Control-V>', paste)
    widget.bind('<Shift-Insert>', paste)
    widget.bind('<Button-3>', popup)


def load_settings():
    config = configparser.ConfigParser()
    config.read_dict(DEFAULTS)
    try:
        config.read(settings_path(), encoding='utf-8')
    except (OSError, configparser.Error):
        pass
    return config


def save_settings(config):
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write('; Fuck Data Brokers settings. No passwords belong here.\n'
                     '; data_dir: folder for your records (blank = the default, ~/.fuck_data_brokers). Full path, no "..".\n'
                     '; cli: full path to fuck-data-brokers.exe (blank = find it automatically).\n'
                     '; confirm_send: ask before sending drafts (yes/no).\n'
                     '; ask_mail_security: ask starttls-or-ssl during mail setup instead of using the standard (yes/no).\n')
        config.write(handle)


SETTINGS = load_settings()


def data_folder():
    chosen = SETTINGS['paths'].get('data_dir', '').strip() or os.environ.get('FDB_HOME', '')
    return Path(chosen) if chosen else Path.home() / '.fuck_data_brokers'


def mail_status():
    """Is a mailbox set up, and is its password saved? Reads only the settings file, never the password."""
    try:
        saved = json.loads((data_folder() / 'mail.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return 'Mail: not set up. Use step 2, or Send will ask for your app password every time.'
    if not isinstance(saved, dict):
        return 'Mail: settings unreadable. Run step 2 again.'
    who = saved.get('email', '?')
    if saved.get('remember'):
        return 'Mail: set up for ' + who + '; password saved in the Windows password manager.'
    return 'Mail: set up for ' + who + ' but the password is NOT saved, so Send will ask for it. Run step 2 again.'


def find_cli():
    override = SETTINGS['paths'].get('cli', '').strip() or os.environ.get('FDB_CLI')
    if override and Path(override).is_file():
        return [override]
    here = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
    candidates = [here / EXE, Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs' / 'FuckDataBrokers' / EXE]
    for c in candidates:
        if c.is_file():
            return [str(c)]
    on_path = shutil.which(EXE) or shutil.which('fuck-data-brokers')  # last: may be an older pip install
    return [on_path] if on_path else None


def bundled_commands():
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    return json.loads((base / 'fdb_commands.json').read_text(encoding='utf-8'))


def cli_env():
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', NO_COLOR='1', TERM='dumb')
    data_dir = SETTINGS['paths'].get('data_dir', '').strip()
    if data_dir:
        env['FDB_HOME'] = data_dir
    return env


class Runner:
    """One CLI process at a time: output goes to a queue, answers go to its stdin."""

    def __init__(self, cli):
        self.cli, self.proc, self.out = cli, None, queue.Queue()

    @property
    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self, args):
        self.proc = subprocess.Popen(self.cli + list(args), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, env=cli_env(), creationflags=HIDDEN, cwd=str(Path.home()))
        threading.Thread(target=self._pump, args=(self.proc,), daemon=True).start()

    def _pump(self, proc):
        while True:
            chunk = proc.stdout.read1(4096) if hasattr(proc.stdout, 'read1') else proc.stdout.read(1)
            if not chunk:
                break
            self.out.put((proc, chunk.decode('utf-8', 'replace')))
        self.out.put((proc, None))  # tagged with its process, so a late end-of-output never ends a newer run

    def send(self, text):
        try:
            self.proc.stdin.write((text + '\n').encode('utf-8'))
            self.proc.stdin.flush()
        except (OSError, ValueError):
            pass

    def stop(self):
        """Kill the process and everything it started. A one-file exe runs its real work in a child process, and that child
        keeps the output pipe open if only the outer process is ended."""
        if self.running:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/T', '/F', '/PID', str(self.proc.pid)], capture_output=True,
                               stdin=subprocess.DEVNULL, creationflags=HIDDEN)
            else:
                self.proc.terminate()


ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP)
        try:
            self.iconbitmap(str(resource('app.ico')))
        except tk.TclError:
            pass
        width = min(980, self.winfo_screenwidth() - 80)
        height = min(720, self.winfo_screenheight() - 140)  # leave room for the taskbar and title bar
        self.geometry(f'{width}x{height}+20+20')
        self.minsize(min(760, width), min(520, height))
        cli = find_cli()
        if not cli:
            messagebox.showerror(APP, f'Cannot find {EXE}.\nKeep it in the same folder as this program, or reinstall.')
            sys.exit(1)
        self.cli, self.runner = cli, Runner(cli)
        self.pending_note = ''
        self.commands = self.load_commands()
        self.last_output = time.time()
        self.tail = ''
        self.prompting = False
        self.active = False       # a run has started and has not been finished yet
        self.exit_seen = None     # when we first noticed the process had exited
        self.current = None
        self.fields = {}
        self.build()
        if self.pending_note:
            self.note(self.pending_note)
        self.note('Using ' + ' '.join(self.cli) + chr(10))
        self.after(80, self.poll)
        self.refresh_status()

    # ---- loading -----------------------------------------------------------------------------------------------
    def load_commands(self):
        try:
            done = subprocess.run(self.cli + ['--dump-commands'], capture_output=True, stdin=subprocess.DEVNULL,
                                  timeout=60, creationflags=HIDDEN, env=cli_env(), cwd=str(Path.home()))
            try:
                data = json.loads(done.stdout.decode('utf-8', 'replace'))
            except ValueError:
                raise RuntimeError(f'exit code {done.returncode}; ' + (done.stderr.decode('utf-8', 'replace').strip()[-400:]
                                                                      or 'no output. Is this the newest fuck-data-brokers.exe?'))
            return [c for c in data if c['name'] not in LEFT_OUT]
        except Exception as problem:
            messagebox.showwarning(APP, 'Could not read the command list from the tool, so "All commands" is limited.\n\n' + str(problem))
            return []

    # ---- layout ------------------------------------------------------------------------------------------------
    def build(self):
        style = ttk.Style(self)
        if 'vista' in style.theme_names():
            style.theme_use('vista')
        style.configure('Step.TButton', padding=(10, 6))
        style.configure('Head.TLabel', font=('Segoe UI', 14, 'bold'))
        style.configure('Hint.TLabel', foreground='#555555')

        panes = ttk.PanedWindow(self, orient='vertical')
        panes.pack(fill='both', expand=True)
        top = ttk.Frame(panes)
        panes.add(top, weight=3)

        book = self.book = ttk.Notebook(top)
        book.pack(fill='both', expand=True, padx=8, pady=(8, 0))
        self.home = ttk.Frame(book, padding=12)
        self.adv = ttk.Frame(book, padding=8)
        book.add(self.home, text='  Home  ')
        book.add(self.adv, text='  All commands  ')
        self.help_tab = ttk.Frame(book, padding=12)
        book.add(self.help_tab, text='  Help  ')
        self.build_home()
        self.build_advanced()
        self.build_help()

        bottom = ttk.Frame(panes)
        panes.add(bottom, weight=2)
        head = ttk.Frame(bottom)
        head.pack(fill='x', padx=8, pady=(6, 0))
        self.state = ttk.Label(head, text='Ready', style='Hint.TLabel')
        self.state.pack(side='left')
        self.stop_btn = ttk.Button(head, text='Stop', command=self.stop_clicked, state='disabled')
        self.stop_btn.pack(side='right')
        ttk.Button(head, text='Clear', command=self.clear).pack(side='right', padx=4)
        ttk.Button(head, text='Copy output', command=self.copy_output).pack(side='right')
        # The answer row sits above the log so it can never fall off the bottom of a small screen.
        row = ttk.Frame(bottom)
        row.pack(fill='x', padx=8, pady=(4, 0))
        self.log = scrolledtext.ScrolledText(bottom, height=12, wrap='word', font=('Consolas', 10), state='disabled')
        self.log.pack(fill='both', expand=True, padx=8, pady=(4, 8))
        self.log.tag_configure('you', foreground='#0b5cad')
        self.log.tag_configure('note', foreground='#777777')
        self.log.tag_configure('error', foreground='#b00020')
        self.ans_label = ttk.Label(row, text='Answer:')
        self.ans_label.pack(side='left')
        self.ans_var = tk.StringVar()
        self.ans = ttk.Entry(row, textvariable=self.ans_var, state='disabled')
        self.ans.pack(side='left', fill='x', expand=True, padx=6)
        add_edit_menu(self.ans)
        self.ans.bind('<Return>', lambda _e: self.answer())
        self.ans_btn = ttk.Button(row, text='Send answer', command=self.answer, state='disabled')
        self.ans_btn.pack(side='left')

    def build_home(self):
        ttk.Label(self.home, text='What to do next', style='Head.TLabel').pack(anchor='w')
        ttk.Label(self.home, text='Unofficial wrapper. Based on f-ck_data_brokers by gary23w.', style='Hint.TLabel').pack(anchor='w')
        ttk.Label(self.home, text='Work down the list. Steps with options open a form; the others run at once. Output and questions appear below.',
                  style='Hint.TLabel').pack(anchor='w', pady=(0, 8))
        grid = ttk.Frame(self.home)
        grid.pack(fill='x')
        self.step_buttons = []
        self.step_info = {}
        for i, (num, label, cmd, args, hint) in enumerate(STEPS):
            b = ttk.Button(grid, text=self.step_text(num, label, False), style='Step.TButton', width=32,
                           command=lambda c=cmd, a=args: self.step(c, a))
            b.grid(row=i, column=0, sticky='w', pady=3)
            ttk.Label(grid, text=hint, style='Hint.TLabel', wraplength=520, justify='left').grid(row=i, column=1, sticky='w', padx=12)
            Tip(b, hint)
            self.step_buttons.append(b)
            self.step_info[num] = (b, label)
        extra = ttk.Frame(self.home)
        extra.pack(fill='x', pady=(10, 4))
        b = ttk.Button(extra, text='Open the tool\'s own menu', command=lambda: self.run_command(None, []))
        b.pack(side='left')
        self.step_buttons.append(b)
        ttk.Label(self.home, text='Where things stand', style='Head.TLabel').pack(anchor='w', pady=(10, 2))
        self.summary = scrolledtext.ScrolledText(self.home, height=8, wrap='word', font=('Consolas', 9), state='disabled')
        self.summary.pack(fill='both', expand=True)
        bar = ttk.Frame(self.home)
        bar.pack(fill='x', pady=(4, 0))
        ttk.Button(bar, text='Settings...', command=self.open_settings).pack(side='left')
        ttk.Button(bar, text='About', command=self.open_about).pack(side='left', padx=6)
        ttk.Button(bar, text='Help', command=lambda: self.book.select(self.help_tab)).pack(side='left')
        ttk.Button(bar, text='Refresh', command=self.refresh_status).pack(side='right')

    @staticmethod
    def step_text(num, label, done):
        return ('\u2713  ' if done else '     ') + f'{num}.  {label}'

    def apply_marks(self, data):
        """Tick the steps that look finished, from the tool's status data and the mail status."""
        states = [str(k).lower() for k in (data.get('by_state') or {})]
        done = {'1': bool(data.get('you')), '2': 'password saved' in mail_status(),
                '3': (data.get('brokers_known') or 0) > 0, '4': (data.get('requests') or 0) > 0,
                '5': any(k.startswith('sent') or 'done' in k for k in states)}
        for num, (button, label) in self.step_info.items():
            button.config(text=self.step_text(num, label, done.get(num, False)))

    def build_advanced(self):
        left = ttk.Frame(self.adv)
        left.pack(side='left', fill='y')
        self.cmd_list = tk.Listbox(left, width=16, exportselection=False, activestyle='none')
        self.cmd_list.pack(side='left', fill='y')
        sb = ttk.Scrollbar(left, command=self.cmd_list.yview)
        sb.pack(side='left', fill='y')
        self.cmd_list.config(yscrollcommand=sb.set)
        for c in self.commands:
            self.cmd_list.insert('end', c['name'])
        self.cmd_list.bind('<<ListboxSelect>>', lambda _e: self.select_command())
        self.form = ttk.Frame(self.adv, padding=(12, 0, 0, 0))
        self.form.pack(side='left', fill='both', expand=True)
        ttk.Label(self.form, text='Pick a command on the left.', style='Hint.TLabel').pack(anchor='w')

    def build_help(self):
        box = scrolledtext.ScrolledText(self.help_tab, wrap='word', font=('Segoe UI', 10), padx=8, pady=6, height=10)
        box.pack(fill='both', expand=True)
        box.tag_configure('h', font=('Segoe UI', 12, 'bold'), spacing1=10, spacing3=2)
        box.tag_configure('p', spacing3=4)
        for tag, text in HELP:
            box.insert('end', text + '\n', tag)
        box.config(state='disabled')
        bar = ttk.Frame(self.help_tab)
        bar.pack(fill='x', pady=(8, 0))
        ttk.Button(bar, text='Open data folder', command=self.open_data_folder).pack(side='left')
        ttk.Label(bar, text=str(data_folder()), style='Hint.TLabel').pack(side='left', padx=8)

    def open_data_folder(self):
        folder = data_folder()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
        except OSError as problem:
            messagebox.showwarning(APP, 'Could not open ' + str(folder) + '\n\n' + str(problem))

    # ---- advanced forms ----------------------------------------------------------------------------------------
    def select_command(self):
        sel = self.cmd_list.curselection()
        if not sel:
            return
        cmd = self.commands[sel[0]]
        self.current = cmd
        for w in self.form.winfo_children():
            w.destroy()
        self.fields = {}
        ttk.Label(self.form, text=cmd['name'], style='Head.TLabel').pack(anchor='w')
        ttk.Label(self.form, text=PLAIN.get(cmd['name'], cmd['help']), wraplength=620, style='Hint.TLabel', justify='left').pack(anchor='w', pady=(0, 8))
        for arg in cmd['args']:
            if cmd['name'] == 'setup' and arg['flag'] == '--remember':
                continue  # Save always remembers; see form_args
            self.add_field(arg)
        if cmd['name'] == 'setup':
            ttk.Label(self.form, text='Save stores a chosen mail provider\'s password in the Windows Credential Manager (never in a file).',
                      style='Hint.TLabel', wraplength=620, justify='left').pack(anchor='w', pady=(6, 0))
        self.run_btn = ttk.Button(self.form, text='Save' if cmd['name'] == 'setup' else 'Run', command=self.run_form)
        self.run_btn.pack(anchor='w', pady=10)
        self.sync_buttons()

    def add_field(self, arg):
        row = ttk.Frame(self.form)
        row.pack(fill='x', pady=3)
        name = arg['flag'].lstrip('-')
        if arg['action'] == 'store_true':
            var = tk.BooleanVar()
            ttk.Checkbutton(row, text=arg['flag'], variable=var).pack(side='left')
            if arg['help']:
                ttk.Label(row, text=arg['help'], style='Hint.TLabel', wraplength=480, justify='left').pack(side='left', padx=8)
            self.fields[arg['flag']] = ('bool', var, arg)
            return
        label = (name if arg['positional'] else arg['flag']) + ('' if not arg['positional'] or arg['nargs'] in ('?', '*') else ' *')
        ttk.Label(row, text=label, width=14).pack(side='left')
        count = 2 if arg['nargs'] == 2 else 1
        vars_ = []
        for _ in range(count):
            var = tk.StringVar(value='' if arg['default'] in (None, []) else str(arg['default']) if arg['type'] == 'int' else '')
            if arg['choices']:
                w = ttk.Combobox(row, textvariable=var, values=[''] + list(arg['choices']), state='readonly', width=20)
            else:
                w = ttk.Entry(row, textvariable=var, width=34 if count == 1 else 16)
                add_edit_menu(w)
            w.pack(side='left', padx=(0, 4))
            vars_.append(var)
        hint = arg['help'] or (f"{arg['metavar']}" if arg['metavar'] else '')
        if arg['nargs'] in ('+', '*') or arg['action'] == 'append':
            hint = (hint + ' ' if hint else '') + '(several: separate with spaces)'
        if hint:
            ttk.Label(row, text=hint, style='Hint.TLabel', wraplength=420, justify='left').pack(side='left', padx=8)
        self.fields[arg['flag']] = ('text', vars_, arg)

    def form_args(self):
        argv = [self.current['name']]
        for flag, (kind, var, arg) in self.fields.items():
            if kind == 'bool':
                if var.get():
                    argv.append(flag)
                continue
            values = [v.get().strip() for v in var]
            if arg['positional']:
                if not values[0]:
                    if arg['nargs'] in ('?', '*'):
                        continue
                    raise ValueError(f"'{flag}' is needed.")
                argv.extend(values[0].split() if arg['nargs'] in ('+', '*') else [values[0]])
            else:
                if not any(values):
                    continue
                if arg['default'] is not None and values[0] == str(arg['default']) and arg['type'] == 'int':
                    continue
                if arg['nargs'] == 2 and not all(values):
                    raise ValueError(f"'{flag}' needs both values.")
                if arg['action'] == 'append':
                    for item in values[0].split():
                        argv.extend([flag, item])
                else:
                    argv.append(flag)
                    argv.extend(values)
        if self.current['name'] == 'setup' and '--mail' in argv and '--simplelogin' in argv:
            raise ValueError('Set up the mail provider and SimpleLogin separately: clear one of the two fields.')
        if self.current['name'] == 'setup' and '--mail' in argv:
            provider = argv[argv.index('--mail') + 1]
            if provider != 'clear' and '--remember' not in argv:
                argv.append('--remember')  # Save: keep the password in the Windows Credential Manager
        return argv

    def run_form(self):
        try:
            argv = self.form_args()
        except ValueError as problem:
            messagebox.showwarning(APP, str(problem))
            return
        self.launch(argv)

    # ---- running -----------------------------------------------------------------------------------------------
    def step(self, cmd, args):
        """A step that takes options opens its form; one that takes none just runs."""
        info = next((c for c in self.commands if c['name'] == cmd), None)
        if info and info['args'] and not args and cmd not in DIRECT:
            self.book.select(self.adv)
            index = self.commands.index(info)
            self.cmd_list.selection_clear(0, 'end')
            self.cmd_list.selection_set(index)
            self.cmd_list.see(index)
            self.select_command()
        else:
            self.run_command(cmd, args)

    def run_command(self, cmd, args):
        self.launch(([cmd] if cmd else []) + list(args))

    def launch(self, argv):
        if self.runner.running:
            return
        name = argv[0] if argv else ''
        risky = dict(RISKY) if SETTINGS['behavior'].getboolean('confirm_send', True) else {}
        warn = risky.get(name) or (('This also sends your drafts.' if SETTINGS['behavior'].getboolean('confirm_send', True) and name == 'auto' and '--send' in argv else None))
        if name in ('send', 'auto') and (name == 'send' or '--send' in argv) and 'password saved' not in mail_status():
            warn = (warn + '\n\n' if warn else '') + mail_status()
        if warn and not messagebox.askyesno(APP, warn + '\n\nContinue?', icon='warning'):
            return
        self.note('\n$ ' + ' '.join(['fuck-data-brokers'] + argv) + '\n')
        try:
            self.runner.start(argv)
        except OSError as problem:
            self.note(f'Could not start the tool: {problem}\n')
            return
        self.last_argv = list(argv)
        self.active, self.exit_seen = True, None
        self.tail, self.prompting, self.last_output = '', False, time.time()
        self.state.config(text='Running...')
        self.sync_buttons()
        self.unlock_answer()

    def unlock_answer(self):
        """The answer box is usable the whole time a command runs, so a prompt that is not recognised cannot lock you out."""
        self.secret = False
        self.ans.config(state='normal', show='')
        self.ans_btn.config(state='normal')
        self.ans.focus_set()

    def sync_buttons(self):
        busy = self.runner.running
        for b in self.step_buttons:
            b.config(state='disabled' if busy else 'normal')
        if getattr(self, 'run_btn', None) and self.run_btn.winfo_exists():
            self.run_btn.config(state='disabled' if busy else 'normal')
        self.stop_btn.config(state='normal' if busy else 'disabled')

    def poll(self):
        got = False
        while True:
            try:
                proc, chunk = self.runner.out.get_nowait()
            except queue.Empty:
                break
            if proc is not self.runner.proc or not self.active:
                continue  # output from a run that was already finished
            if chunk is None:
                self.finished()
                continue
            got = True
            text = ANSI.sub('', chunk).replace('\r\n', '\n').replace('\r', '\n')
            self.append(text)
            self.tail = (self.tail + text)[-300:]
            self.prompting = False
            self.last_output = time.time()
            if self.runner.running and not self.tail.endswith('\n') and SECRET.search(self.tail.rsplit('\n', 1)[-1]):
                self.secret = True
                self.ans.config(show='*')  # mask at once, before the prompt is even recognised
        if self.runner.running and not got and not self.prompting and self.tail and not self.tail.endswith('\n') \
                and time.time() - self.last_output > 0.45:
            self.prompting = True
            last_line = self.tail.rsplit('\n', 1)[-1]
            self.ask(last_line)
        # Safety net: the process has exited but its output pipe never closed (something it started still holds it).
        if self.active and self.runner.proc is not None and self.runner.proc.poll() is not None:
            if self.exit_seen is None:
                self.exit_seen = time.time()
            elif time.time() - self.exit_seen > 1.5 and self.runner.out.empty():
                self.finished()
        self.after(80, self.poll)

    def stop_clicked(self):
        self.runner.stop()
        if self.active:
            self.note('\n[stopped]\n')
            self.finished()

    def ask(self, prompt):
        standard = SECURITY_PROMPT.search(prompt)
        if standard and not SETTINGS['behavior'].getboolean('ask_mail_security', False):
            # Most people do not know starttls from ssl; the tool's default follows the port and is right for normal providers.
            self.runner.send('')
            self.append(standard.group(1) + ' (standard)\n', 'you')
            self.tail, self.prompting, self.last_output = '', False, time.time()
            return
        secret = bool(SECRET.search(prompt))
        self.ans.config(state='normal', show='*' if secret else '')
        self.ans_btn.config(state='normal')
        self.ans_label.config(text=(prompt.strip()[:40] + ':') if prompt.strip() else 'Answer:')
        self.state.config(text='Waiting for your answer')
        self.ans.focus_set()
        self.secret = secret

    def answer(self):
        if not self.runner.running:
            return
        text = self.ans_var.get()
        self.runner.send(text)
        self.append(('*' * len(text) if self.secret else text) + '\n', 'you')
        self.ans_var.set('')
        self.tail, self.prompting = '', False
        self.last_output = time.time()
        self.secret = False
        self.ans.config(show='')
        self.ans_label.config(text='Answer:')
        self.state.config(text='Running...')

    def lock_answer(self):
        self.ans.config(state='disabled', show='')
        self.ans_btn.config(state='disabled')
        self.ans_label.config(text='Answer:')

    def finished(self):
        if not self.active:
            return
        self.active, self.exit_seen = False, None
        code = self.runner.proc.poll() if self.runner.proc else None
        if code is None and self.runner.proc:
            try:
                code = self.runner.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                code = 'unknown'
        self.note(f'\n[finished, exit code {code}]\n')
        argv = getattr(self, 'last_argv', [])
        if argv[:1] == ['setup'] and '--mail' in argv:
            self.note(mail_status() + '\n')
        self.prompting = False
        self.tail = ''
        self.lock_answer()
        self.state.config(text='Ready')
        self.sync_buttons()
        self.refresh_status()

    # ---- about dialog ------------------------------------------------------------------------------------------
    def open_about(self):
        try:
            done = subprocess.run(self.cli + ['--version'], capture_output=True, stdin=subprocess.DEVNULL, timeout=30,
                                  creationflags=HIDDEN, env=cli_env(), cwd=str(Path.home()))
            version = done.stdout.decode('utf-8', 'replace').strip() or 'unknown'
        except Exception:
            version = 'unknown'
        win = tk.Toplevel(self)
        win.title('About ' + APP)
        win.transient(self)
        win.resizable(False, False)
        body = ttk.Frame(win, padding=16)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=APP, style='Head.TLabel').pack(anchor='w')
        ttk.Label(body, text='An unofficial Windows installer and window for the command line tool below.\n'
                             'Not made, endorsed or supported by its original developers.', justify='left').pack(anchor='w', pady=(2, 10))
        for label, value in (('Original project', 'f-ck_data_brokers'), ('Original author', 'gary23w and contributors'),
                             ('Bundled tool', version), ('License', 'MIT (copyright The fuck_data_brokers contributors)')):
            line = ttk.Frame(body)
            line.pack(fill='x', pady=1)
            ttk.Label(line, text=label + ':', width=16).pack(side='left')
            ttk.Label(line, text=value).pack(side='left')
        link = ttk.Label(body, text=UPSTREAM_URL, foreground='#0b5cad', cursor='hand2')
        link.pack(anchor='w', pady=(8, 0))
        link.bind('<Button-1>', lambda _e: webbrowser.open(UPSTREAM_URL))
        here = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
        licence = here / 'LICENSE-upstream.txt'
        row = ttk.Frame(body)
        row.pack(fill='x', pady=(12, 0))
        if licence.is_file():
            ttk.Button(row, text='Open license', command=lambda: os.startfile(str(licence))).pack(side='left')
        ttk.Button(row, text='Close', command=win.destroy).pack(side='right')
        win.grab_set()

    # ---- settings dialog ---------------------------------------------------------------------------------------
    def open_settings(self):
        win = tk.Toplevel(self)
        win.title('Settings')
        win.transient(self)
        win.resizable(False, False)
        body = ttk.Frame(win, padding=16)
        body.pack(fill='both', expand=True)
        data_var = tk.StringVar(value=SETTINGS['paths'].get('data_dir', ''))
        cli_var = tk.StringVar(value=SETTINGS['paths'].get('cli', ''))
        send_var = tk.BooleanVar(value=SETTINGS['behavior'].getboolean('confirm_send', True))
        for r, (label, var, hint) in enumerate([
                ('Data folder', data_var, 'Where your records live. Blank = default (' + str(Path.home() / '.fuck_data_brokers') + ').'),
                ('Tool (exe)', cli_var, 'Blank = find fuck-data-brokers.exe automatically.')]):
            ttk.Label(body, text=label).grid(row=2 * r, column=0, sticky='w', pady=(6, 0))
            entry = ttk.Entry(body, textvariable=var, width=60)
            entry.grid(row=2 * r, column=1, padx=6, pady=(6, 0))
            add_edit_menu(entry)
            ttk.Label(body, text=hint, style='Hint.TLabel').grid(row=2 * r + 1, column=1, sticky='w', padx=6)
        ttk.Checkbutton(body, text='Ask before sending drafts', variable=send_var).grid(row=4, column=1, sticky='w', pady=(8, 0), padx=6)
        sec_var = tk.BooleanVar(value=SETTINGS['behavior'].getboolean('ask_mail_security', False))
        ttk.Checkbutton(body, text='Ask me about mail security (starttls / ssl) - advanced', variable=sec_var).grid(
            row=5, column=1, sticky='w', pady=(0, 8), padx=6)
        ttk.Label(body, text='Saved to ' + str(settings_path()) + '\nNo passwords here: mail passwords stay in the Windows password manager.',
                  style='Hint.TLabel', justify='left').grid(row=6, column=0, columnspan=2, sticky='w', pady=(4, 8))

        def save():
            data_dir, cli = data_var.get().strip(), cli_var.get().strip()
            if data_dir and (not Path(data_dir).is_absolute() or '..' in Path(data_dir).parts):
                messagebox.showwarning(APP, 'Give the data folder as a full path without "..".', parent=win)
                return
            if cli and not Path(cli).is_file():
                messagebox.showwarning(APP, 'That tool path does not exist.', parent=win)
                return
            SETTINGS['paths']['data_dir'], SETTINGS['paths']['cli'] = data_dir, cli
            SETTINGS['behavior']['confirm_send'] = 'yes' if send_var.get() else 'no'
            SETTINGS['behavior']['ask_mail_security'] = 'yes' if sec_var.get() else 'no'
            try:
                save_settings(SETTINGS)
            except OSError as problem:
                messagebox.showerror(APP, 'Could not save: ' + str(problem), parent=win)
                return
            if cli:
                self.cli, self.runner.cli = [cli], [cli]
            win.destroy()
            self.note('Settings saved. ' + ('Data folder: ' + data_dir if data_dir else 'Using the default data folder.') + chr(10))
            self.refresh_status()
        row = ttk.Frame(body)
        row.grid(row=7, column=0, columnspan=2, sticky='e')
        ttk.Button(row, text='Cancel', command=win.destroy).pack(side='right', padx=4)
        ttk.Button(row, text='Save', command=save).pack(side='right')
        win.grab_set()

    # ---- log ---------------------------------------------------------------------------------------------------
    def copy_output(self):
        self.clipboard_clear()
        self.clipboard_append(self.log.get('1.0', 'end').rstrip('\n'))
        self.state.config(text='Output copied')

    def append(self, text, tag=None):
        self.log.config(state='normal')
        if tag is None:
            for line in text.splitlines(keepends=True):
                self.log.insert('end', line, 'error' if ERROR_LINE.search(line) else None)
        else:
            self.log.insert('end', text, tag)
        self.log.see('end')
        self.log.config(state='disabled')

    def note(self, text):
        self.append(text, 'note')

    def clear(self):
        self.log.config(state='normal')
        self.log.delete('1.0', 'end')
        self.log.config(state='disabled')

    # ---- status ------------------------------------------------------------------------------------------------
    def refresh_status(self):
        if self.runner.running:
            return

        def work():
            try:
                done = subprocess.run(self.cli + ['status'], capture_output=True, stdin=subprocess.DEVNULL, timeout=60,
                                      creationflags=HIDDEN, env=cli_env(), cwd=str(Path.home()))
                text = ANSI.sub('', done.stdout.decode('utf-8', 'replace')).strip() or '(no status yet)'
            except Exception as problem:
                text = 'Could not read the status: ' + str(problem)
            self.after(0, lambda: self.show_summary(text))
        threading.Thread(target=work, daemon=True).start()

    def show_summary(self, text):
        try:
            data = json.loads(text)
            self.apply_marks(data)
            lines = []
            for k, v in data.items():
                lines.append(f'{k.replace("_", " ")}: ' + (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)))
            text = '\n'.join(lines)
        except (ValueError, AttributeError):
            pass
        text = mail_status() + '\n\n' + text
        self.summary.config(state='normal')
        self.summary.delete('1.0', 'end')
        self.summary.insert('end', text)
        self.summary.config(state='disabled')


def main():
    app = App()

    def close():
        app.runner.stop()
        app.destroy()
    app.protocol('WM_DELETE_WINDOW', close)
    app.mainloop()


if __name__ == '__main__':
    main()
