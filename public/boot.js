/* MYC : démarrage, connexion et pont vers Firebase.
   L'appli (app.js) parle à une petite interface « claude.use(...) » :
   ce fichier la fournit avec Firebase Auth + Firestore. */
'use strict';
(function () {
  const C = window.MYC_CONFIG || {};
  const $ = id => document.getElementById(id);
  const A = $('auth');
  const msg = (t, ok) => { const n = $('auMsg'); n.textContent = t || ''; n.className = ok ? 'ok' : ''; };

  const noCfg = !C.firebase || !C.firebase.apiKey || C.firebase.apiKey.startsWith('A_REMPLIR');
  /* propriétaire de l'appli sur cet appareil : lien ?moi=1 une seule fois */
  try { const q = new URLSearchParams(location.search); if (q.get('moi') === '1') { localStorage.setItem('myc-own', '1'); history.replaceState(null, '', location.pathname); } } catch (e) {}
  const loadApp = () => { const s = document.createElement('script'); s.src = 'app.js?v=' + (C.version || '1'); document.body.appendChild(s); };
  const regSW = () => { if ('serviceWorker' in navigator && !C.emulators) navigator.serviceWorker.register('sw.js').catch(() => {}); };
  /* mode sans compte : tout reste sur l'appareil, aucune donnée envoyée */
  function startLocal() {
    A.hidden = true; window.__privOK = 1;
    window.MYC = Object.freeze({
      signOut: () => { localStorage.removeItem('myc-local'); location.reload(); },
      deleteUser: async () => { Object.keys(localStorage).filter(k => k.startsWith('myc') || k.startsWith('atelier')).forEach(k => localStorage.removeItem(k)); },
      email: () => '', standalone: true, local: true, canLogin: !noCfg
    });
    loadApp(); regSW();
  }
  if (noCfg || localStorage.getItem('myc-local') === '1') { startLocal(); return; }
  document.querySelectorAll('#auth [data-local]').forEach(b => b.addEventListener('click', () => { localStorage.setItem('myc-local', '1'); startLocal(); }));
  firebase.initializeApp(C.firebase);
  const auth = firebase.auth();
  const fs = firebase.firestore();
  fs.settings({ ignoreUndefinedProperties: true, merge: true });
  if (C.emulators) {
    auth.useEmulator('http://127.0.0.1:9099', { disableWarnings: true });
    fs.useEmulator('127.0.0.1', 8080);
  } else {
    fs.enablePersistence({ synchronizeTabs: true }).catch(() => {});
  }
  auth.languageCode = 'fr';
  /* L'appli attend un instantané « confirmé par le serveur » (fromCache: false),
     y compris quand seules les métadonnées changent : on le demande toujours. */
  for (const K of [firebase.firestore.Query, firebase.firestore.DocumentReference]) {
    const o = K.prototype.onSnapshot;
    K.prototype.onSnapshot = function (a, ...r) {
      return typeof a === 'function' ? o.call(this, { includeMetadataChanges: true }, a, ...r) : o.call(this, a, ...r);
    };
  }

  /* ---------- écrans de connexion ---------- */
  function show(v) {
    document.querySelectorAll('#auth [data-v]').forEach(s => { s.hidden = s.dataset.v !== v; });
    msg('');
    const f = document.querySelector(`#auth [data-v="${v}"] input`);
    if (f) setTimeout(() => f.focus(), 50);
  }
  document.querySelectorAll('#auth [data-go]').forEach(b => b.addEventListener('click', () => show(b.dataset.go)));
  const FR = {
    'auth/invalid-credential': 'E-mail ou mot de passe incorrect.',
    'auth/wrong-password': 'E-mail ou mot de passe incorrect.',
    'auth/user-not-found': 'E-mail ou mot de passe incorrect.',
    'auth/invalid-email': 'Adresse e-mail invalide.',
    'auth/email-already-in-use': 'Un compte existe déjà avec cet e-mail.',
    'auth/weak-password': 'Mot de passe trop faible.',
    'auth/too-many-requests': 'Trop de tentatives. Réessaie dans quelques minutes.',
    'auth/popup-closed-by-user': 'Connexion annulée.',
    'auth/network-request-failed': 'Pas de connexion internet.',
    'auth/requires-recent-login': 'Reconnecte-toi, puis recommence.'
  };
  const err = e => msg(FR[e && e.code] || 'Une erreur est survenue. Réessaie.');
  const strong = p => p.length >= 10 && /[a-zà-ÿ]/.test(p) && /[A-ZÀ-Ý]/.test(p) && /\d/.test(p);
  const busy = (f, on) => f.querySelectorAll('button').forEach(b => { b.disabled = on; });

  $('fIn').addEventListener('submit', async e => {
    e.preventDefault(); busy(e.target, true);
    try { await auth.signInWithEmailAndPassword($('inE').value.trim(), $('inP').value); }
    catch (x) { err(x); } finally { busy(e.target, false); }
  });
  $('fUp').addEventListener('submit', async e => {
    e.preventDefault();
    const n = $('upN').value.trim(), m = $('upE').value.trim(), p = $('upP').value;
    if (!strong(p)) return msg('Au moins 10 caractères, avec une majuscule, une minuscule et un chiffre.');
    if (p !== $('upP2').value) return msg('Les deux mots de passe ne correspondent pas.');
    if (!$('upAge').checked || !$('upOk').checked) return msg('Coche les deux cases pour continuer.');
    busy(e.target, true);
    try {
      const r = await auth.createUserWithEmailAndPassword(m, p);
      await r.user.updateProfile({ displayName: n.slice(0, 40) });
      sessionStorage.setItem('myc-cgu', '1');
      await r.user.sendEmailVerification();
    } catch (x) { err(x); } finally { busy(e.target, false); }
  });
  $('fRe').addEventListener('submit', async e => {
    e.preventDefault(); busy(e.target, true);
    try { await auth.sendPasswordResetEmail($('reE').value.trim()); msg('Si un compte existe, un e-mail de réinitialisation vient de partir.', true); }
    catch (x) { if (x.code === 'auth/invalid-email') err(x); else msg('Si un compte existe, un e-mail de réinitialisation vient de partir.', true); }
    finally { busy(e.target, false); }
  });
  document.querySelectorAll('[data-google]').forEach(b => b.addEventListener('click', async () => {
    if (b.dataset.google === 'up' && (!$('upAge').checked || !$('upOk').checked)) return msg('Coche les deux cases pour continuer.');
    try {
      sessionStorage.setItem('myc-cgu', '1');
      const P = new firebase.auth.GoogleAuthProvider();
      const mobile = matchMedia('(display-mode: standalone)').matches || /iPhone|iPad|Android/i.test(navigator.userAgent);
      if (mobile) await auth.signInWithRedirect(P); else await auth.signInWithPopup(P);
    }
    catch (x) { err(x); }
  }));
  $('veAgain').addEventListener('click', async () => {
    try { await auth.currentUser.sendEmailVerification(); msg('E-mail renvoyé. Pense à regarder les indésirables.', true); } catch (x) { err(x); }
  });
  $('veDone').addEventListener('click', async () => {
    await auth.currentUser.reload();
    if (auth.currentUser.emailVerified) { await auth.currentUser.getIdToken(true); location.reload(); }
    else msg('Adresse pas encore confirmée.');
  });
  $('veOut').addEventListener('click', () => auth.signOut());

  /* ---------- pont « claude.use » ---------- */
  let ready, setReady;
  ready = new Promise(r => { setReady = r; });
  const names = {};
  const user = {
    id: async () => (auth.currentUser ? auth.currentUser.uid : null),
    isOwner: async () => {
      const u = auth.currentUser; if (!u) return false;
      try { return (await fs.doc('admins/' + u.uid).get()).exists; } catch (e) { return false; }
    },
    canEdit: async () => user.isOwner(),
    can: async () => true,
    me: async () => ({ id: auth.currentUser && auth.currentUser.uid, name: (auth.currentUser && auth.currentUser.displayName) || '' }),
    profiles: async ids => {
      const out = {};
      await Promise.all(ids.map(async id => {
        if (!(id in names)) {
          try { const s = await fs.doc('names/' + id).get(); names[id] = s.exists ? String(s.data().n || '') : ''; }
          catch (e) { names[id] = ''; }
        }
        out[id] = { id, name: names[id] };
      }));
      return out;
    }
  };
  const caps = { db: fs, user };
  window.claude = Object.freeze({ use: async n => { await ready; return caps[n] || null; } });

  /* actions de compte pour l'appli */
  window.MYC = Object.freeze({
    signOut: () => auth.signOut().then(() => location.reload()),
    deleteUser: () => auth.currentUser.delete(),
    email: () => (auth.currentUser && auth.currentUser.email) || '',
    standalone: true
  });

  let booted = false;
  auth.onAuthStateChanged(async u => {
    if (!u) { if (booted) location.reload(); A.hidden = false; show('in'); return; }
    const pwd = u.providerData.some(p => p.providerId === 'password');
    if (pwd && !u.emailVerified) { A.hidden = false; $('veMail').textContent = u.email; show('verify'); return; }
    if (booted) return; booted = true;
    try { await fs.doc('names/' + u.uid).set({ n: (u.displayName || '').slice(0, 40) }); } catch (e) {}
    if (sessionStorage.getItem('myc-cgu')) {
      try { await fs.doc('data/users/' + u.uid + '/cgu').set({ v: '2026-12-21', at: Date.now() }); } catch (e) {}
      sessionStorage.removeItem('myc-cgu');
    }
    setReady();
    A.hidden = true;
    loadApp();
  });
  addEventListener('load', regSW);
})();
