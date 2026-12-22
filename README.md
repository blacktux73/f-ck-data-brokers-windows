# Fuck Data Brokers: Windows installer and GUI

An **unofficial** Windows installer and point-and-click window for
[f-ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers) by gary23w and contributors,
a tool that writes data-removal requests to data brokers and sends them from your own mailbox.

This project is not made, endorsed or supported by the original developers. The command line
tool inside is theirs, released under the MIT license (copyright "The fuck_data_brokers
contributors"). Their license text ships with every copy: `pkg/LICENSE-upstream.txt`.
See `pkg/NOTICE.txt` for the full credit.

## Build

Needs Python, PyInstaller (`pip install pyinstaller`) and the upstream source folder.

    powershell -File build_all.ps1 [-Upstream <path to f-ck_data_brokers>]

Output: `pkg\FuckDataBrokers-Setup.exe` (IExpress installer holding both exes and the license files).

## Layout

- `fdb_gui.py`: the window. It only runs the command line tool and shows its output.
- `entry.py`: entry point for the command line exe.
- `build_all.ps1`, `build_installer.ps1`: build scripts.
- `pkg/`: installer scripts and license files.
- `ROADMAP.md`: what is planned.
