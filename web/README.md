# PlantCare AI - Interface Web

Interface web pour l'application PlantCare AI permettant d'uploader des images de plantes et d'obtenir des conseils d'entretien personnalisés.

## Structure

- `index.html` - Page principale de l'application
- `styles.css` - Styles CSS pour le design moderne et responsive
- `app.js` - Logique JavaScript pour l'upload et l'affichage des résultats

## Configuration

### URL de l'API

Dans `app.js`, modifiez la variable `API_URL` avec l'URL de votre Function App Azure :

```javascript
const API_URL = 'https://VOTRE-FUNCTION-APP.azurewebsites.net/api/predict_plant';
```

Pour le développement local :
```javascript
const API_URL = 'http://localhost:7071/api/predict_plant';
```

## Déploiement

### Option 1: Azure Static Web App (Recommandé)

1. Créer une Static Web App dans Azure Portal
2. Connecter votre dépôt GitHub ou déployer depuis VS Code
3. Configurer les variables d'environnement si nécessaire

### Option 2: Azure App Service

1. Créer une App Service (Web App) dans Azure Portal
2. Déployer les fichiers via FTP, VS Code, ou Azure CLI
3. Configurer l'URL de l'API dans `app.js`

### Option 3: Hébergement local

1. Ouvrir `index.html` dans un navigateur
2. Ou utiliser un serveur local (ex: `python -m http.server 8000`)
3. Accéder à `http://localhost:8000`

## Fonctionnalités

- ✅ Upload d'images par glisser-déposer ou sélection
- ✅ Aperçu de l'image avant analyse
- ✅ Appel à l'API Azure Function pour l'analyse
- ✅ Affichage des résultats avec fiche de conseils complète
- ✅ Design moderne et responsive
- ✅ Interface en français

## Prochaines améliorations

- [ ] Upload direct vers Blob Storage (au lieu de passer par l'API HTTP)
- [ ] Affichage de l'historique des analyses depuis Cosmos DB
- [ ] Partage des résultats
- [ ] Mode sombre

