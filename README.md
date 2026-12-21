# MYC

Appli perso de coaching (feed vidéo, routine, Savoir, Studio, amis et messages chiffrés).
PWA installable sur téléphone. Backend : Firebase, plan gratuit Spark. Pas d'IA pour l'instant.

## Ce qu'il y a dedans
- Connexion e-mail + mot de passe (e-mail vérifié obligatoire) ou Google
- Données perso : visibles par la seule personne connectée (règles Firestore)
- Messages chiffrés de bout en bout (ECDH P-256 → AES-GCM) : le serveur ne voit que du texte illisible
- Signalements + panneau de modération (admin uniquement)
- En-têtes de sécurité (CSP, HSTS, anti-iframe…), données en UE (Paris)
- Pages légales : `/legal`

## Mise en ligne (une seule fois, ~20 min)

1. **Créer le projet** : https://console.firebase.google.com → Ajouter un projet (plan Spark gratuit, pas de carte).
2. **Firestore** : Build → Firestore Database → Créer → région `europe-west9 (Paris)` → mode production.
3. **Auth** : Build → Authentication → Commencer → activer *E-mail/Mot de passe* et *Google*.
4. **Clés web** : Paramètres du projet → Vos applications → `</>` → copier `apiKey`, `authDomain`, `projectId`, `appId` dans `public/config.js`.
5. **Nom du projet** : remplacer `A_REMPLIR` dans `.firebaserc` par l'ID du projet.
6. **Déployer** (depuis ce dossier) :
   ```bash
   npx firebase-tools@14 login
   ```
   ```bash
   npx firebase-tools@14 deploy --only hosting,firestore
   ```
   → l'appli est sur `https://<ID>.web.app`.
7. **Te mettre admin** : crée ton compte dans l'appli, puis console → Authentication → copie ton UID → Firestore → collection `admins` → document avec ton UID comme ID (champ quelconque, ex. `ok: true`).
8. **Domaine perso (optionnel)** : Hosting → Ajouter un domaine, puis l'ajouter dans Authentication → Paramètres → Domaines autorisés.

## Installer sur le téléphone
- iPhone : ouvrir le lien dans Safari → Partager → *Sur l'écran d'accueil*
- Android : Chrome → menu ⋮ → *Installer l'application*

## Modifier l'appli
- Source : `src/myc.html` (appli), `src/auth.html` + `src/auth.css` (connexion)
- Reconstruire : `python3 tools/build.py` → régénère `public/index.html`, `app.js`, `app.css`, `legal.html`
- Puis redéployer (étape 6). Penser à monter `version` dans `config.js` et le cache dans `sw.js`.

## Limites du gratuit (Spark)
50 000 lectures / 20 000 écritures Firestore par jour, 1 Go stocké, 10 Go/mois d'hébergement. Largement assez pour un cercle d'amis.
