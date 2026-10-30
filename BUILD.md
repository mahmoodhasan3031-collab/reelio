# Building Reelio for Windows

Two steps: build the standalone app with PyInstaller, then wrap it into
an installer with Inno Setup.

## 1. Build the executable (`build.ps1`)

From the project root (`C:\Reelio`), in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

(or right-click `build.ps1` → *Run with PowerShell*).

The script:

1. Activates the project venv (`venv\`).
2. Installs `pyinstaller` into the venv if it is not already there.
3. Runs `pyinstaller Reelio.spec --clean --noconfirm`.

When it finishes, the standalone app is at:

```
dist\Reelio\Reelio.exe
```

The whole `dist\Reelio\` folder is the app — `Reelio.exe` needs the
files next to it (bundled ffmpeg/ffprobe/deno live in
`dist\Reelio\_internal\tools\bin`). Run `Reelio.exe` by double-clicking
it; no Python installation is required on the target machine.

Rebuild any time by re-running the script; `--clean --noconfirm`
removes the previous `build\` and `dist\` output first.

## 2. Build the installer (`installer.iss` with Inno Setup)

1. Download Inno Setup from <https://jrsoftware.org/isdl.php> and
   install it (default options are fine; Inno Setup 6 recommended).
2. Open `installer.iss` in Inno Setup Compiler
   (or run `ISCC.exe installer.iss` from a terminal —
   by default `C:\Program Files (x86)\Inno Setup 6\ISCC.exe`).
3. Compile: *Build → Compile* (F9).

The installer is written next to the script as:

```
Reelio_Setup.exe
```

Run it on any Windows 10/11 machine to install Reelio into
`C:\Program Files\Reelio`, with Start-menu and (optional) desktop
shortcuts, launching the app at the end of setup.

## Notes

- `installer.iss` packages whatever is currently in `dist\Reelio\`, so
  always run `build.ps1` before compiling the installer.
- Tests (`tests/`) and docs are excluded from the bundle by the spec;
  the vendor keygen (`tools\keygen.py`) is a standalone script and is
  not part of the app either.
- The app prompts for a license key on first launch; vendor keys are
  produced with `tools\keygen.py` (see the keygen's own docs).
