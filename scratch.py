import requests
from bs4 import BeautifulSoup
import re
import time
import json
import urllib.parse

# Base URL du site
BASE_URL = "https://www.cgb.fr/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

# Crée une session pour conserver les cookies
session = requests.Session()
all_database = {}

# =========================================================================
# === MODE DE DÉBOGAGE ===
# Si vous souhaitez déboguer une seule pièce, entrez son URL ici.
# Laissez None pour un scraping complet.
DEBUG_URL = None  # <-- Insérez l'URL de la pièce ici pour le mode débogage
# =========================================================================

# === CIBLES DE SCRAPING AVEC LES VALEURS CTRL SPÉCIFIÉES ===
# Liste des critères de recherche pour le critère2 avec leurs ctrl associés
SCRAPING_TARGETS = [
    {
        "critere1_key": "FRANÇOIS Ier LE RESTAURATEUR DES LETTRES,$,FRANÇOIS IER LE RESTAURATEUR DES LETTRES",
        "critere2_key": "Teston,$,Teston",
        "critere_name": "Teston",
        "critere1_ctrl": "eaa2c1d13ead15d80b1ecda5c65d0ba1",
        "critere2_ctrl": "4db2596df407edbb6de2452bb5c3a7c5"
    },
    {
        "critere1_key": "FRANÇOIS Ier LE RESTAURATEUR DES LETTRES,$,FRANÇOIS IER LE RESTAURATEUR DES LETTRES",
        "critere2_key": "Teston de Bretagne,$,Teston de Bretagne",
        "critere_name": "Teston de Bretagne",
        "critere1_ctrl": "eaa2c1d13ead15d80b1ecda5c65d0ba1",
        "critere2_ctrl": "28e142db77e6cb6cfbc7beb22150af20"
    },
    {
        "critere1_key": "FRANÇOIS Ier LE RESTAURATEUR DES LETTRES,$,FRANÇOIS IER LE RESTAURATEUR DES LETTRES",
        "critere2_key": "Teston du Dauphiné,$,Teston du Dauphiné",
        "critere_name": "Teston du Dauphiné",
        "critere1_ctrl": "eaa2c1d13ead15d80b1ecda5c65d0ba1",
        "critere2_ctrl": "290c0a9b4ecfb0ebfc582a908a351bc5"
    }
]


