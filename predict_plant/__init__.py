import os
import json
import logging
import requests
import uuid
from datetime import datetime
import azure.functions as func

def main(req: func.HttpRequest, outputDocument: func.Out[func.Document]) -> func.HttpResponse:
    # En-têtes CORS pour toutes les réponses
    cors_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type"
    }
    
    # Gérer les requêtes OPTIONS (preflight CORS)
    if req.method == "OPTIONS":
        return func.HttpResponse("", status_code=200, headers=cors_headers)

    try:
        logging.info("PlantCareAI: image received")

        # 1) Lire l'image envoyée en POST
        image_bytes = req.get_body()
        if not image_bytes:
            return func.HttpResponse(
                json.dumps({"error": "No image provided"}),
                status_code=400,
                headers=cors_headers,
                mimetype="application/json"
            )

        # 2) Charger les variables Custom Vision
        endpoint = os.environ.get("CUSTOM_VISION_ENDPOINT")
        key = os.environ.get("CUSTOM_VISION_PREDICTION_KEY")
        project_id = os.environ.get("CUSTOM_VISION_PROJECT_ID")
        published = os.environ.get("CUSTOM_VISION_PUBLISHED_NAME")

        if not all([endpoint, key, project_id, published]):
            return func.HttpResponse(
                json.dumps({"error": "Custom Vision settings missing"}),
                status_code=500,
                headers=cors_headers,
                mimetype="application/json"
            )

        # 3) Construire l'URL Prediction API
        url = f"{endpoint}/customvision/v3.0/Prediction/{project_id}/classify/iterations/{published}/image"

        headers = {
            "Prediction-Key": key,
            "Content-Type": "application/octet-stream"
        }

        # 4) Appel à Azure Custom Vision
        response = requests.post(url, headers=headers, data=image_bytes)

        if response.status_code != 200:
            return func.HttpResponse(
                json.dumps({
                    "error": "Custom Vision error",
                    "details": response.text
                }),
                status_code=500,
                headers=cors_headers,
                mimetype="application/json"
            )

        result = response.json()
        predictions = result.get("predictions", [])

        if not predictions:
            return func.HttpResponse(
                json.dumps({"error": "No predictions returned"}),
                status_code=200,
                headers=cors_headers,
                mimetype="application/json"
            )

        # Trier les prédictions par probabilité décroissante
        sorted_predictions = sorted(predictions, key=lambda p: p["probability"], reverse=True)
        
        # Logger TOUTES les prédictions pour le débogage (important pour diagnostiquer)
        logging.info(f"=== TOUTES LES PRÉDICTIONS DE CUSTOM VISION ===")
        for i, pred in enumerate(sorted_predictions):
            logging.info(f"  {i+1}. {pred['tagName']}: {round(pred['probability']*100, 2)}%")
        logging.info(f"==============================================")
        
        # Prendre la meilleure prédiction
        best = sorted_predictions[0]
        tag = best["tagName"]
        confidence = round(best["probability"], 2)
        
        # Afficher un avertissement si la confiance est faible
        if confidence < 0.5:
            logging.warning(f"Low confidence prediction: {tag} with {confidence} confidence")
        
        # Afficher un avertissement si la deuxième prédiction est très proche
        if len(sorted_predictions) > 1:
            second_confidence = round(sorted_predictions[1]["probability"], 2)
            if second_confidence > confidence * 0.8:  # Si la 2ème est à moins de 20% de la 1ère
                logging.warning(f"Close predictions: {tag} ({confidence}) vs {sorted_predictions[1]['tagName']} ({second_confidence})")

        # 5) Générer la fiche de conseils complète
        care_sheet = generate_care_sheet(tag)

        # 6) Préparer la réponse avec toutes les prédictions possibles
        all_predictions = [
            {
                "tag": p["tagName"],
                "confidence": round(p["probability"], 2)
            }
            for p in sorted_predictions[:3]  # Top 3 prédictions
        ]
        
        response_data = {
            "plant_name": care_sheet["plant_name"],
            "health_status": care_sheet["health_status"],
            "confidence": confidence,
            "tag_detected": tag,  # Le tag exact retourné par Custom Vision
            "all_predictions": all_predictions,  # Toutes les prédictions possibles
            "care_sheet": {
                "watering_frequency": care_sheet["watering_frequency"],
                "exposure": care_sheet["exposure"],
                "temperature": care_sheet["temperature"],
                "toxicity": care_sheet["toxicity"],
                "care_tips": care_sheet["care_tips"]
            }
        }

        # 7) Sauvegarder dans Cosmos DB (désactivé temporairement pour tester)
        try:
            # Générer un ID unique pour cette analyse
            analysis_id = str(uuid.uuid4())
            current_date = datetime.utcnow().isoformat() + "Z"
            
            # Document à sauvegarder dans Cosmos DB
            # Note: Cosmos DB nécessite une clé de partition. On utilise "/id" comme clé de partition
            cosmos_document = {
                "id": analysis_id,
                "plant_name": care_sheet["plant_name"],
                "health_status": care_sheet["health_status"],
                "confidence_score": confidence,
                "care_tips": {
                    "watering_frequency": care_sheet["watering_frequency"],
                    "exposure": care_sheet["exposure"],
                    "temperature": care_sheet["temperature"],
                    "toxicity": care_sheet["toxicity"],
                    "care_tips": care_sheet["care_tips"]
                },
                "image_link": req.url if hasattr(req, 'url') else None,  # Sera remplacé par le lien Blob Storage à l'étape 4
                "analysis_date": current_date,
                "tag": tag
            }
            
            # Sauvegarder dans Cosmos DB
            outputDocument.set(func.Document.from_dict(cosmos_document))
            logging.info(f"Analysis saved to Cosmos DB with ID: {analysis_id}")
            
            # Ajouter l'ID de l'analyse à la réponse
            response_data["analysis_id"] = analysis_id
            response_data["saved_to_db"] = True
            
        except Exception as e:
            logging.error(f"Error saving to Cosmos DB: {str(e)}")
            response_data["saved_to_db"] = False
            response_data["db_error"] = str(e)
            # On continue même si la sauvegarde échoue

        # 8) Ajouter les en-têtes CORS pour permettre les requêtes depuis le navigateur
        headers = {
            "Content-Type": "application/json",
            **cors_headers  # Inclure les en-têtes CORS
        }

        return func.HttpResponse(
            json.dumps(response_data, ensure_ascii=False, indent=2),
            status_code=200,
            headers=headers,
            mimetype="application/json"
        )
    
    except Exception as e:
        # Capturer toutes les erreurs et toujours renvoyer les en-têtes CORS
        logging.error(f"Erreur dans predict_plant: {str(e)}", exc_info=True)
        error_response = {
            "error": "Internal server error",
            "message": str(e)
        }
        return func.HttpResponse(
            json.dumps(error_response, ensure_ascii=False),
            status_code=500,
            headers=cors_headers,
            mimetype="application/json"
        )


