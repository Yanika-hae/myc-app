#!/usr/bin/env python3
"""Construit la version autonome de MYC (public/) à partir de src/myc.html.

src/myc.html est l'appli d'origine (une seule page). Ce script :
- sépare le CSS (app.css) et le JavaScript (app.js) pour une politique CSP stricte ;
- adapte les textes et les documents légaux à l'hébergement Firebase ;
- ajoute l'écran de connexion (index.html) et la page légale publique (legal.html).
Usage : python3 tools/build.py
"""
import json, pathlib, re, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = (ROOT / 'src/myc.html').read_text(encoding='utf-8')
OUT = ROOT / 'public'

css = re.search(r'<style>(.*?)</style>', SRC, re.S).group(1)
js = re.search(r'<script>(.*)</script>', SRC, re.S).group(1)
body = re.search(r'<body[^>]*>(.*?)<script>', SRC, re.S).group(1)


def rep(s, a, b, n=1):
    c = s.count(a)
    if c != n:
        raise SystemExit(f'Texte introuvable ({c}x) : {a[:70]}')
    return s.replace(a, b)


R = [
    ("'La fiche complète se prépare quand l’app est ouverte dans Claude, connectée.'", "'La fiche complète arrivera avec les fonctions IA.'"),
    ("'Les tendances arrivent quand l’app est ouverte dans Claude, connectée.'", "'Les tendances IA arriveront dans une prochaine version.'"),
    ("' (Recherche indisponible ici : ouvre l’app dans Claude, connectée.)'", "' (La recherche IA arrivera dans une prochaine version.)'"),
    ("'Enregistrement refusé : demande à la propriétaire de MYC un accès « Contributeur ».'", "'Enregistrement refusé : vérifie ton e-mail ou reconnecte-toi.'"),
    ("'Les amis et les messages fonctionnent quand MYC est ouverte dans Claude, connectée à ton compte, et partagée avec tes amis.'", "(window.MYC&&window.MYC.local?'Les amis et les messages demandent un compte. Va dans Compte pour te connecter.':'Connexion à l’espace amis impossible pour le moment. Vérifie ta connexion internet.')"),
    ("Personne d’autre pour l’instant. Partage MYC depuis le menu Partager de Claude pour inviter tes amis.", "Personne d’autre pour l’instant. Invite tes amis avec le bouton ci-dessus."),
    ("Seules les personnes avec qui tu partages MYC apparaissent ici.", "Seules les personnes inscrites qui ont rejoint l’espace amis apparaissent ici."),
    ("Tu es ${G('connectée','connecté','connecté·e')} avec ton compte Claude. Pas de mot de passe à retenir : la connexion passe par Claude.", "Tu es ${G('connectée','connecté','connecté·e')} à ton compte MYC."),
    ("'Non connectée. Ouvre MYC dans Claude, avec ton compte, pour synchroniser tes données et retrouver tes amis.'", "(window.MYC&&window.MYC.local?'Mode sans compte : tes données restent sur ce téléphone.':'Connexion en cours…')"),
    ("Pour couper totalement l’accès d’une personne, retire-la aussi du partage dans Claude.", "Pour couper totalement l’accès d’une personne, désactive aussi son compte dans la console Firebase (Authentication)."),
    ("$('cpN').textContent='Compte supprimé. Ferme et rouvre MYC pour repartir de zéro.'",
     "try{await SO.db?.doc('names/'+SO.me).delete()}catch(e3){}try{await window.MYC.deleteUser();$('cpN').textContent='Compte supprimé.';setTimeout(()=>location.reload(),1500)}catch(e2){$('cpN').textContent=e2?.code==='auth/requires-recent-login'?'Données effacées. Déconnecte-toi, reconnecte-toi, puis clique à nouveau pour supprimer le compte.':'Données effacées.'}"),
    ("shText=String(t||'').trim()+'\\n— partagé depuis MYC';", "shText=String(t||'').trim()+'\\n— partagé depuis MYC · '+location.origin;"),
    # documents légaux
    ("<p>L’application et ses données sont hébergées par Anthropic PBC (service Claude), San Francisco, États-Unis. Coordonnées sur anthropic.com.</p>",
     "<p>L’application est hébergée par Firebase Hosting et ses données par Cloud Firestore, services de Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Irlande. Les données sont stockées dans l’Union européenne.</p>"),
    ("<p>MYC n’est pas publique : seules les personnes à qui la créatrice la partage peuvent l’ouvrir, avec un compte Claude.</p>",
     "<p>MYC est ouverte à toute personne de 15 ans et plus qui crée un compte, avec une adresse e-mail confirmée ou un compte Google.</p>"),
    ("<li>On accède à MYC avec son compte Claude, sur invitation de la créatrice.</li><li>La connexion est gérée par Claude : MYC ne voit ni ne conserve aucun mot de passe.</li><li>Pour enregistrer ses données et utiliser les amis et messages, il faut un accès « Contributeur ». Sans cet accès, les données restent sur l’appareil.</li>",
     "<li>On crée un compte avec son adresse e-mail, qui doit être confirmée, ou avec son compte Google.</li><li>Les mots de passe sont gérés par Firebase Authentication : MYC n’y a jamais accès.</li><li>Chaque personne garde son mot de passe secret et prévient la créatrice en cas d’usage frauduleux de son compte.</li>"),
    ("<p>Certaines fonctions (Tendances, nouvelles cartes de Savoir, recherche pour le podcast) utilisent l’IA Claude. Ces contenus sont signalés comme générés. Ils peuvent contenir des erreurs : vérifie les faits et les citations avant de les reprendre.</p>",
     "<p>Des fonctions d’intelligence artificielle pourront être ajoutées. Tout contenu généré sera signalé comme tel et pourra contenir des erreurs : vérifie les faits et les citations avant de les reprendre.</p>"),
    ("<li><b>Requêtes à l’IA</b> : les demandes de génération sont envoyées à Claude (Anthropic). Base : exécution du service.</li>\n<li><b>Dictée</b> (impro) : le micro n’est utilisé qu’après ton autorisation, pour transcrire ta voix.</li>",
     "<li><b>Compte</b> (e-mail, prénom, identifiant Google le cas échéant, dates de connexion) : te connecter et sécuriser ton compte. Le mot de passe est stocké chiffré par Firebase, MYC ne le voit jamais. Base : exécution du service.</li>"),
    ("<li>Ton nom vient de ton compte Claude : il s’affiche auprès de tes amis dans MYC.</li>",
     "<li>Ton prénom, choisi à l’inscription ou issu de ton compte Google, s’affiche auprès des membres de l’espace amis.</li><li>Google (Firebase) agit comme sous-traitant au sens de l’article 28 du RGPD.</li>"),
    ("<p>Les données sont hébergées aux États-Unis par Anthropic, encadrées par les garanties prévues par le RGPD (clauses contractuelles types ou cadre de protection des données UE–États-Unis).</p>",
     "<p>Les données sont stockées dans l’Union européenne (région Paris). Google peut y accéder depuis l’étranger pour l’assistance et la sécurité, dans le cadre des clauses contractuelles types et du cadre de protection des données UE–États-Unis.</p>"),
    ("<li>Les contenus marqués « générés » viennent de l’IA Claude et doivent être vérifiés.</li>", "<li>Les contenus marqués « générés » proviennent d’une IA et doivent être vérifiés.</li>"),
]
for a, b in R:
    js = rep(js, a, b)

