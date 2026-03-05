$ErrorActionPreference = "Stop"
Write-Host "Starting Automated Setup for Offline Study Assistant..." -ForegroundColor Cyan

# 1. Install Python packages
Write-Host "Installing Python Requirements..." -ForegroundColor Yellow
pip install -r requirements.txt

# 2. Install Ollama via winget
Write-Host "Installing Ollama..." -ForegroundColor Yellow
if (!(Get-Command "ollama" -ErrorAction SilentlyContinue)) {
    winget install --id Ollama.Ollama --accept-source-agreements --accept-package-agreements --silent
} else {
    Write-Host "Ollama is already installed." -ForegroundColor Green
}

# 3. Install Tesseract OCR via Direct Download
Write-Host "Installing Tesseract OCR..." -ForegroundColor Yellow
$tesseractPath = "C:\Program Files\Tesseract-OCR\tesseract.exe"
if (-not (Test-Path $tesseractPath)) {
    $tesseractUrl = "https://github.com/UB-Mannheim/tesseract/releases/download/v5.4.0.20240606/tesseract-ocr-w64-setup-5.4.0.20240606.exe"
    $tesseractExe = "$env:TEMP\tesseract_installer.exe"
    Write-Host "Downloading Tesseract OCR from GitHub..."
    Invoke-WebRequest -Uri $tesseractUrl -OutFile $tesseractExe
    Write-Host "Installing Tesseract OCR silently..."
    Start-Process -FilePath $tesseractExe -ArgumentList "/SILENT" -Wait -NoNewWindow
} else {
    Write-Host "Tesseract is already installed." -ForegroundColor Green
}

# 4. Download and Install Poppler
Write-Host "Installing Poppler..." -ForegroundColor Yellow
$popplerDir = "C:\poppler"
if (-not (Test-Path "$popplerDir\Library\bin")) {
    $popplerUrl = "https://github.com/oschwartz10612/poppler-windows/releases/download/v24.08.0-0/Release-24.08.0-0.zip"
    $popplerZip = "$env:TEMP\poppler.zip"
    Write-Host "Downloading Poppler from GitHub..."
    Invoke-WebRequest -Uri $popplerUrl -OutFile $popplerZip
    Write-Host "Extracting Poppler..."
    Expand-Archive -Path $popplerZip -DestinationPath "C:\" -Force
    # Rename extracted folder to C:\poppler for simplicity
    $extractedFolder = Get-ChildItem "C:\" -Filter "poppler-*" -Directory | Select-Object -First 1
    if ($extractedFolder) {
        Rename-Item -Path $extractedFolder.FullName -NewName "poppler" -Force
    }
} else {
    Write-Host "Poppler is already installed." -ForegroundColor Green
}

# 5. Update User PATH
Write-Host "Updating User PATH Environment Variable..." -ForegroundColor Yellow
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$pathsToAdd = @("C:\Program Files\Tesseract-OCR", "C:\poppler\Library\bin")
$pathModified = $false

foreach ($p in $pathsToAdd) {
    if ($userPath -notmatch [regex]::Escape($p)) {
        if ($userPath -notmatch ";$") { $userPath += ";" }
        $userPath += $p
        $pathModified = $true
        Write-Host "Added $p to Path."
    }
}

if ($pathModified) {
    [Environment]::SetEnvironmentVariable("Path", $userPath, "User")
    # Also update the current session's path so the rest of the script works
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + $userPath
    Write-Host "Path updated." -ForegroundColor Green
} else {
    Write-Host "Path already contains required directories." -ForegroundColor Green
}

# 6. Pull Llama3 model (this takes time so we do it last)
# We test if ollama is in path now. We might need to restart the shell for it to register, 
# but winget usually installs it into AppData or Program Files which might already be in path or we can call it directly.
Write-Host "Downloading Llama3 Model (this may take a few minutes as it's 4.7GB)..." -ForegroundColor Yellow
# Try to find ollama executable
$ollamaExe = "ollama"
if (Test-Path "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe") {
    $ollamaExe = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
}

try {
    & $ollamaExe pull llama3
    Write-Host "Llama3 model downloaded successfully!" -ForegroundColor Green
} catch {
    Write-Host "Failed to pull Llama3 model automatically. You may need to restart your terminal and type 'ollama run llama3'." -ForegroundColor Red
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Installation Complete! You can now run:" -ForegroundColor Cyan
Write-Host "streamlit run app.py" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
