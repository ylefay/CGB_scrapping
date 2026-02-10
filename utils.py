import pandas as pd
import numpy as np
import os
import re
import matplotlib.pyplot as plt
import math

def calculate_freedman_diaconis_bins(data):
    """
    Calcule le nombre de bins optimal en utilisant la règle de Freedman-Diaconis.
    """
    if len(data) < 2:
        return 5

    np_data = np.array(data)

    # Calculer l'écart interquartile
    q1, q3 = np.percentile(np_data, [25, 75])
    iqr = q3 - q1

    if iqr > 0:
        # Largeur du bin selon Freedman-Diaconis
        bin_width = 2 * iqr / (len(np_data) ** (1 / 3))

        # Nombre de bins
        num_bins = math.ceil((np.max(np_data) - np.min(np_data)) / bin_width)

        # S'assurer d'un minimum de 5 bins pour la lisibilité
        if num_bins < 5:
            num_bins = 5
    else:
        # Cas où toutes les valeurs sont identiques
        num_bins = 5

    return num_bins


def clean_and_calculate_price(price_str, fees_str=None):
    """
    Nettoie une chaîne de caractères contenant un prix et la convertit en float.
    Si des frais sont fournis, calcule le prix final.
    Exemples : '490 €' et '18%' -> 490 * 1.18
    """
    if not isinstance(price_str, str):
        return None

    clean_price = re.sub(r'[^\d,.]', '', price_str).replace(',', '.')
    if not clean_price:
        return None

    price = float(clean_price)

    if fees_str and isinstance(fees_str, str):
        clean_fees = re.sub(r'[^\d.]', '', fees_str)
        if clean_fees:
            fees = float(clean_fees) / 100.0
            return price * (1 + fees)

    return price


def load_data(file_path, delimiter, date_col, value_col):
    """
    Charge et traite les fichiers CSV.
    """
    try:
        df = pd.read_csv(file_path, delimiter=delimiter)
        df['Year'] = pd.to_datetime(df[date_col]).dt.year
        df = df.groupby('Year').agg({value_col: np.mean})
        return df
    except FileNotFoundError:
        print(f"Erreur : Le fichier '{file_path}' n'a pas été trouvé.")
        return None


def generate_histogram(OUTPUT_DIR, data, title, x_label, y_label, file_name):
    """
    Génère et sauvegarde un histogramme avec une ligne horizontale
    et une sous-parcelle pour le zoom.
    """
    if len(data) < 5:
        print(f"Moins de 5 données trouvées. La génération de l'histogramme pour '{file_name}' n'est pas pertinente.")
        return

    data = np.array(data)
    data = data[data <= 50]

    # Crée la figure et les sous-parcelles
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={'width_ratios': [3, 1]})

    # Histogramme principal
    ax1.hist(data, bins=100, edgecolor='black', alpha=0.7)
    ax1.set_title(title)
    ax1.set_xlabel(x_label)
    ax1.set_ylabel(y_label)
    ax1.grid(axis='y', alpha=0.75)
    ax1.axvline(x=1., color='r', linestyle='--', linewidth=2, label="x=1")
    ax1.legend()

    # Sous-parcelle zoomée
    data_zoomed = data[data <= 1.25]
    ax2.hist(data_zoomed, bins=50, edgecolor='black', alpha=0.7)
    ax2.set_title('Zoom sur les données ≤ 1.25')
    ax2.set_xlabel(x_label)
    ax2.set_ylabel(y_label)
    ax2.grid(axis='y', alpha=0.75)
    ax2.axvline(x=1.0, color='r', linestyle='--', linewidth=2, label='x=1')
    ax2.legend()

    plt.tight_layout()

    safe_file_name = re.sub(r'[\\/:*?"<>|]', '', file_name)
    plt.savefig(os.path.join(OUTPUT_DIR, safe_file_name))
    plt.close(fig)
    print(f"Histogramme pour '{file_name}' généré.")