EXTRA = r"""
/* ===== version autonome : compte, invitation ===== */
{const _rs3=renderSoc;renderSoc=function(){_rs3();const B=$('socB');
 if(SO.tab==='cpt'&&window.MYC&&!$('cpOut')){const c=B.querySelector('.card');c&&c.insertAdjacentHTML('beforeend',window.MYC.local?(window.MYC.canLogin?`<p class="note">Mode sans compte : tes données restent sur ce téléphone.</p><button class="btn main" id="cpOut">Se connecter (Google ou e-mail)</button>`:`<p class="note">Mode sans compte : tes données restent sur ce téléphone. La connexion arrive bientôt.</p>`):`<p class="note">${esc(window.MYC.email())}</p><button class="btn" id="cpOut">Se déconnecter</button>`)}
 if(SO.tab==='amis'&&myPub()&&!$('soInv')){const q=$('soQ');q&&q.insertAdjacentHTML('beforebegin','<button class="btn main" id="soInv" style="margin-top:8px">Inviter des amis</button>')}}}
$('socB').addEventListener('click',e=>{if(e.target.id==='cpOut')window.MYC.signOut();if(e.target.id==='soInv')share('Rejoins-moi sur MYC, une appli pour apprendre, créer et prendre soin de soi.')});
"""
i = js.rstrip().rfind('}')
js = js[:i] + EXTRA + '\n' + js[i:]

(OUT / 'app.css').write_text(css + "\n" + (ROOT / 'src/auth.css').read_text(encoding='utf-8'), encoding='utf-8')
(OUT / 'app.js').write_text(js, encoding='utf-8')

head = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>MYC</title>
<meta name="description" content="MYC : apprendre, créer et prendre soin de soi, un peu chaque jour.">
<meta name="theme-color" content="#000000">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' https://apis.google.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data: blob: https://*.googleusercontent.com; media-src 'self' blob:; connect-src 'self' https://fr.wikipedia.org https://*.googleapis.com https://*.firebaseio.com wss://*.firebaseio.com https://*.firebaseapp.com; frame-src https://*.firebaseapp.com https://accounts.google.com; worker-src 'self'; manifest-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; upgrade-insecure-requests">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icons/icon-192.png">
<link rel="apple-touch-icon" href="icons/apple-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="app.css">
</head>
<body>
"""
auth = (ROOT / 'src/auth.html').read_text(encoding='utf-8')
tail = """
<script src="vendor/firebase-app-compat.js"></script>
<script src="vendor/firebase-auth-compat.js"></script>
<script src="vendor/firebase-firestore-compat.js"></script>
<script src="config.js"></script>
<script src="boot.js"></script>
</body>
</html>
"""
(OUT / 'index.html').write_text(head + auth + body + tail, encoding='utf-8')

# page légale publique (lien pour Google, les stores et l'écran de connexion)
lg = re.search(r'const LGMAJ=.*?;\nconst LG=\[.*?\]\];', js, re.S).group(0)
node = lg + "\nconsole.log(JSON.stringify({m:LGMAJ,d:LG}))"
data = json.loads(subprocess.run(['node', '-e', node], capture_output=True, text=True, check=True).stdout)
secs = ''.join(f'<section id="{i}"><h2>{t}</h2>{h}</section>' for i, t, h in data['d'])
nav = ' · '.join(f'<a href="#{i}">{t}</a>' for i, t, _ in data['d'])
(OUT / 'legal.html').write_text(f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MYC · Informations légales</title><link rel="icon" href="icons/icon-192.png"><link rel="stylesheet" href="legal.css"></head>
<body><header><a href="./" class="back">← MYC</a><h1>Informations légales</h1><nav>{nav}</nav></header>
<main>{secs}<p class="maj">{data['m']}</p></main></body></html>
""", encoding='utf-8')
print('OK :', ', '.join(p.name for p in sorted(OUT.glob('*.*'))))
