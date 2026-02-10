This is a script to scrap the database of the Numismatic french website [cgb.fr](cgb.fr).
You can specify the target you want to scrap via the YAML configuration file `scraping_targets.yaml`.
Below is an example of a configuration to scrap all gold royals french coins, and separately,
all "teston" silver coins from Francis the first, including three distinct categories:
simple testons, testons from Britanny and testons du Dauphiné.

```
# scraping_targets.yaml

or_royales.json:
  archive,royales-francaises.html:
    - - critere5: "or,$,or"
        ctrl: "d01cb5aa962997193b1942b8dfb0acb9"
  archive,romaines.html:
    - - critere5: "or,$,or"
        ctrl: "d01cb5aa962997193b1942b8dfb0acb9"

cgb_testons_complets.json:
  archive,royales-francaises.html:
    - - critere1: "FRANÇOIS Ier LE RESTAURATEUR DES LETTRES,$,FRANÇOIS IER LE RESTAURATEUR DES LETTRES"
        ctrl: "eaa2c1d13ead15d80b1ecda5c65d0ba1"
      - critere2: "Teston,$,Teston"
        ctrl: "4db2596df407edbb6de2452bb5c3a7c5"
    - - critere1: "FRANÇOIS Ier LE RESTAURATEUR DES LETTRES,$,FRANÇOIS IER LE RESTAURATEUR DES LETTRES"
        ctrl: "eaa2c1d13ead15d80b1ecda5c65d0ba1"
      - critere2: "Teston de Bretagne,$,Teston de Bretagne"
        ctrl: "28e142db77e6cb6cfbc7beb22150af20"
    - - critere1: "FRANÇOIS Ier LE RESTAURATEUR DES LETTRES,$,FRANÇOIS IER LE RESTAURATEUR DES LETTRES"
        ctrl: "eaa2c1d13ead15d80b1ecda5c65d0ba1"
      - critere2: "Teston du Dauphiné,$,Teston du Dauphiné"
        ctrl: "290c0a9b4ecfb0ebfc582a908a351bc5"
```

Below is an example of the ouput formatted in json:

```
{
    "v24_1182": {
        "type_vente": "Enchère",
        "prix_vente": "Non renseigné",
        "date_vente": "2005",
        "frais_acheteur": "0%",
        "atelier": "Tours",
        "etat": "TTB/TTB+",
        "prix_de_depart": "800.00",
        "prix_d_adjudication": "1 035.00",
        "offre_maximum": "1 509.00"
    },
    "v25_0908": {
        "type_vente": "Enchère",
        "prix_vente": "Non renseigné",
        "date_vente": "2006",
        "frais_acheteur": "0%",
        "atelier": "Rouen",
        "etat": "TB+/TTB",
        "prix_de_depart": "350.00",
        "prix_d_adjudication": "459.00",
        "offre_maximum": "601.00"
    },
    ...
```