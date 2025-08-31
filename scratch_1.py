import json
import os
import re
import math
import matplotlib.pyplot as plt
import numpy as np

"""
Seulement les pièces en effet vendues sont comptées.
"""
# Nom du fichier JSON à lire
JSON_FILE = 'cgb_testons_complets.json'

# Dossier où les histogrammes seront sauvegardés
OUTPUT_DIR = 'histograms'
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)
    print(f"Dossier '{OUTPUT_DIR}' créé.")


def calculate_final_price(price_str, fees_str):
    """
    Calcule le prix final en ajoutant les frais de participation.
    Exemples: '490 €' et '18%' -> 490 * 1.18
    """
    if not price_str or not fees_str:
        return None

    # Nettoyage et conversion du prix
    clean_price = re.sub(r'[^0-9,.]', '', price_str).replace(',', '.')
    if not clean_price:
        return None
    price = float(clean_price)

    # Nettoyage et conversion des frais
    clean_fees = re.sub(r'[^0-9.]', '', fees_str)
    if not clean_fees:
        return None
    fees = float(clean_fees) / 100.0

    return price * (1 + fees)


def calculate_bins_by_price_interval(data, interval_percentage=0.05):
    """
    Calcule le nombre de bins pour que chaque bin représente un intervalle
    fixe d'un certain pourcentage de l'étendue des prix (max - min).
    """
    if len(data) < 2:
        return 5

    min_price = min(data)
    max_price = max(data)
    price_range = max_price - min_price

    if price_range <= 0:
        return 5

    # Largeur du bin, 5% de l'étendue des prix
    bin_width = price_range * interval_percentage

    # Nombre de bins = étendue totale / largeur de bin
    num_bins = math.ceil(price_range / bin_width)

    # S'assurer d'un minimum de 5 bins pour la lisibilité
    if num_bins < 5:
        num_bins = 5

    return num_bins


try:
    with open(JSON_FILE, 'r', encoding='utf-8') as f:
        database = json.load(f)
except FileNotFoundError:
    print(f"Erreur : Le fichier '{JSON_FILE}' n'a pas été trouvé.")
    exit()

print(f"Fichier '{JSON_FILE}' chargé. Début du traitement des données...")

prices_by_atelier = {}
processed_count = 0

for key, piece_data in database.items():
    processed_count += 1
    atelier = piece_data.get('atelier')
    type_vente = piece_data.get('type_vente')

    if not atelier or atelier == 'Non renseigné':
        continue

    final_price = None

    if type_vente == 'Enchère':
        prix_d_adjudication = piece_data.get('prix_d_adjudication')
        frais = piece_data.get('frais_acheteur')

        if prix_d_adjudication and frais:
            final_price = calculate_final_price(prix_d_adjudication, frais)

    elif type_vente == 'Vente directe':
        prix_vente = piece_data.get('prix_vente')
        if prix_vente and prix_vente != 'Non disponible':
            clean_price = re.sub(r'[^0-9,.]', '', prix_vente).replace(',', '.')
            if clean_price:
                final_price = float(clean_price)

    if final_price is not None:
        if atelier not in prices_by_atelier:
            prices_by_atelier[atelier] = []
        prices_by_atelier[atelier].append(final_price)

print("-" * 30)
print("Données traitées. Début de la génération des histogrammes.")
print("-" * 30)

histogram_count = 0
for atelier, prices in prices_by_atelier.items():
    if len(prices) >= 5:
        histogram_count += 1
        print(f"Génération de l'histogramme pour l'atelier : '{atelier}' ({len(prices)} prix)...")

        # Appel de la nouvelle fonction pour déterminer le nombre de bins
        num_bins = calculate_bins_by_price_interval(prices)

        plt.figure(figsize=(10, 6))
        plt.hist(prices, bins=num_bins, edgecolor='black', alpha=0.7)
        plt.title(f'Distribution des prix pour l\'atelier : {atelier}')
        plt.xlabel('Prix (€)')
        plt.ylabel('Nombre de pièces')
        plt.grid(axis='y', alpha=0.75)

        # Sauvegarde du graphique
        safe_atelier_name = re.sub(r'[\\/:*?"<>|]', '', atelier)
        plt.savefig(os.path.join(OUTPUT_DIR, f'histogram_{safe_atelier_name}.png'))
        plt.close()

print("-" * 30)
print(f"Génération terminée. {histogram_count} histogrammes ont été créés dans le dossier '{OUTPUT_DIR}'.")
