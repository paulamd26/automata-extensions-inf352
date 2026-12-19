# Présentation vidéo : AMEDEGNATO_Paul

La vidéo doit présenter toutes les fonctionnalités du projet, en expliquant
le problème, le code exécuté et le résultat obtenu. Ce dossier contient le guide
de préparation ; le fichier vidéo reste à enregistrer et à publier.

- Titre YouTube et nom du fichier : `AMEDEGNATO_Paul` et `AMEDEGNATO_Paul.mp4`.
- Vidéo YouTube publique : lien à ajouter après publication.
- Copie GitHub : fichier à joindre à une Release du dépôt après enregistrement.
- Commentaire contenant le lien du dépôt : à publier puis à épingler sous la vidéo.

## Préparer la démonstration

Depuis la racine du projet, activer `.venv`, puis lancer :

```bash
python -m pytest -q
python -m jupyterlab examples/
```

Sélectionner le noyau Python de `.venv` et exécuter les deux notebooks avant
l'enregistrement. Agrandir la police, masquer les notifications et vérifier
le son ainsi que la lisibilité du code avec un court essai.

Utiliser [Demonstration_INF352.ipynb](../examples/Demonstration_INF352.ipynb)
pour les exercices illustrés, et
[Tous_les_algorithmes.ipynb](../examples/Tous_les_algorithmes.ipynb)
pour les variantes et les fonctions restantes. Le
[PDF de référence](../docs/Documentation_INF352.pdf) permet de retrouver
l'implémentation et l'exemple autonome de chaque API.

## Déroulé proposé

Ce parcours couvre les 62 numéros en les regroupant par problème.
Prévoir environ 45 à 60 minutes et adapter le rythme aux démonstrations.
Pour chaque thème, annoncer un résultat attendu, exécuter le code, puis
commenter ce qui apparaît à l'écran.

| Thème | Démonstration et résultat à expliquer | Numéros du sujet |
|---|---|---|
| Introduction | Présenter l'objectif, l'héritage des classes et la séparation avec automata-lib. Montrer le README et l'installation. | — |
| Lire un mot | Compter les `a`, comparer `aab` et `ab`, afficher une trace et l'animation HTML. | 15–16 |
| Explorer et nettoyer | Montrer un état inaccessible ; comparer BFS/DFS, accessibilité, coaccessibilité, états utiles, cycles et SCC. Expliquer l'émondage et le sous-automate induit. | 01–14, 17–19 |
| Comparer les langages | Compléter un DFA partiel, prendre son complément, construire un produit, décider inclusion et égalité, produire un contre-exemple et comparer l'isomorphisme. Montrer préfixe-clos et universalité. | 20–28, 38 |
| Minimiser | Lire la table des paires, fusionner les classes, comparer les deux minimisations et l'automate résiduel. | 29–32, 50, 59–60 |
| Passer du non-déterminisme au DFA | Lire les ε-transitions, calculer une fermeture, supprimer les ε, déterminiser et montrer Thompson. Expliquer la réutilisation des fermetures pendant la déterminisation. | 33–37, 51–52 |
| Combiner les langages | Tester union, intersection, différence, concaténation, étoile, miroir et quotients sur des mots courts ; montrer aussi shuffle et produit synchronisé. | 36, 42–48 |
| Expressions et équations | Montrer AST, analyse, simplification, dérivées, conversions en automates, élimination d'états, Arden et systèmes d'équations. Comparer les heuristiques regex en rappelant leurs limites. | 39, 49, 53–54, 57–58 |
| Grammaires | Convertir dans les deux sens, dériver `aab`, dessiner son arbre ; montrer le parseur, la simplification et les grammaires fortement régulières. | 55–56 |
| Dessins et exports | Exporter DOT, SVG, PNG, PDF, TikZ et LaTeX ; expliquer le rôle de Graphviz. Montrer les GNFA et les mots acceptés les plus courts. | 40–41 et compléments |
| Algèbre | Vérifier un morphisme, construire un quotient et une projection ; calculer le monoïde et sa loi de composition. | 61–62 |
| Validation | Montrer les tests numérotés et les exemples d'API, lancer la suite, présenter les limites et retrouver la documentation. | Ensemble du projet |

Le notebook des 62 algorithmes complète ce parcours : vérifier que chaque numéro
a été exécuté et expliqué. Les API complémentaires sont recensées dans la
Partie II du PDF ; elles doivent également apparaître dans les thèmes concernés.
Les variantes et alias peuvent être présentés ensemble.

## Conserver une copie sur GitHub

Le dépôt du projet est :
<https://github.com/paulamd26/automata-extensions-inf352>.

Les vidéos de ce dossier sont ignorées par Git. Une copie uniquement locale
ne suffit donc pas pour le rendu. Le mode de sauvegarde retenu est une
[Release GitHub](https://github.com/paulamd26/automata-extensions-inf352/releases).

1. Enregistrer et vérifier le fichier final `AMEDEGNATO_Paul.mp4` dans ce dossier.
2. Publier la version finale du code et de la documentation sur GitHub.
3. Depuis la page Releases du dépôt, préparer une nouvelle Release sur cette version.
4. Joindre le fichier vidéo et publier la Release. Chaque fichier doit rester
   inférieur à 2 Gio ; découper la vidéo si nécessaire.
5. Télécharger la pièce jointe pour vérifier que la copie fonctionne, puis ajouter
   son lien en tête de ce document et dans le README principal.

GitHub bloque les fichiers de plus de 100 Mio dans Git classique. Les Releases
permettent de conserver une vidéo sans alourdir l'historique du code.
Voir les documentations officielles sur les
[fichiers volumineux](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
et les [Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).

## Publier le rendu sur YouTube

Les consignes fixent l'échéance au **20 décembre à 23 h 59**.
Utiliser le compte de la promotion et intervenir uniquement sur sa propre vidéo.

1. Importer le fichier et saisir le titre exact **AMEDEGNATO_Paul**.
2. Indiquer que la vidéo n'est pas conçue pour les enfants, puis choisir
   la visibilité **Public** et publier.
3. Ouvrir la vidéo publiée et ajouter ce commentaire :

   ```text
   https://github.com/paulamd26/automata-extensions-inf352
   ```

4. Épingler ce commentaire depuis son menu, puis vérifier la mention d'épinglage.
5. En navigation privée, vérifier la lecture de la vidéo, le commentaire épinglé,
   l'accès public au dépôt et le téléchargement de la copie GitHub.
6. Ajouter les liens effectifs de la vidéo et de sa copie GitHub en tête de ce
   document et dans le README principal.

Le commentaire épinglé est la seule trace de rendu prévue par les consignes ;
aucun dépôt sur Moodle n'est demandé.
