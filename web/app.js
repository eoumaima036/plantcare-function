// Configuration
// IMPORTANT: Remplacez cette URL par l'URL de votre Function App Azure
// Vous pouvez trouver l'URL dans le portail Azure > Function App > Vue d'ensemble > Domaine par défaut
// Pour le développement local
const API_URL = 'http://localhost:7071/api/predict_plant';
// Pour la production Azure, utilisez: 'https://plantcare-function-api-a2fyc4a6fbccg4aq.westeurope-01.azurewebsites.net/api/predict_plant'

// Clé API (optionnelle) - Laissez vide si authLevel est "anonymous"
// Pour obtenir la clé: Azure Portal > Function App > Fonctions > predict_plant > Clés de fonction
const API_KEY = ''; // Exemple: '?code=YOUR_FUNCTION_KEY'

// Éléments DOM
const imageInput = document.getElementById('imageInput');
const uploadArea = document.getElementById('uploadArea');
const uploadBox = document.getElementById('uploadBox');
const previewContainer = document.getElementById('previewContainer');
const previewImage = document.getElementById('previewImage');
const removeImageBtn = document.getElementById('removeImage');
const analyzeBtn = document.getElementById('analyzeBtn');
const btnText = document.getElementById('btnText');
const btnLoader = document.getElementById('btnLoader');
const resultsSection = document.getElementById('resultsSection');
const newAnalysisBtn = document.getElementById('newAnalysis');

// Variables
let selectedFile = null;

// Event Listeners
uploadArea.addEventListener('click', () => imageInput.click());
imageInput.addEventListener('change', handleFileSelect);
removeImageBtn.addEventListener('click', removeImage);
analyzeBtn.addEventListener('click', analyzeImage);
newAnalysisBtn.addEventListener('click', resetAnalysis);

// Drag and Drop
uploadBox.addEventListener('dragover', handleDragOver);
uploadBox.addEventListener('dragleave', handleDragLeave);
uploadBox.addEventListener('drop', handleDrop);

function handleDragOver(e) {
    e.preventDefault();
    uploadBox.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    uploadBox.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    uploadBox.classList.remove('dragover');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

function handleFile(file) {
    // Vérifier le type de fichier
    if (!file.type.match('image.*')) {
        alert('Veuillez sélectionner une image (PNG, JPG, JPEG)');
        return;
    }

    // Vérifier la taille (max 10MB)
    if (file.size > 10 * 1024 * 1024) {
        alert('L\'image est trop grande. Taille maximale: 10MB');
        return;
    }

    selectedFile = file;

    // Afficher l'aperçu
    const reader = new FileReader();
    reader.onload = (e) => {
        previewImage.src = e.target.result;
        uploadArea.style.display = 'none';
        previewContainer.style.display = 'block';
        analyzeBtn.disabled = false;
    };
    reader.readAsDataURL(file);
}

function removeImage() {
    selectedFile = null;
    imageInput.value = '';
    previewImage.src = '';
    uploadArea.style.display = 'block';
    previewContainer.style.display = 'none';
    analyzeBtn.disabled = true;
    resultsSection.style.display = 'none';
}

async function analyzeImage() {
    if (!selectedFile) {
        alert('Veuillez sélectionner une image');
        return;
    }

    // Afficher le loader
    analyzeBtn.disabled = true;
    btnText.style.display = 'none';
    btnLoader.style.display = 'block';

    try {
        // Lire le fichier en bytes
        const imageBytes = await fileToArrayBuffer(selectedFile);

        // Construire l'URL avec la clé API si nécessaire
        let url = API_URL;
        if (API_KEY) {
            url += API_KEY.startsWith('?') ? API_KEY : '?code=' + API_KEY;
        }

        console.log('Envoi de la requête à:', url);
        console.log('Taille de l\'image:', imageBytes.byteLength, 'bytes');

        // Appeler l'API Azure Function
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/octet-stream'
            },
            body: imageBytes
        });

        console.log('Réponse reçue:', response.status, response.statusText);

        if (!response.ok) {
            const errorText = await response.text();
            console.error('Erreur de réponse:', errorText);
            throw new Error(`Erreur HTTP: ${response.status} - ${errorText}`);
        }

        const result = await response.json();
        console.log('Résultat reçu:', result);
        displayResults(result);

    } catch (error) {
        console.error('Erreur complète:', error);
        console.error('Type d\'erreur:', error.name);
        console.error('Message:', error.message);
        console.error('Stack:', error.stack);
        
        let errorMessage = 'Erreur lors de l\'analyse de l\'image.\n\n';
        if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
            errorMessage += 'Impossible de se connecter à la Function App.\n';
            errorMessage += 'Vérifiez que la Function App est en cours d\'exécution sur http://localhost:7071\n';
            errorMessage += 'URL testée: ' + API_URL;
        } else {
            errorMessage += error.message;
        }
        
        alert(errorMessage);
    } finally {
        // Masquer le loader
        analyzeBtn.disabled = false;
        btnText.style.display = 'block';
        btnLoader.style.display = 'none';
    }
}