def process_single_piece(session, url):
    """Scrapes et traite une seule pièce en mode débogage ou normal."""
    try:
        piece_response = session.get(url, headers=HEADERS)
        piece_response.raise_for_status()
        piece_soup = BeautifulSoup(piece_response.text, 'html.parser')

        piece_data = {
            'type_vente': 'Non renseigné',
            'prix_vente': 'Non renseigné',
            'date_vente': 'Non renseignée',
            'frais_acheteur': 'Non renseignés',
            'atelier': 'Non renseigné',
            'etat': 'Non renseigné',
            'prix_de_depart': 'Non renseigné',
            'prix_d_adjudication': 'Non renseigné',
            'offre_maximum': 'Non renseigné'
        }

        # --- EXTRACTION DE L'ATELIER ET DE L'ÉTAT ---
        atelier_info = piece_soup.find('span', string='Nom de l\'atelier/ville : ')
        if atelier_info:
            piece_data['atelier'] = atelier_info.find_next_sibling('span').get_text(strip=True)

        etat_info_div = piece_soup.find('div', class_=re.compile(r'bouton.*couleur'))
        if etat_info_div:
            etat_tag = etat_info_div.find('a', class_=re.compile(r'fancyboxcg'))
            if etat_tag:
                etat_text = etat_tag.get_text(strip=True)
                etat_match = re.search(r'^[^\s<]+', etat_text)
                if etat_match:
                    piece_data['etat'] = etat_match.group(0)

        # --- DÉTECTION DU TYPE DE VENTE ---
        prixvente_div = piece_soup.find('div', id='prixvente')
        livewait_div = piece_soup.find('div', id='livewait')
        info_auction_table = piece_soup.find('div', id='infoauction')
        zoneprix_div = piece_soup.find('div', id='zoneprix')

        if prixvente_div:
            piece_data['type_vente'] = 'Vente directe'
            prix_match = re.search(r'Prix\s*:\s*<span[^>]+>([\d\s]*\.?\d*)', str(prixvente_div))
            if prix_match:
                piece_data['prix_vente'] = prix_match.group(1).strip()
            date_match = re.search(r'notre boutique internet \((\d{4})\)', str(prixvente_div))
            if date_match:
                piece_data['date_vente'] = date_match.group(1)
            piece_data['frais_acheteur'] = '0%'

        elif livewait_div:
            piece_data['type_vente'] = 'Enchère en cours'

            end_date_div = piece_soup.find('div', id='thisistheend')
            if end_date_div:
                year_match = re.search(r'(\d{4})', end_date_div.get_text())
                if year_match:
                    piece_data['date_vente'] = year_match.group(0)

            start_price_td = piece_soup.find('td', string=re.compile(r'Prix de d'))
            if start_price_td:
                price_span = start_price_td.find_next_sibling('td').find('span', class_='donnees')
                if price_span:
                    price = price_span.get_text(strip=True).replace('\xa0', ' ')
                    piece_data['prix_de_depart'] = price

            piece_data['prix_d_adjudication'] = 'Pas d\'offre'
            piece_data['offre_maximum'] = 'Pas d\'offre'

        elif info_auction_table:
            piece_data['type_vente'] = 'Enchère'
            rows = info_auction_table.find_all('tr')
            for row in rows:
                cells = row.find_all('td')
                if len(cells) == 2:
                    label = cells[0].get_text(strip=True)
                    value = cells[1].get_text(strip=True)
                    if label == 'Estimation :':
                        piece_data['prix_de_depart'] = value.replace('\xa0', ' ').strip()
                    elif label == 'Prix :':
                        if value.lower() != 'pas d\'offre':
                            piece_data['prix_d_adjudication'] = value.replace('\xa0', ' ').strip()
                    elif label == 'Offre maximum :':
                        piece_data['offre_maximum'] = value.replace('\xa0', ' ').strip()
                    elif label == 'Fin de la vente :':
                        year_match = re.search(r'\b(19|20)\d{2}\b', value)
                        if year_match:
                            piece_data['date_vente'] = year_match.group(0)
        elif zoneprix_div:
            piece_data['type_vente'] = 'Enchère'
            date_match = re.search(r'\((199\d|20\d{2})\)', zoneprix_div.get_text())
            if date_match:
                piece_data['date_vente'] = date_match.group(1)
            text_content = zoneprix_div.get_text()
            prix_depart_match = re.search(r'Prix de d\u00e9part\s*:\s*([\d\s\.]*)\u00a0\u20ac', text_content)
            if prix_depart_match:
                piece_data['prix_de_depart'] = prix_depart_match.group(1).strip()
            prix_realise_match = re.search(r'Prix r\u00e9alis\u00e9\s*:\s*([\d\s\.]*)\u00a0\u20ac', text_content)
            if prix_realise_match:
                piece_data['prix_d_adjudication'] = prix_realise_match.group(1).strip()
            offre_max_match = re.search(r'Offre maximum\s*:\s*([\d\s\.]*)\u00a0\u20ac', text_content)
            if offre_max_match:
                piece_data['offre_maximum'] = offre_max_match.group(1).strip()

        if piece_data['type_vente'] == 'Enchère':
            frais_div = piece_soup.find('span', string=re.compile(r'frais de participation à la vente'))
            if frais_div:
                frais_match = re.search(r'(\d+)%', frais_div.get_text())
                if frais_match:
                    piece_data['frais_acheteur'] = f"{frais_match.group(1)}%"
            else:
                pas_de_frais = piece_soup.find(text=re.compile(r'PAS DE FRAIS ACHETEUR'))
                if pas_de_frais:
                    piece_data['frais_acheteur'] = '0%'
                else:
                    piece_data['frais_acheteur'] = '0%'

        return piece_data

    except requests.exceptions.RequestException as e:
        return {'error': f"Erreur lors du scraping de l'URL {url}: {e}"}


