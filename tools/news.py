#!/usr/bin/env python3
"""Récupère les actualités officielles de Service-Public.fr (licence Etalab 2.0)
et écrit public/news.json pour les cartes « Actu » du feed.

Bibliothèque standard uniquement. Une requête par seconde maximum.
Usage : python3 tools/news.py [nombre_max]
"""
import html, json, os, re, sys, time, urllib.request

BASE = 'https://www.service-public.gouv.fr'
LISTES = [('particuliers', 'Vos droits'), ('associations', 'Associations')]
UA = 'MYC-app news fetcher (+https://github.com/Yanika-hae/myc-app)'
OUT = os.path.join(os.path.dirname(__file__), '..', 'public', 'news.json')
MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 60


def get(url):
    time.sleep(1)
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'fr'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def txt(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).replace(' ,', ',').replace(' .', '.').strip()


def phrases(s, n):
    p = re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-Ý«])', s)
    return ' '.join(p[:n]).strip()


def liste(section, page):
    url = f'{BASE}/{section}/actualites' + (f'?page={page}' if page > 1 else '')
    s = get(url)
    cartes = re.findall(r'href="(' + re.escape(BASE) + r'/' + section + r'/actualites/A\d+)"\s*data-test="cards-private"\s*>(.*?)</a>.*?carte-description">(.*?)</p>.*?carte-badge">(.*?)</p>', s, re.S)
    return [(u, txt(t), txt(d).replace('Publié le ', ''), txt(b)) for u, t, d, b in cartes]


def article(url):
    s = get(url)
    chapo = re.search(r'<p class="fr-text--lg">(.*?)</p>', s, re.S)
    corps = re.findall(r'<p data-test="contenu-texte">(.*?)</p>', s, re.S)
    a = txt(chapo.group(1)).replace('Service Public vous informe.', '').strip() if chapo else ''
    b = phrases(' '.join(txt(c) for c in corps[:2]), 2)
    x = (a + ' ' + b).strip()
    if len(x) > 460:
        x = x[:460].rsplit('.', 1)[0] + '.'
    return x


def main():
    try:
        old = {n['u']: n for n in json.load(open(OUT, encoding='utf-8'))}
    except Exception:
        old = {}
    vus, out = set(), []
    for section, src in LISTES:
        for page in (1, 2):
            try:
                cartes = liste(section, page)
            except Exception as e:
                print('liste', section, page, e)
                break
            for u, t, d, th in cartes:
                if u in vus or len(out) >= MAX:
                    continue
                vus.add(u)
                if u in old:
                    out.append(old[u]); continue
                try:
                    x = article(u)
                except Exception as e:
                    print('article', u, e); continue
                if len(x) < 60:
                    continue
                out.append({'t': t, 'd': d, 'th': th, 'x': x, 'u': u, 'src': src})
    if not out:
        print('rien récupéré, fichier inchangé'); return
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(len(out), 'actus →', os.path.normpath(OUT))


if __name__ == '__main__':
    main()