function fileToArrayBuffer(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = reject;
        reader.readAsArrayBuffer(file);
    });
}

function displayResults(data) {
    // Afficher la section résultats
    resultsSection.style.display = 'block';
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

    // Remplir les informations
    document.getElementById('plantName').textContent = data.plant_name || '-';
    
    const healthStatus = document.getElementById('healthStatus');
    healthStatus.textContent = data.health_status || '-';
    healthStatus.className = 'badge ' + (data.health_status === 'Healthy' ? 'healthy' : 'sick');

    const confidence = (data.confidence * 100).toFixed(1);
    const confidenceEl = document.getElementById('confidence');
    confidenceEl.textContent = confidence + '%';
    
    // Afficher un avertissement si la confiance est faible
    if (data.confidence < 0.5) {
        confidenceEl.style.color = '#ff6b6b';
        confidenceEl.style.fontWeight = 'bold';
        confidenceEl.title = '⚠️ Confiance faible - Le résultat peut être incertain';
        
        // Afficher un message d'avertissement
        const warningMsg = document.createElement('div');
        warningMsg.className = 'warning-message';
        warningMsg.style.cssText = 'background: #fff3cd; border: 1px solid #ffc107; border-radius: 5px; padding: 10px; margin: 10px 0; color: #856404;';
        warningMsg.innerHTML = `⚠️ <strong>Attention:</strong> La confiance est faible (${confidence}%). Le résultat peut être incertain.`;
        
        // Insérer l'avertissement après le titre des résultats
        const resultsTitle = document.querySelector('#resultsSection h2');
        if (resultsTitle && !document.querySelector('.warning-message')) {
            resultsTitle.parentNode.insertBefore(warningMsg, resultsTitle.nextSibling);
        }
    } else {
        confidenceEl.style.color = '';
        confidenceEl.style.fontWeight = '';
        confidenceEl.title = '';
    }
    
    // Afficher les autres prédictions possibles dans la console et potentiellement dans l'UI
    if (data.all_predictions && data.all_predictions.length > 1) {
        console.log('🔍 Autres prédictions possibles:', data.all_predictions);
        
        // Afficher aussi le tag détecté pour le débogage
        if (data.tag_detected) {
            console.log('🏷️ Tag détecté par Custom Vision:', data.tag_detected);
        }
    }

    // Remplir la fiche de conseils
    if (data.care_sheet) {
        document.getElementById('wateringFrequency').textContent = data.care_sheet.watering_frequency || '-';
        document.getElementById('exposure').textContent = data.care_sheet.exposure || '-';
        document.getElementById('temperature').textContent = data.care_sheet.temperature || '-';
        document.getElementById('toxicity').textContent = data.care_sheet.toxicity || '-';

        // Conseils pratiques
        const careTipsList = document.getElementById('careTips');
        careTipsList.innerHTML = '';
        if (data.care_sheet.care_tips && Array.isArray(data.care_sheet.care_tips)) {
            data.care_sheet.care_tips.forEach(tip => {
                const li = document.createElement('li');
                li.textContent = tip;
                careTipsList.appendChild(li);
            });
        }
    }
}

function resetAnalysis() {
    removeImage();
    resultsSection.style.display = 'none';
}

// Fonction pour charger l'historique depuis Cosmos DB (optionnel, nécessite une API)
async function loadHistory() {
    // TODO: Implémenter l'appel à une API pour récupérer l'historique depuis Cosmos DB
    // Exemple: GET /api/get_history
}

// Initialisation
document.addEventListener('DOMContentLoaded', () => {
    console.log('PlantCare AI - Interface web chargée');
});