def scrape_category(critere1_key, critere2_key, critere_name, critere1_ctrl, critere2_ctrl):
    """Fonction qui gère le scraping complet pour une catégorie."""
    global session
    all_piece_urls = []

    print(f"\n--- ÉTABLISSEMENT DE LA SESSION ET APPLICATION DES CRITÈRES pour la catégorie : {critere_name} ---")
    try:
        session.get(BASE_URL + "archive,royales-francaises.html", headers=HEADERS).raise_for_status()
        time.sleep(0.1)
        session.get(BASE_URL + "navigation_critere.php", params={
            "critere1": critere1_key,
            "ctrl": critere1_ctrl}, headers=HEADERS).raise_for_status()
        time.sleep(0.1)
        final_response = session.get(BASE_URL + "navigation_critere.php",
                                     params={"critere2": critere2_key, "ctrl": critere2_ctrl},
                                     headers=HEADERS)
        final_response.raise_for_status()
        print("Session et critères de recherche appliqués avec succès.")

    except requests.exceptions.RequestException as e:
        print(f"Erreur lors de l'établissement de la session ou de l'application des critères : {e}")
        return

    print("-" * 30)

    print("--- RÉCUPÉRATION DU NOMBRE TOTAL DE PAGES ---")
    soup = BeautifulSoup(final_response.text, 'html.parser')
    page_info_span = soup.find('span', class_='compteurpage')
    total_pages = 1
    if page_info_span:
        page_text = page_info_span.get_text(strip=True)
        match = re.search(r'1 sur (\d+)', page_text)
        if match:
            total_pages = int(match.group(1))
            print(f"Nombre total de pages à scraper : {total_pages}")
        else:
            print("Nombre total de pages non trouvé. Traitement d'une seule page.")
    else:
        print("Balise de pagination non trouvée. Traitement d'une seule page.")
    print("-" * 30)

    print(f"--- SCRAPING DES {total_pages} PAGES POUR COLLECTER LES URLS ---")
    for page_num in range(1, total_pages + 1):
        print(f"  > Page {page_num}/{total_pages}...")
        page_url = f"{BASE_URL}navigation_page.php?page={page_num}"
        referer_headers = HEADERS.copy()
        referer_headers[
            'Referer'] = f"{BASE_URL}navigation_page.php?page={page_num - 1}" if page_num > 1 else f"{BASE_URL}navigation_critere.php?critere2={urllib.parse.quote_plus(critere2_key)}&ctrl={critere2_ctrl}"
        try:
            page_response = session.get(page_url, headers=referer_headers)
            page_response.raise_for_status()
            page_soup = BeautifulSoup(page_response.text, 'html.parser')
            main_div = page_soup.find('div', class_='flexRow flexWrap flexJustifySA flexAlignCtSA')
            if main_div:
                links = main_div.find_all('a', href=re.compile(r'.*,a\.html'))
                for link in links:
                    href = link.get('href')
                    full_url = BASE_URL + href
                    all_piece_urls.append(full_url)
        except requests.exceptions.RequestException as e:
            print(f"Erreur lors du scraping de la page {page_num} : {e}")
        time.sleep(0.1)

    print("-" * 30)
    print(f"Total de {len(all_piece_urls)} URLs de pièces collectées pour '{critere_name}'.")

    print("--- SCRAPING DES DONNÉES DE CHAQUE PIÈCE ---")
    for i, url in enumerate(all_piece_urls):
        print(f"  > Pièce {i + 1}/{len(all_piece_urls)}: {url}")

        key_match = re.search(r',(.+),a\.html', url)
        if key_match:
            key = key_match.group(1)
        else:
            key = f"unknown_{i}"

        piece_data = process_single_piece(session, url)

        # Ajout des données à la base de données consolidée
        all_database[key] = piece_data

        time.sleep(0.1)


# =========================================================================
# Démarrage du script
# =========================================================================
if DEBUG_URL:
    print(f"--- MODE DÉBOGAGE: Traitement de la pièce {DEBUG_URL} ---")

    try:
        session.get(BASE_URL + "archive,royales-francaises.html", headers=HEADERS).raise_for_status()
        time.sleep(0.1)
    except requests.exceptions.RequestException as e:
        print(f"Erreur lors de l'établissement de la session : {e}")
        exit()

    result = process_single_piece(session, DEBUG_URL)
    print("--- Résultat du débogage ---")
    print(json.dumps(result, indent=4, ensure_ascii=False))
    print("-" * 30)
    print("Débogage terminé. Le script n'a pas généré de fichier JSON.")
else:
    # Mode de scraping complet
    for target in SCRAPING_TARGETS:
        scrape_category(target["critere1_key"], target["critere2_key"], target["critere_name"], target["critere1_ctrl"],
                        target["critere2_ctrl"])

    print("-" * 30)
    print("Scraping de toutes les catégories terminé. Création du fichier de sortie unique.")
    print(f"Nombre total de pièces dans la base de données : {len(all_database)}")
    with open('cgb_testons_complets.json', 'w', encoding='utf-8') as f:
        json.dump(all_database, f, indent=4, ensure_ascii=False)
    print("Données sauvegardées dans 'cgb_testons_complets.json'.")