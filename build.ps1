# Baut Kulturspiel als eigenstaendige Windows-.exe (eine einzige Datei).
#
# Voraussetzung (einmalig):  pip install pyinstaller
# Aufruf:                    ./build.ps1
# Ergebnis:                  dist\Kulturspiel.exe   <-- diese eine Datei verschicken
#
# Es werden keine externen Assets gebuendelt, weil das Spiel alle Schriften ueber
# pygame.font.SysFont('arial', ...) bezieht und alles andere prozedural zeichnet.
#
# Es landen AUSSERDEM keine Spieldaten in der .exe: highscores.txt, seen_popups.txt,
# settings.json und der saves-Ordner werden nicht gebuendelt (PyInstaller nimmt nur
# importierte Module). Bei jedem Spieler entstehen sie frisch und leer unter
# %APPDATA%\Kulturspiel  ->  keine fremden Highscores, kein gesehenes Tutorial.
# Debug-Schalter sind in der .exe per config.py-Frozen-Guard erzwungen aus.
#
# Der Ordner _dev\ (Tests, Probes, export_pdf, PDF) wird ignoriert, weil ihn
# nichts aus kulturspiel.py importiert.

$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

# PyInstaller vorhanden? (Aufruf ueber 'python -m', damit PATH egal ist.)
python -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "PyInstaller fehlt. Bitte zuerst ausfuehren:  pip install pyinstaller" -ForegroundColor Yellow
    exit 1
}

python -m PyInstaller `
    --onefile `
    --windowed `
    --name Kulturspiel `
    --noconfirm `
    kulturspiel.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Fertig -> dist\Kulturspiel.exe (diese Datei verschicken)" -ForegroundColor Green
} else {
    Write-Host "Build fehlgeschlagen (Exit $LASTEXITCODE)." -ForegroundColor Red
    exit $LASTEXITCODE
}
