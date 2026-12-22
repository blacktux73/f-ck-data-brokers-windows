# Roadmap: Fuck Data Brokers installer and GUI

This project wraps an existing open-source tool (the CLI) in a Windows installer and a Tkinter GUI.
Status of today's work: installer, GUI, mail-setup step and `fdb.ini` settings are done. Below is what comes next.

## 1. Give credit to the original developer
The CLI is not our work. It is the `f-ck_data_brokers` project by gary23w and contributors
(https://github.com/gary23w/f-ck_data_brokers), released under the MIT licence.
- [x] Add an **About** dialog in the GUI: project name, original author, repository link, licence, and the version of the bundled CLI.
- [x] Ship the upstream **LICENSE** file with the installer and install it next to the exes. The MIT licence requires the
      copyright and permission notice to travel with copies, so this is an obligation, not only courtesy.
- [x] Show "Based on f-ck_data_brokers by gary23w" on the Home tab and in the installer's final message.
- [x] Add a README to this project saying plainly that it is an unofficial wrapper, and linking upstream.
- [x] Check the upstream author's preferred credit wording (README, `policy.md`) before finalising the text. (Checked: upstream has no credit wording; its policy.md only asks to keep LICENSE with copies.)

## 2. Document more inside the GUI
- [x] A **Help** tab or button: what each Home step does, the order to follow, and what "sent", "reply" and "chase" mean.
- [x] Plain-language text under each command in "All commands" (today it shows the CLI's one-line help only).
- [x] Explain where your data lives (`~\.fuck_data_brokers`), where the password is stored (Windows password manager) and what Settings changes.
- [x] A short "first run" walkthrough: details, then mail, then list, then letters, then send.
- [x] Tooltips on the Home step buttons, and a link to open the data folder.
- [x] Explain Gmail specifics: app password needed, 2-step verification must be on.

## 3. Polish the GUI
- [x] Consistent spacing, and a proper app icon (colour scheme left as is) (also for the exe and shortcuts).
- [x] Larger step buttons with status marks (done / not done) driven by the `status` data.
- [x] Nicer output pane: colour for errors, a "Copy output" button (prompts already blue; monospace already).
- [ ] Dark mode, if Tkinter theming allows it cleanly (consider a theme such as sv-ttk, adds a dependency).
- [x] Keep it dependency-free if possible; if not, re-check exe size and antivirus false positives.

## 4. Fix buttons staying greyed out after a click
Symptom: after clicking a button, the step buttons and Run stay disabled.
Not yet reproduced or diagnosed. Where to look:
- `sync_buttons()` disables everything while a command runs; `finished()` re-enables only when the output reader sees end-of-stream.
  If the child process ends but something keeps its output pipe open (or the process is left waiting for input), `finished()` never runs.
- The answer bar only unlocks when a prompt is detected after 0.45 s of silence. A prompt that ends in a newline is missed.
- Process start failures return early and may leave buttons disabled.
- [x] Reproduce with each step, note which one leaves buttons disabled.
- [x] Make `finished()` depend on process exit (poll the process), not only on the pipe closing.
- [x] Add a visible **Stop** that always works, and a safety re-enable after the process exits.
- [x] Add a test that clicks each step and asserts the buttons come back.

## 5. Code-sign the exes and installer
Problem: the exes and `FuckDataBrokers-Setup.exe` are unsigned, so Windows SmartScreen warns on download and run, and PyInstaller
one-file exes are also prone to antivirus false positives.

Research (2026-12-21, from vendor and third-party pages; confirm prices on each vendor's own site before buying):
| Option | Cost | Notes |
|---|---|---|
| Azure Artifact Signing (Microsoft) | Basic $9.99/month (about $120/yr), 5,000 signatures; billing starts when the account is created | Individuals in the US and Canada can use it. Needs a paid pay-as-you-go Azure subscription; legal name and address must match your government ID; validation takes a few business days. No EV. |
| OV certificate (SSL.com, Sectigo, DigiCert) | From about $129/yr; some vendors much higher (DigiCert about $696 in one listing); a hardware token or cloud signing can be extra (about $379 for a token in one source) | Works for anyone who passes validation; more cost and hassle than Azure. |
| EV certificate | About $349 to $669/yr | Not worth it here: sources say EV no longer gives instant SmartScreen trust (older guides claiming otherwise are out of date). |
| SignPath Foundation | Free | Only for public, OSI-licensed open-source projects with multi-factor authentication, and the project must publish a signing policy with their credit line. The wrapper is not published and has no licence yet. Check their terms first. |
| Self-signed | Free | Does not remove the warning for other people. Testing only. |

Notes: signing does not clear SmartScreen on day one; OV and EV files build reputation the same way, over time. With individual
validation the publisher name on the exe is Keith's legal name; showing Honor Bound Vet Inc. would need organisation validation
(not researched).

Recommendation: wait until the installer is handed to other people. Then use Azure Artifact Signing if a legal-name publisher is
acceptable. If the wrapper is ever published as open source, use SignPath instead (free).

- [x] Research options and prices (above).
- [ ] Decide whether and when to sign, and which publisher name to show (legal name or Honor Bound Vet Inc.).
- [ ] Sign all three files after the build: `fuck-data-brokers.exe`, `fuck-data-brokers-gui.exe`, `FuckDataBrokers-Setup.exe`
      (signtool, with a timestamp so signatures outlive the certificate). Sign the exes before the installer packs them.
- [ ] Add a signing step to `build_all.ps1` that is skipped when no certificate is configured, and keep the certificate and
      its credentials out of git and out of this folder.
- [ ] Re-check antivirus false positives on the signed build (for example upload to a multi-engine scanner).

## Other ideas
- [x] A proper installer (Inno Setup) with a real wizard, instead of IExpress. Done: `installer.iss`; `build_all.ps1 -LegacyInstaller` still builds the old IExpress one.
- Keep the bundled `fdb_commands.json` in sync when the upstream CLI changes.
