import json
from utils import *

OUTPUT_DIR = "./output/"

euro_per_gram_silver = 2.18

# --- Chargement des données ---
print("Début du chargement des données...")

with open("./argent_218.json", 'r', encoding='utf-8') as f:
    database = json.load(f)
print("Données chargées. Début du traitement.")

# --- Traitement des données et calcul des ratios ---
ratios_by_shop = {}
all_ratios = []

arbitrage = {}

for key, piece_data in database.items():
    try:

        # Le prix de l'once est en USD. On le convertit en EUR, puis au gramme.

        final_price = None

        if piece_data['type_vente'] in ['Enchère', 'Enchère en cours']:
            final_price = clean_and_calculate_price(piece_data.get('prix_d_adjudication'),
                                                    piece_data.get('frais_acheteur'))
            if final_price is None:
                final_price = clean_and_calculate_price(piece_data.get('prix_de_depart'))
        elif piece_data['type_vente'] == 'Vente directe':
            final_price = clean_and_calculate_price(piece_data.get('prix_vente'))

        if final_price and piece_data.get('poids') and piece_data.get('titre') and piece_data[
            'poids'] != "Non renseigné" and piece_data['titre'] != "Non renseigné":
            weight_str = piece_data['poids'].removesuffix(' g.').replace(',', '.')
            titre_str = piece_data['titre'].removesuffix(' ‰')
            weight = float(weight_str)
            titre = float(titre_str) / 1000

            ratio = final_price / (euro_per_gram_silver * weight * titre)
            shop = piece_data.get('shop')

            if shop not in ratios_by_shop:
                ratios_by_shop[shop] = []

            ratios_by_shop[shop].append(ratio)
            all_ratios.append(ratio)

            if ratio < 1.05:
                arbitrage[key] = ratio

    except (ValueError, KeyError, TypeError):
        continue

# --- Génération des histogrammes ---
print("Données traitées. Début de la génération des histogrammes.")
for shop, ratios in ratios_by_shop.items():
    generate_histogram(OUTPUT_DIR,
                       ratios,
                       f'Distribution du ratio prix / prix au poids pour les pièces en argent, {shop}',
                       'Ratio',
                       'Nombre de pièces',
                       f'histogram_{shop}.png'
                       )

generate_histogram(OUTPUT_DIR,
                   all_ratios,
                   'Distribution du ratio prix / prix au poids pour toutes les pièces en argent',
                   'Ratio',
                   'Nombre de pièces',
                   'output/histogram_tous_les_prix.png'
                   )

print(f"Fin de la génération. Les histogrammes ont été créés dans le dossier '{OUTPUT_DIR}'.")

json.dump(arbitrage, open("arbitrage.json", 'w', encoding='utf-8'), indent=4)
