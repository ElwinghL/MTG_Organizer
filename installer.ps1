# Installation (Windows PowerShell) : crée .venv\ à la racine du dépôt et y installe requirements.txt.
# Relançable : met à jour les paquets d'un venv existant.
# Si l'exécution des scripts est bloquée : powershell -ExecutionPolicy Bypass -File installer.ps1
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

# Les commandes externes n'arrêtent pas le script en cas d'échec : leur code de sortie est vérifié ici.
function Invoke-Etape([string]$Message, [scriptblock]$Commande) {
    & $Commande
    if ($LASTEXITCODE -ne 0) { Write-Error $Message }
}

# Le lanceur py (installateur python.org) est préféré : "python" peut n'être que le raccourci du Microsoft Store.
if (Get-Command py -ErrorAction SilentlyContinue) {
    $python = @("py", "-3")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $python = @("python")
} else {
    Write-Error "Python 3 introuvable. Installez-le depuis https://www.python.org/downloads/ (cochez « Add python.exe to PATH »), puis relancez."
}
$exe = $python[0]
$opts = @($python | Select-Object -Skip 1)

# PowerShell 5.1 en mode Stop arrête le script sur le stderr redirigé d'une commande externe : le message clair ne s'afficherait pas.
$ErrorActionPreference = "Continue"
& $exe @opts -c "import sys, venv, ensurepip; sys.exit(sys.version_info[0] != 3)" 2>$null
$ErrorActionPreference = "Stop"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Python 3 avec le module venv est introuvable (le raccourci Microsoft Store ne suffit pas). Installez Python depuis https://www.python.org/downloads/, puis relancez."
}

$vpy = Join-Path ".venv" "Scripts\python.exe"
if (-not (Test-Path $vpy)) {
    Write-Host "Création du venv dans .venv\ ..."
    Invoke-Etape "Création du venv impossible." { & $exe @opts -m venv .venv }
}
Write-Host "Installation des paquets (requirements.txt) ..."
Invoke-Etape "Mise à jour de pip impossible." { & $vpy -m pip install --upgrade pip }
Invoke-Etape "Installation des paquets impossible." { & $vpy -m pip install --upgrade -r requirements.txt }

Write-Host ""
Write-Host "Installation terminée. Lancement :"
Write-Host "    .venv\Scripts\python.exe lanceur.py"
