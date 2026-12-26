# Budgets théoriques du catalogue

Base de comparaison sur `develop` au commit `86f82726752b0d81ebbcf4b4546e884e201a2603`. Le 26 décembre 2026, capacité `game-balance-tooling` vérifiée sur Agent Toolkit 0.11.1 au commit `523e0e49f1f8b31658f267d4bbf9733318e4a02c`. Contrôle local facultatif avec Git et un clone privé autorisé. Aucun accès privé requis dans la CI publique.

## Reproduire depuis la racine

```powershell
$env:AGENT_TOOLKIT_DIR = 'D:\chemin\agent-toolkit'
python -m tools.budget_toolkit --toolkit $env:AGENT_TOOLKIT_DIR
python -m pytest -q tests
```

Python 3.11+, Git, dépendances du projet, pytest et hypothesis pour la suite complète. L’adaptateur lit les modules au commit épinglé en mémoire. Il passe par `CardDatabase.create_card` avec les statistiques de base et les mots-clés du moteur, sans ouvrir de sauvegarde. Le test isole la classe `BalanceFormulas` de `core/balance.py` via l’AST, avec annotations différées. Cela évite de charger le simulateur, ses dépendances graphiques et son annotation `Any` non importée. Aucun correctif apporté au simulateur.

## Mesures et limites

Windows, Python 3.11.1, SDL dummy. 62 tests réussis avant, 65 après avec clone, dont les 14 tests de progression. Sans clone, les deux nouveaux tests publics passent et le test de parité est ignoré. Sur 90 cartes, les deux calculs donnent 14 budgets dans la tolérance et 76 hors limite. Aucun paramètre de jeu modifié. Budgets, verdicts et recommandations identiques. Tolérance numérique absolue de 10⁻¹² pour les scores et différences. Un doublon et un coût négatif sont rejetés.

Un dépassement signale un écart à la grille historique. Les effets de statut et les synergies ne sont pas chiffrés par cette grille. Aucun taux de victoire, parcours graphique humain ou conclusion sur les récompenses. Pour revenir au témoin sans accès privé, lancer `python -m pytest -q tests/test_budget_toolkit.py -k catalogue_profile` et conserver `BalanceFormulas.validate_card`.

## Maintenance

Le profil reste dans ce dépôt. Aucun changement de l’outil générique. Conserver les deux commandes, vérifier le catalogue, les tests et les écarts avant un changement de SHA. Aucune synchronisation automatique. La réversion de la PR retire uniquement le contrôle optionnel et sa documentation.
