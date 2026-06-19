# Script de déploiement Azure Functions via Kudu API
param(
    [string]$FunctionAppName = "plantcare-function-api",
    [string]$ResourceGroup = "rg-plantcare-ai",
    [string]$ZipFile = "deploy.zip"
)

Write-Host "Déploiement de $ZipFile vers $FunctionAppName..." -ForegroundColor Green

# Obtenir le token d'accès
Write-Host "Connexion à Azure..." -ForegroundColor Yellow
$context = Get-AzContext
if (-not $context) {
    Write-Host "Connexion à Azure requise..." -ForegroundColor Yellow
    Connect-AzAccount
}

# Obtenir les credentials de publication
Write-Host "Récupération des credentials de publication..." -ForegroundColor Yellow
$creds = Invoke-AzResourceAction -ResourceGroupName $ResourceGroup `
    -ResourceType "Microsoft.Web/sites/config" `
    -ResourceName "$FunctionAppName/publishingcredentials" `
    -Action list `
    -ApiVersion 2019-08-01

$username = $creds.Properties.PublishingUserName
$password = $creds.Properties.PublishingPassword

# Construire l'URL Kudu
$kuduUrl = "https://$FunctionAppName.scm.azurewebsites.net/api/zipdeploy"
$base64AuthInfo = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("${username}:${password}"))

# Vérifier que le fichier ZIP existe
if (-not (Test-Path $ZipFile)) {
    Write-Host "Erreur: Le fichier $ZipFile n'existe pas!" -ForegroundColor Red
    exit 1
}

# Uploader le ZIP
Write-Host "Upload du fichier ZIP..." -ForegroundColor Yellow
$fileBytes = [System.IO.File]::ReadAllBytes((Resolve-Path $ZipFile))
$headers = @{
    Authorization = "Basic $base64AuthInfo"
}

try {
    $response = Invoke-RestMethod -Uri $kuduUrl -Method POST -Headers $headers -InFile $ZipFile -ContentType "application/zip"
    Write-Host "Déploiement réussi!" -ForegroundColor Green
    Write-Host "Vérifiez votre Function App dans le portail Azure." -ForegroundColor Green
} catch {
    Write-Host "Erreur lors du déploiement:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}

