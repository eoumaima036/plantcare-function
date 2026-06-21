# PlantCare AI - Reconnaissance de plantes et conseils d'entretien

PlantCare AI est une application Cloud Azure qui permet de reconnaitre une plante a partir d'une image uploadee par l'utilisateur, puis de generer automatiquement une fiche de conseils d'entretien personnalises.

Le projet combine une interface web, une API serverless Azure Functions, un modele Azure Custom Vision, Azure Blob Storage et Azure Cosmos DB pour creer un workflow complet d'analyse intelligente des plantes.

## Fonctionnalites

- Upload d'une image de plante depuis une interface web simple et responsive
- Reconnaissance automatique de la plante avec Azure Custom Vision
- Generation d'une fiche d'entretien personnalisee
- Affichage du nom de la plante et du score de confiance
- Conseils sur la frequence d'arrosage, l'exposition, la temperature et la toxicite
- Stockage des images dans Azure Blob Storage
- Sauvegarde des analyses dans Azure Cosmos DB
- Architecture Cloud serverless basee sur Azure Functions

## Services Azure utilises

- **Azure Blob Storage** : stockage des images uploadees par les utilisateurs
- **Azure Custom Vision** : classification de l'image et prediction du type de plante
- **Azure Functions** : traitement serverless des images et generation des resultats
- **Azure Cosmos DB** : stockage des analyses, scores, conseils et liens d'images
- **Azure Static Web App / App Service** : hebergement de l'interface web PlantCare AI

## Fonctionnement du projet

1. L'utilisateur choisit une image de plante depuis l'interface web.
2. L'image est envoyee vers l'API Azure Function.
3. L'image est stockee dans Azure Blob Storage.
4. Azure Custom Vision analyse l'image et retourne le nom de la plante avec un score de confiance.
5. Azure Functions genere une fiche de conseils d'entretien adaptee.
6. Les resultats sont enregistres dans Azure Cosmos DB.
7. L'interface web affiche le resultat final a l'utilisateur.

## Donnees en entree et en sortie

### Entree

- Image de plante au format `.png`, `.jpg` ou `.jpeg`

### Sortie

- Nom de la plante reconnue
- Pourcentage de confiance du modele
- Statut de sante de la plante
- Frequence d'arrosage conseillee
- Exposition recommandee
- Temperature ideale
- Niveau de toxicite
- Conseils pratiques d'entretien

## Structure du projet

```text
plantcare-function/
|-- host.json
|-- requirements.txt
|-- .funcignore
|-- .gitignore
|-- create-deploy-zip.ps1
|-- deploy.ps1
|-- predict_plant/
|   |-- __init__.py
|   `-- function.json
|-- process_plant_image/
|   |-- __init__.py
|   `-- function.json
`-- web/
    |-- index.html
    |-- styles.css
    |-- app.js
    |-- staticwebapp.config.json
    `-- README.md
```

## Configuration

Le fichier `local.settings.json` contient les parametres locaux et les cles Azure necessaires au developpement. Il n'est pas publie sur GitHub pour proteger les informations sensibles.

Exemples de variables utilisees par l'application :

- chaine de connexion Azure Storage
- endpoint et cle Azure Custom Vision
- endpoint et cle Azure Cosmos DB
- nom du conteneur Blob Storage

## Lancement local

Installer les dependances Python :

```powershell
pip install -r requirements.txt
```

Lancer Azure Functions en local :

```powershell
func start
```

Ouvrir ensuite l'interface web :

```text
web/index.html
```

## Deploiement

Le projet peut etre deployee sur Azure avec :

- Azure Functions pour l'API backend
- Azure Blob Storage pour les images
- Azure Cosmos DB pour les resultats
- Azure Static Web App ou App Service pour l'interface web

Les scripts PowerShell `create-deploy-zip.ps1` et `deploy.ps1` permettent de preparer et deployer l'application sur Azure.

## Objectif du projet

L'objectif de PlantCare AI est de proposer une solution intelligente et accessible pour aider les utilisateurs a identifier leurs plantes et recevoir rapidement des conseils d'entretien adaptes, en exploitant une architecture Cloud complete basee sur les services Azure.
