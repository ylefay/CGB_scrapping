import json
from utils import calculate_freedman_diaconis_bins, clean_and_calculate_price
import numpy as np
import matplotlib.pyplot as plt
import os
import re

"""
Les invendus sont inclus à leur prix de départ.
"""
# Nom du fichier JSON à lire
JSON_FILE = 'or.json'

# Dossier où les histogrammes seront sauvegardés
OUTPUT_DIR = './output/'
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)
    print(f"Dossier '{OUTPUT_DIR}' créé.")

with open(JSON_FILE, 'r', encoding='utf-8') as f:
    database = json.load(f)

print(f"Fichier '{JSON_FILE}' chargé. Début du traitement des données...")

prices_by_atelier = {}
processed_count = 0
all_prices = []

for key, piece_data in database.items():
    processed_count += 1
    atelier = piece_data.get('atelier')
    type_vente = piece_data.get('type_vente')

    if not atelier or atelier == 'Non renseigné':
        continue

    final_price = None

    if type_vente in ['Enchère', 'Enchère en cours']:
        prix_d_adjudication = piece_data.get('prix_d_adjudication')
        frais = piece_data.get('frais_acheteur')

        # Vérification du prix d'adjudication
        if prix_d_adjudication and prix_d_adjudication != 'Non renseigné':
            final_price = clean_and_calculate_price(prix_d_adjudication, frais)
        else:
            # Si pas d'enchère, on prend le prix de départ/estimation
            prix_de_depart = piece_data.get('prix_de_depart')
            if prix_de_depart:
                clean_price = re.sub(r'[^0-9,.]', '', prix_de_depart).replace(',', '.')
                if clean_price:
                    final_price = float(clean_price)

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
        all_prices.append(final_price)

print("-" * 30)
print("Données traitées. Début de la génération des histogrammes.")
print("-" * 30)

histogram_count = 0
for atelier, prices in prices_by_atelier.items():
    if len(prices) >= 5:
        histogram_count += 1
        print(f"Génération de l'histogramme pour l'atelier : '{atelier}' ({len(prices)} prix)...")

        num_bins = calculate_freedman_diaconis_bins(prices)

        plt.figure(figsize=(10, 6))
        plt.hist(prices, bins=num_bins, edgecolor='black', alpha=0.7)
        plt.title(f'Distribution des prix pour l\'atelier : {atelier}')
        plt.xlabel('Prix (€)')
        plt.ylabel('Nombre de pièces')
        plt.grid(axis='y', alpha=0.75)

        safe_atelier_name = re.sub(r'[\\/:*?"<>|]', '', atelier)
        plt.savefig(os.path.join(OUTPUT_DIR, f'histogram_{safe_atelier_name}.png'))
        plt.close()

print("-" * 30)
print(f"Génération terminée. {histogram_count} histogrammes ont été créés dans le dossier '{OUTPUT_DIR}'.")

print(f"Moyenne et écart-type des prix: {np.mean(all_prices)}+/-{np.std(all_prices)}")

if len(all_prices) >= 5:
    print(f"Génération de l'histogramme pour toutes les pièces ({len(all_prices)} prix)...")
    all_prices = np.array(all_prices)
    all_prices = all_prices[all_prices <= 7500]
    num_bins = calculate_freedman_diaconis_bins(all_prices)

    plt.figure(figsize=(12, 8))
    plt.hist(all_prices, bins=num_bins, edgecolor='black', alpha=0.7)
    plt.title('Distribution des prix pour toutes les pièces du jeu de données')
    plt.xlabel('Prix (€)')
    plt.ylabel('Nombre de pièces')
    plt.grid(axis='y', alpha=0.75)

    plt.savefig(os.path.join(OUTPUT_DIR, 'histogram_tous_les_prix.png'))
    plt.close()

    print("-" * 30)
    print(f"Génération terminée. L'histogramme unique a été créé dans le dossier '{OUTPUT_DIR}'.")
else:
    print("Moins de 5 prix trouvés. La génération de l'histogramme n'est pas pertinente.")
