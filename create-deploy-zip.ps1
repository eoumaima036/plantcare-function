# Script pour créer un ZIP de déploiement correct
Write-Host "Création du fichier ZIP de déploiement..." -ForegroundColor Green

# Supprimer l'ancien ZIP si il existe
if (Test-Path "deploy.zip") {
    Remove-Item "deploy.zip" -Force
    Write-Host "Ancien ZIP supprimé" -ForegroundColor Yellow
}

# Créer un dossier temporaire
$tempDir = "temp_deploy"
if (Test-Path $tempDir) {
    Remove-Item $tempDir -Recurse -Force
}
New-Item -ItemType Directory -Path $tempDir | Out-Null

# Copier les fichiers nécessaires
Write-Host "Copie des fichiers..." -ForegroundColor Yellow

# Fichiers à la racine
Copy-Item "host.json" -Destination $tempDir -Force
Copy-Item "requirements.txt" -Destination $tempDir -Force
Copy-Item ".funcignore" -Destination $tempDir -Force

# Copier predict_plant (sans __pycache__)
New-Item -ItemType Directory -Path "$tempDir\predict_plant" | Out-Null
Copy-Item "predict_plant\__init__.py" -Destination "$tempDir\predict_plant\" -Force
Copy-Item "predict_plant\function.json" -Destination "$tempDir\predict_plant\" -Force

# Copier process_plant_image
New-Item -ItemType Directory -Path "$tempDir\process_plant_image" | Out-Null
Copy-Item "process_plant_image\__init__.py" -Destination "$tempDir\process_plant_image\" -Force
Copy-Item "process_plant_image\function.json" -Destination "$tempDir\process_plant_image\" -Force

# Créer le ZIP
Write-Host "Création du ZIP..." -ForegroundColor Yellow
Compress-Archive -Path "$tempDir\*" -DestinationPath "deploy.zip" -Force

# Nettoyer
Remove-Item $tempDir -Recurse -Force

Write-Host "ZIP créé avec succès: deploy.zip" -ForegroundColor Green
Write-Host "Taille: $((Get-Item deploy.zip).Length) bytes" -ForegroundColor Green

