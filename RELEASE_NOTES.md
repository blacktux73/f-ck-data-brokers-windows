# Fuck Data Brokers for Windows v1.0.0

An **unofficial** Windows installer and point-and-click window for
[f-ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers) by gary23w and contributors.
It writes data-removal requests to data brokers and sends them from your own mailbox. Your details stay on your computer.
This project is not made, endorsed or supported by the original developers. The command line tool inside is theirs (MIT license).

Bundles f-ck_data_brokers **1.0.0**.

## Download

**FuckDataBrokers-Setup.exe** (about 22.8 MB), attached below.

SHA-256: `9b12b8bb2cb91a10737fe507f0cc46ec9e08656aced6a71a5138faa82a471d81`

Check it in PowerShell before running: `Get-FileHash .\FuckDataBrokers-Setup.exe`

## Windows will warn you

The installer is **not code-signed yet**, so Windows SmartScreen may say "Windows protected your PC".
If the SHA-256 above matches, click **More info**, then **Run anyway**. No administrator rights are needed: it installs for your user only.

## What you get

- A setup wizard with the license pages, an install folder choice and optional Desktop shortcut.
- A window with the whole routine in order: your details, mail setup, broker list, letters, send, replies, reminders.
- A Help tab, status ticks on finished steps and a Stop button.
- Your mail password is saved in the Windows Credential Manager, never in a file.
- A normal uninstaller in Apps & features. It asks before deleting your data.

## Gmail and other mail

Gmail needs 2-Step Verification and an **app password** (myaccount.google.com/apppasswords). Paste it into the Answer box when
the tool asks. Yahoo, iCloud and Outlook need an app password too. The Help tab explains the steps.

## Known limits

- Unsigned installer (see above).
- Tested on Windows 11 only.
- Early version: report problems with the installer or window on this repository's issues page.
  Problems with the tool itself belong with the [original project](https://github.com/gary23w/f-ck_data_brokers/issues).

## Licenses

- Installer, window and build scripts: MIT, Copyright (c) 2026 Tux Nation Solutions LLC.
- Bundled tool: MIT, Copyright (c) 2026 The fuck_data_brokers contributors.

Both license texts ship with the installer and sit in the install folder.