def generate_care_sheet(tag: str) -> dict:
    """
    Génère une fiche de conseils complète basée sur le tag de la plante.
    Retourne un dictionnaire avec toutes les informations d'entretien.
    """
    # Base de données des conseils par plante
    care_database = {
        # Aloe Vera
        "AloeVera_Healthy": {
            "plant_name": "Aloe Vera",
            "health_status": "Healthy",
            "watering_frequency": "Tous les 2-3 semaines (laisser sécher entre les arrosages)",
            "exposure": "Lumière indirecte vive, peut tolérer le soleil direct le matin",
            "temperature": "18-24°C (température ambiante)",
            "toxicity": "Non toxique pour les humains, légèrement toxique pour les chats et chiens",
            "care_tips": [
                "Arroser uniquement lorsque le sol est complètement sec",
                "Éviter l'eau stagnante dans le pot",
                "Fertiliser une fois par mois au printemps/été",
                "Rempoter tous les 2-3 ans"
            ]
        },
        "AloeVera_Sick": {
            "plant_name": "Aloe Vera",
            "health_status": "Sick",
            "watering_frequency": "Réduire à une fois par mois, vérifier le drainage",
            "exposure": "Lumière indirecte, éviter le soleil direct intense",
            "temperature": "18-24°C",
            "toxicity": "Non toxique pour les humains, légèrement toxique pour les chats et chiens",
            "care_tips": [
                "Vérifier les racines pour la pourriture",
                "Améliorer le drainage du pot",
                "Réduire l'arrosage immédiatement",
                "Retirer les feuilles mortes ou pourries",
                "Surveiller les signes de sur-arrosage (feuilles molles, jaunissement)"
            ]
        },
        # Monstera
        "Monstera_Healthy": {
            "plant_name": "Monstera",
            "health_status": "Healthy",
            "watering_frequency": "Une fois par semaine (maintenir le sol légèrement humide)",
            "exposure": "Lumière indirecte vive, éviter le soleil direct",
            "temperature": "18-27°C",
            "toxicity": "Toxique pour les chats, chiens et humains si ingéré",
            "care_tips": [
                "Brumer les feuilles régulièrement pour l'humidité",
                "Nettoyer les feuilles avec un chiffon humide",
                "Tuteuriser pour soutenir la croissance",
                "Fertiliser toutes les 2 semaines au printemps/été"
            ]
        },
        "Monstera_Sick": {
            "plant_name": "Monstera",
            "health_status": "Sick",
            "watering_frequency": "Ajuster selon le problème (sur-arrosage ou sous-arrosage)",
            "exposure": "Lumière indirecte, éviter les courants d'air",
            "temperature": "18-27°C",
            "toxicity": "Toxique pour les chats, chiens et humains si ingéré",
            "care_tips": [
                "Inspecter les feuilles pour parasites ou maladies",
                "Vérifier le drainage et ajuster l'arrosage",
                "Retirer les feuilles endommagées",
                "Augmenter l'humidité ambiante si nécessaire",
                "Vérifier la présence de tétranyques ou cochenilles"
            ]
        },
        # Ficus
        "Ficus_Healthy": {
            "plant_name": "Ficus",
            "health_status": "Healthy",
            "watering_frequency": "Une fois par semaine (sol sec en surface)",
            "exposure": "Lumière indirecte vive à modérée",
            "temperature": "18-24°C, éviter les variations brusques",
            "toxicity": "Légèrement toxique pour les animaux domestiques",
            "care_tips": [
                "Maintenir une position stable (n'aime pas être déplacé)",
                "Nettoyer les feuilles régulièrement",
                "Fertiliser mensuellement au printemps/été",
                "Tailler pour maintenir la forme"
            ]
        },
        "Ficus_Sick": {
            "plant_name": "Ficus",
            "health_status": "Sick",
            "watering_frequency": "Ajuster selon le problème, éviter l'excès d'eau",
            "exposure": "Lumière indirecte stable",
            "temperature": "18-24°C, éviter les courants d'air",
            "toxicity": "Légèrement toxique pour les animaux domestiques",
            "care_tips": [
                "Vérifier l'arrosage (chute de feuilles souvent due au stress hydrique)",
                "Éviter de déplacer la plante",
                "Inspecter pour parasites (cochenilles, tétranyques)",
                "Améliorer l'humidité si l'air est trop sec",
                "Vérifier le drainage"
            ]
        },
        # Lavande
        "Lavande_Healthy": {
            "plant_name": "Lavande",
            "health_status": "Healthy",
            "watering_frequency": "Tous les 7-10 jours (sol sec entre les arrosages)",
            "exposure": "Plein soleil (6-8 heures par jour)",
            "temperature": "15-25°C",
            "toxicity": "Non toxique",
            "care_tips": [
                "Planter dans un sol bien drainé",
                "Tailler après la floraison",
                "Éviter l'humidité excessive",
                "Fertiliser légèrement au printemps"
            ]
        },
        "Lavande_Sick": {
            "plant_name": "Lavande",
            "health_status": "Sick",
            "watering_frequency": "Réduire l'arrosage, laisser sécher complètement",
            "exposure": "Plein soleil, vérifier qu'elle reçoit assez de lumière",
            "temperature": "15-25°C",
            "toxicity": "Non toxique",
            "care_tips": [
                "Vérifier le drainage (la pourriture est souvent due à l'excès d'eau)",
                "Améliorer la circulation d'air autour de la plante",
                "Retirer les parties mortes",
                "Vérifier pour les maladies fongiques",
                "S'assurer que le sol n'est pas trop compact"
            ]
        },
        # Cactus
        "Cactus_Healthy": {
            "plant_name": "Cactus",
            "health_status": "Healthy",
            "watering_frequency": "Tous les 2-4 semaines (selon la saison)",
            "exposure": "Plein soleil direct (minimum 6 heures par jour)",
            "temperature": "18-30°C, peut tolérer jusqu'à 35°C",
            "toxicity": "Varie selon l'espèce, certaines sont toxiques",
            "care_tips": [
                "Arroser uniquement lorsque le sol est complètement sec",
                "Réduire l'arrosage en hiver (période de dormance)",
                "Utiliser un mélange de terre bien drainant",
                "Éviter l'eau stagnante à tout prix"
            ]
        },
        "Cactus_Sick": {
            "plant_name": "Cactus",
            "health_status": "Sick",
            "watering_frequency": "Arrêter l'arrosage immédiatement, laisser sécher",
            "exposure": "Plein soleil, vérifier qu'il n'y a pas de brûlures",
            "temperature": "18-30°C",
            "toxicity": "Varie selon l'espèce, certaines sont toxiques",
            "care_tips": [
                "Inspecter pour la pourriture (taches molles, noires)",
                "Retirer les parties pourries avec un couteau stérile",
                "Améliorer le drainage immédiatement",
                "Vérifier pour les cochenilles (taches blanches)",
                "Laisser sécher complètement avant de réarroser"
            ]
        },
        # Basilic
        "Basilic_Healthy": {
            "plant_name": "Basilic",
            "health_status": "Healthy",
            "watering_frequency": "Tous les 2-3 jours (maintenir le sol légèrement humide)",
            "exposure": "Plein soleil (6-8 heures par jour)",
            "temperature": "20-25°C",
            "toxicity": "Non toxique, comestible",
            "care_tips": [
                "Pincer les fleurs pour encourager la croissance des feuilles",
                "Récolter régulièrement pour stimuler la croissance",
                "Fertiliser toutes les 2-3 semaines",
                "Maintenir une humidité constante"
            ]
        },
        "Basilic_Sick": {
            "plant_name": "Basilic",
            "health_status": "Sick",
            "watering_frequency": "Ajuster selon le problème (feuilles jaunes = sur-arrosage)",
            "exposure": "Plein soleil, vérifier qu'il reçoit assez de lumière",
            "temperature": "20-25°C",
            "toxicity": "Non toxique, comestible",
            "care_tips": [
                "Vérifier pour les parasites (pucerons, aleurodes)",
                "Améliorer le drainage si les feuilles jaunissent",
                "Retirer les feuilles malades",
                "Vérifier l'humidité du sol (ni trop sec ni trop humide)",
                "Surveiller les maladies fongiques"
            ]
        },
        # Sansevieria
        "Sansevieria_Healthy": {
            "plant_name": "Sansevieria",
            "health_status": "Healthy",
            "watering_frequency": "Tous les 2-3 semaines (très résistante à la sécheresse)",
            "exposure": "Lumière indirecte à faible, peut tolérer le plein soleil",
            "temperature": "18-27°C",
            "toxicity": "Toxique pour les chats et chiens si ingéré",
            "care_tips": [
                "Très facile d'entretien, idéale pour débutants",
                "Arroser très modérément",
                "Nettoyer les feuilles avec un chiffon humide",
                "Rempoter rarement (aime être à l'étroit)"
            ]
        },
        "Sansevieria_Sick": {
            "plant_name": "Sansevieria",
            "health_status": "Sick",
            "watering_frequency": "Arrêter l'arrosage, laisser sécher complètement",
            "exposure": "Lumière indirecte",
            "temperature": "18-27°C",
            "toxicity": "Toxique pour les chats et chiens si ingéré",
            "care_tips": [
                "Le problème est presque toujours le sur-arrosage",
                "Vérifier les racines pour la pourriture",
                "Retirer les feuilles molles ou pourries",
                "Améliorer le drainage",
                "Laisser sécher complètement avant de réarroser"
            ]
        },
        # Orchidée
        "Orchidee_Healthy": {
            "plant_name": "Orchidée",
            "health_status": "Healthy",
            "watering_frequency": "Une fois par semaine (arroser abondamment puis laisser égoutter)",
            "exposure": "Lumière indirecte vive, éviter le soleil direct",
            "temperature": "18-24°C le jour, 15-18°C la nuit",
            "toxicity": "Non toxique",
            "care_tips": [
                "Arroser en trempant les racines dans l'eau 15-20 minutes",
                "Maintenir une humidité élevée (50-70%)",
                "Fertiliser toutes les 2 semaines avec un engrais spécial orchidées",
                "Utiliser un substrat spécial orchidées (écorce)"
            ]
        },
        "Orchidee_Sick": {
            "plant_name": "Orchidée",
            "health_status": "Sick",
            "watering_frequency": "Ajuster selon le problème (feuilles ridées = sous-arrosage)",
            "exposure": "Lumière indirecte, éviter les courants d'air",
            "temperature": "18-24°C le jour, 15-18°C la nuit",
            "toxicity": "Non toxique",
            "care_tips": [
                "Inspecter les racines (elles doivent être vertes/silver, pas brunes)",
                "Vérifier pour la pourriture des racines",
                "Améliorer le drainage et l'aération",
                "Augmenter l'humidité ambiante",
                "Retirer les fleurs fanées et les parties mortes"
            ]
        },
        # Areca Palm
        "ArecaPalm_Healthy": {
            "plant_name": "Palmier Areca",
            "health_status": "Healthy",
            "watering_frequency": "Une fois par semaine (maintenir le sol légèrement humide)",
            "exposure": "Lumière indirecte vive",
            "temperature": "18-24°C",
            "toxicity": "Non toxique",
            "care_tips": [
                "Brumer régulièrement pour maintenir l'humidité",
                "Nettoyer les feuilles avec un chiffon humide",
                "Fertiliser mensuellement au printemps/été",
                "Éviter les courants d'air"
            ]
        },
        "ArecaPalm_Sick": {
            "plant_name": "Palmier Areca",
            "health_status": "Sick",
            "watering_frequency": "Ajuster selon le problème",
            "exposure": "Lumière indirecte vive",
            "temperature": "18-24°C",
            "toxicity": "Non toxique",
            "care_tips": [
                "Vérifier l'humidité (feuilles brunes = air trop sec)",
                "Inspecter pour les tétranyques (araignées rouges)",
                "Améliorer l'humidité ambiante",
                "Vérifier le drainage",
                "Retirer les frondes mortes"
            ]
        },
        # Pothos
        "Pothos_Healthy": {
            "plant_name": "Pothos",
            "health_status": "Healthy",
            "watering_frequency": "Tous les 7-10 jours (laisser sécher entre les arrosages)",
            "exposure": "Lumière indirecte à faible",
            "temperature": "18-24°C",
            "toxicity": "Toxique pour les chats, chiens et humains si ingéré",
            "care_tips": [
                "Très facile d'entretien",
                "Tailler régulièrement pour encourager la croissance",
                "Fertiliser mensuellement au printemps/été",
                "Peut être multiplié facilement par bouturage"
            ]
        },
        "Pothos_Sick": {
            "plant_name": "Pothos",
            "health_status": "Sick",
            "watering_frequency": "Ajuster selon le problème",
            "exposure": "Lumière indirecte",
            "temperature": "18-24°C",
            "toxicity": "Toxique pour les chats, chiens et humains si ingéré",
            "care_tips": [
                "Vérifier l'arrosage (feuilles jaunes = sur-arrosage)",
                "Inspecter pour les parasites",
                "Améliorer le drainage si nécessaire",
                "Retirer les feuilles mortes",
                "Vérifier que le pot n'est pas trop grand"
            ]
        }
    }
    
    # Retourner la fiche de conseils ou une fiche par défaut
    return care_database.get(tag, {
        "plant_name": tag.split("_")[0] if "_" in tag else tag,
        "health_status": tag.split("_")[1] if "_" in tag else "Unknown",
        "watering_frequency": "Consulter un spécialiste",
        "exposure": "Lumière indirecte modérée",
        "temperature": "18-24°C",
        "toxicity": "À vérifier",
        "care_tips": ["Entretien standard recommandé. Consulter un spécialiste pour des conseils personnalisés."]
    })
