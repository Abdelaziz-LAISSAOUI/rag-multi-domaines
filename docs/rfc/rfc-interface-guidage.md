# RFC : interface de guidage commune aux trois domaines

Statut : **brouillon, à décider par les trois binômes B**. Étiquettes : `rfc`,
`coeur`. Rien n'est encore codé.

## Problème

Un utilisateur qui ouvre la plateforme ne sait ni ce que couvre le domaine, ni
quoi demander. Nos essais montrent aussi qu'une question trop large reçoit une
réponse incomplète. Les consignes demandent un composant unique, dont tout le
contenu vient du profil de domaine.

## Proposition

Une page web légère (HTML, CSS, JavaScript, sans framework), servie par l'API
FastAPI déjà en place, à l'adresse `/guide`. Elle affiche :

1. le choix du domaine, avec sa description et ses sources principales ;
2. les facettes et des exemples de questions cliquables ;
3. les skills disponibles et ce qu'on peut leur demander ;
4. les avertissements du domaine, bien visibles ;
5. un conseil : une question courte et précise à la fois.

Un clic sur une question la copie et propose d'ouvrir LibreChat. Le
pré-remplissage direct dans LibreChat reste à vérifier.

### Nouvelle section facultative du profil

```yaml
guidance:
  description: "Normes, prévention et performance énergétique du bâtiment."
  main_sources:
    - name: "Ministère : RE2020"
      url: "https://www.ecologie.gouv.fr/politiques-publiques/reglementation-environnementale-re2020"
  topics:
    - label: "Prévention"
      questions:
        - "Quels sont les neuf principes généraux de prévention ?"
    - label: "RE2020"
      questions:
        - "Que mesure l'indicateur DH ?"
  skills:
    - id: rag
      label: "Questions-réponses"
      help: "Posez une question précise ; la réponse cite ses sources."
  warnings:
    - "Vérifiez toujours la norme officielle avant des travaux."
```

Sans cette section, la page affiche le nom du domaine et ses facettes.

### Nouvelles routes

| Route | Réponse |
| --- | --- |
| `GET /domains` | Identifiant, nom, description, et si le domaine est actif |
| `GET /domains/{id}` | Contenu de guidage du domaine, ou 404 |

Les routes ne renvoient que ces champs, jamais le profil entier. L'identifiant
doit figurer dans la liste des profils existants.

## Fichiers touchés

`src/core/domain_profile.py`, `main.py`, `static/guide/` (nouveau),
`domains/*.yaml`, `tests/`.

## Effet sur les trois domaines

| Domaine | À fournir |
| --- | --- |
| Bâtiment | Section `guidance` : proposée par notre binôme |
| Médicaments | Section `guidance`, avec un avertissement médical obligatoire |
| SVT | Créer le profil, puis la section `guidance` et le niveau visé |

Test de généricité : ajouter un quatrième fichier YAML doit suffire pour faire
apparaître un nouveau domaine, sans toucher au code.

## Alternatives écartées

- **Préréglages LibreChat** : rapides, mais ils ne montrent ni facettes, ni
  sources, ni avertissements, et se configurent à part du profil.
- **Application React ou Streamlit** : un outil de plus à installer et à
  maintenir pour une page simple.

## Questions à trancher

1. Les trois binômes acceptent-ils une page web légère ?
2. Un seul domaine est actif par processus aujourd'hui. Lance-t-on un processus
   par domaine, ou ajoute-t-on le domaine en paramètre de l'API ? Proposition :
   un processus par domaine pour commencer ; la page signale les domaines
   inactifs.
3. Ces routes sont-elles publiques ? Proposition : oui, car elles ne
   renvoient que du texte d'aide.
