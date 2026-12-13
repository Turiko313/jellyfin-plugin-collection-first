# Collection en premier

Extension pour Jellyfin 12.4.0 et .NET 10. Les suggestions de la fiche d’un film commencent par les autres films de ses collections, y compris les films déjà vus.

## Installation

Dans Jellyfin Web, ouvrir **Tableau de bord → Extensions → Gérer les dépôts → Nouveau dépôt**. Donner au dépôt le nom **Collection en premier** et saisir son adresse.

~~~text
https://raw.githubusercontent.com/Turiko313/jellyfin-plugin-collection-first/main/manifest.json
~~~

Revenir dans **Extensions**, afficher toutes les extensions, ouvrir **Collection en premier**, installer et redémarrer Jellyfin. L’option est active par défaut. Pour la désactiver sans redémarrage, utiliser **Tableau de bord → Collection en premier**, décocher puis enregistrer.

## Fonctionnement

- Le serveur utilise l’ordre renvoyé par Jellyfin pour la fiche de la collection, avec les droits du profil connecté. Le film ouvert, les doublons par identifiant et les éléments virtuels sont écartés. L’état de lecture est conservé.
- Si plusieurs collections contiennent le film, les collections avec identifiant TMDb passent en premier. À priorité égale, le nom de tri de la collection détermine l’ordre. Les collections manuelles sont aussi prises en compte.
- Les suggestions classiques complètent les places disponibles, dans leur ordre initial. La limite du client est respectée. Une longue collection peut donc être tronquée.
- L’extension agit à chaque demande de suggestions de films via les routes Similar des contrôleurs Items et Movies. Elle ne modifie ni la lecture, ni l’historique, ni les collections. Aucun appel vers un service externe.
- Les clients qui utilisent leurs propres recommandations ou une fiche déjà en cache peuvent afficher un résultat différent. Si nécessaire, rouvrir la fiche après la mise à jour. Les requêtes sans profil utilisateur identifié conservent les résultats natifs.

## Développement

Exécuter package.ps1 avec PowerShell 7 et le SDK .NET 10 ou ultérieur. Publier l’archive exacte associée au manifeste. Le workflow teste le tableau de bord sous Chrome et les routes Jellyfin avec sept vidéos synthétiques et deux profils dans un réseau Docker isolé. Le script de test crée ses données sur un serveur vierge réservé à cet usage.
