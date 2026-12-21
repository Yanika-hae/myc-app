# Sécurité de MYC

## Modèle
- La config Firebase dans `config.js` est publique par nature : la sécurité repose sur `firestore.rules` + l'authentification.
- Refus par défaut : toute collection non listée est inaccessible.

## Règles (résumé)
| Donnée | Lecture | Écriture |
|---|---|---|
| `data/users/{uid}/*` (données perso) | soi seul | soi seul |
| `pub/{uid}` (profil public, clé publique) | membres vérifiés | soi seul, champs + tailles limités |
| `dm/{uid}/m/*` (messages) | auteur, destinataire, admin | création par l'auteur, chiffré uniquement (`to,c,iv,at`), jamais modifiable |
| `reps/{uid}` (signalements) | soi, admin | soi |
| `admins/{uid}` | soi | personne (console uniquement) |

## Chiffrement des messages
- Clé ECDH P-256 générée sur l'appareil, clé privée gardée dans l'espace privé de la personne, jamais exportée.
- Clé partagée → AES-GCM 256, IV aléatoire par message.
- Un signalement transmet volontairement le texte du message signalé à l'admin.

## Hébergement
CSP stricte (`script-src 'self'`), HSTS, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `Permissions-Policy` (micro limité au site).

## Testé (émulateurs)
8 attaques depuis un 2e compte → toutes refusées : lire / écrire les données d'un autre, lister ses messages, envoyer un message en clair, modifier son profil, se rendre admin, lire les signalements, collection inconnue.

## Signaler une faille
marieyanikacharles@gmail.com
