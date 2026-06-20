# 🤖 Seven7path Bot — Baileys Edition v2.0

Bot WhatsApp autonome — connexion directe via **Baileys** (zéro Whapi, zéro API tierce payante).

**✨ Nouvelle feature v2.1 :** Les réponses du bot citent automatiquement le message déclencheur !
http://127.0.0.1:8502/
---

## 📦 Installation

```bash
# 1. Cloner / copier les fichiers
mkdir seven7path-bot && cd seven7path-bot
# Copie connect.js, commands_extra.js, package.json ici

# 2. Installer les dépendances
npm install

# 3. (Optionnel) Commandes images avancées
npm install sharp jimp

# 4. (Optionnel) node-fetch si Node < 18
npm install node-fetch
```

**Prérequis :** Node.js ≥ 18

---

## 🚀 Lancement

```bash
# Menu interactif (choix QR ou Pairing Code)
node connect.js

# Forcer QR Code
QR=1 node connect.js

# Forcer Pairing Code
PAIR=1 node connect.js

# Mode développement (auto-reload)
npm run dev
```

### Première connexion

**QR Code :**
1. Lance `node connect.js`
2. Choisis `1`
3. Scanne le QR avec WhatsApp → ⚙️ Appareils liés → Lier un appareil

**Pairing Code :**
1. Lance `node connect.js`
2. Choisis `2`
3. Rentre ton numéro quand demandé
4. WhatsApp → ⚙️ → Appareils liés → Lier avec numéro de téléphone → Entre le code

La session est sauvegardée dans `./wa_session/` → reconnexion automatique ensuite.

---

## ⚙️ Configuration

Dans `connect.js`, modifie l'objet `C` :

```js
const C = {
  SESSION_DIR   : "./wa_session",
  OWNER         : "212608595612",   // ← TON numéro sans +
  PREFIX        : "/",              // Préfixe commandes
  GIPHY_KEY     : "...",            // Clé API Giphy (gratuite)
  WEATHER_KEY   : "...",            // Clé OpenWeatherMap (gratuite)
};
```

### Variables d'environnement

```bash
# Crée un fichier .env
OWNER=212XXXXXXXXX
GIPHY_KEY=xxx
WEATHER_KEY=yyy
NASA_API_KEY=zzz
```

Puis : `node connect.js`

---

## 📁 Structure des fichiers

```
seven7path-bot/
├── connect.js              ← Bot principal (7000+ lignes)
├── commands_extra.js       ← Commandes avancées
├── openrouter_ai.js        ← Intégration IA (optional)
├── simple_memory.js        ← Gestion mémoire IA
├── voice.js                ← TTS/STT (optional)
├── edge_tts.js             ← Text-to-Speech
├── package.json
├── .env                    ← Clés API
├── wa_session/             ← Session WhatsApp (auto-créé)
├── images/                 ← Images accueil
├── audio_files/            ← Fichiers audio (tempor.)
├── data_users.json         ← Utilisateurs (auto-créé)
├── data_history.json       ← Historique
├── data_warns.json         ← Avertissements
├── data_mod.json           ← Config modération
├── data_notes.json         ← Notes utilisateurs
├── data_riddle.json        ← État devinettes
├── SETUP_GUIDE.md          ← Guide setup multi-utilisateurs
└── README.md               ← Ce fichier
```

---

## 🆕 Nouveautés v2.1

### ✨ Réponses quotées automatiquement

Depuis v2.1, **chaque réponse du bot cite le message déclencheur** :

```
[Utilisateur] /dice
[Bot répond]  🎲 Dé 6 faces → 4  (cité le message /dice)
```

**Comment ça marche?**
- Une variable globale `currentMessage` stocke le message actuel
- Dans `dispatch()`, elle est définie avant chaque commande
- Toutes les fonctions `send*()` utilisent automatiquement cette variable pour quoter

**Pas besoin de modification manuelle** — c'est automatique! 🎯

### 🐛 Fix: Commande `/me`

Le fix `/me` a été corrigé pour accepter les paramètres du dispatch. Maintenant les alias `/me`, `/Me`, `/Moi` fonctionnent correctement.

---

## 📋 Liste des commandes

### 🗂️ Générales
| Commande | Description |
|----------|-------------|
| `/start` | Accueil + menu principal |
| `/menu` | Menu principal |
| `/help` ou `/cmd` | Liste complète des commandes |
| `/about` | À propos du bot |
| `/owner` | Infos du propriétaire |

### 🎲 Divertissement
| Commande | Description |
|----------|-------------|
| `/dice [faces]` | Lancer un dé (6 par défaut) |
| `/flip` | Pile ou face |
| `/8ball <question>` | Boule magique |
| `/joke` | Blague aléatoire |
| `/quote` | Citation du jour |
| `/random [min] [max]` | Nombre aléatoire |
| `/rps pierre\|feuille\|ciseaux` | Pierre-Feuille-Ciseaux |
| `/riddle` | Devinette |
| `/riddle_answer` | Réponse devinette |
| `/trivia` | Question culture générale |
| `/trivia_answer <réponse>` | Répondre au trivia |
| `/advice` | Conseil aléatoire |
| `/dilem a \| b` | Dilemme (réponds a ou b) |

### 🛠️ Outils
| Commande | Description |
|----------|-------------|
| `/calc <expression>` | Calculatrice (ex: `2+2*5`) |
| `/time` | Heure UTC et locale |
| `/date` | Date du jour |
| `/convert <val> <src> <dst>` | Convertisseur (km↔miles, kg↔lbs…) |
| `/password [longueur]` | Générateur mot de passe |
| `/uuid` | UUID aléatoire |
| `/hash <texte>` | MD5, SHA-256, SHA-512 |
| `/qr <texte>` | Générer un QR code |
| `/translate <langue> <texte>` | Traduction (ex: `/translate en Bonjour`) |
| `/search <recherche>` | Liens Google + DuckDuckGo |
| `/remind <durée> <message>` | Rappel (ex: `/remind 10m Call`) |
| `/note save\|get\|list\|clear` | Gestionnaire notes |
| `/short <url>` | Raccourcir une URL |
| `/httpstatus <code>` | Signification code HTTP |
| `/morse <texte>` | Encoder en morse |
| `/wiki <recherche>` | Résumé Wikipedia |

### 🌐 Web & API
| Commande | Description |
|----------|-------------|
| `/weather <ville>` | Météo (clé OpenWeatherMap) |
| `/myip` | IP publique du bot |
| `/crypto [symbole]` | Prix crypto (BTC, ETH…) |
| `/catfact` | Fait sur les chats |
| `/dogpic` | Photo de chien |
| `/animals cat\|dog\|fox` | Photo d'animal |
| `/news` | Actualités |
| `/gif <recherche>` | GIF via Giphy |
| `/lyrics <artiste - titre>` | Paroles de chanson |
| `/track <recherche>` | Recherche musicale |
| `/ost [numéro]` | OST aléatoire |
| `/ostlist` | Liste OST |
| `/naza` | Photo NASA |
| `/nasa` | Alias `/naza` |

### 🎨 Média
| Commande | Description |
|----------|-------------|
| `/sticker` | Image → sticker (envoie ou cite) |
| `/vv` | Récupérer view-once media |
| `/meme haut \| bas` | Texte sur image |
| `/compress` | Compresser image |
| `/image <prompt>` | Générer image IA |
| `/texttoimg <prompt>` | Alias `/image` |
| `/poll question \| opt1 \| opt2` | Sondage WhatsApp |

### 🔍 OSINT & Réseau
| Commande | Description |
|----------|-------------|
| `/ping <IP/domaine>` | Ping |
| `/tracert <IP/domaine>` | Traceroute |
| `/dnslookup <domaine>` | Résolution DNS |
| `/iplookup <IP>` | Infos IP |
| `/ipgeo <IP>` | Géolocalisation IP |
| `/whois <domaine>` | WHOIS |
| `/ssl <domaine>` | Analyse SSL |
| `/check_headers <URL>` | En-têtes HTTP |
| `/tech <site>` | Technos utilisées |
| `/robots <site>` | Fichier robots.txt |
| `/scan_ports <IP>` | Scan ports (nmap requis) |
| `/emailfinder <domaine>` | Recherche emails |
| `/socialfinder <pseudo>` | Réseaux sociaux |
| `/dorks [cible]` | Google Dorks |
| `/pwned <email>` | Email compromis? |
| `/macvendor <MAC>` | Fabricant MAC |

### 👤 Mon compte
| Commande | Description |
|----------|-------------|
| `/me` ou `/Me` ou `/Moi` | Mes stats |
| `/myid` | Mon JID / numéro |
| `/myhistory` | 10 dernières actions |
| `/mystats` | Statistiques |
| `/allusers` | Tous utilisateurs *(owner)* |

### 👥 Modération groupe
| Commande | Description |
|----------|-------------|
| `/antilink on\|off` | Bloquer les liens |
| `/antispam on\|off` | Anti-spam auto |
| `/warn @user <raison>` | Avertir |
| `/warnlist` | Liste warns |
| `/resetwarn [@user]` | Réinitialiser warns |
| `/mute @user` | Mute membre |
| `/unmute @user` | Unmute |
| `/promote @user` | Promouvoir admin |
| `/demote @user` | Rétrograder admin |
| `/tagall [msg]` | Mentionner tout monde |
| `/groupinfo` | Infos du groupe |

### 📢 Canaux
| Commande | Description |
|----------|-------------|
| `/canaux` | Menu catégories |
| `/canaux 1` | Animes & Manga |
| `/canaux 2` | Films & Séries |
| `/canaux 3` | Formations |
| `/canaux 4` | Gaming |
| `/canaux 5` | Tech & High-Tech |
| `/canaux 6` | Actualités |

### ⚙️ Paramètres
| Commande | Description |
|----------|-------------|
| `/agent on\|off` | Activer/désactiver IA *(owner)* |
| `/audio on\|off` | Activer/désactiver voix *(owner)* |
| `/modstatus` | Statut modération groupe |

---

## 🛡️ Techniques anti-ban

| Technique | Bénéfice |
|-----------|----------|
| **Fingerprint navigateur** | Identique navigateur réel |
| **Délai humain** | 600–2200ms aléatoire |
| **Typing simulation** | Proportionnel à la longueur |
| **Pairing Code** | Connexion discrète |
| **markOnlineOnConnect: false** | N'apparaît pas "En ligne" |
| **Backoff exponentiel** | Reconnexions progressives |
| **patchMessageBeforeSending** | Format natif WhatsApp |

---

## 🔗 Architecture multi-utilisateurs

**Pour un déploiement multi-utilisateurs**, voir [SETUP_GUIDE.md](./SETUP_GUIDE.md):

- 🐍 **Backend Flask** — Gestion utilisateurs, abonnements
- 🟢 **Microservice Node** — Sessions Baileys isolées
- 📊 **PostgreSQL** — Base de données
- 🐳 **Docker** — Déploiement containerisé

---

## 🔐 Clés API gratuites

| Service | Lien |
|---------|------|
| OpenWeatherMap | https://openweathermap.org/api |
| Giphy | https://developers.giphy.com |
| NASA | `DEMO_KEY` (30 req/j) |
| OpenRouter (IA) | https://openrouter.ai |

---

## 📝 Ajouter une commande personnalisée

```js
// Dans connect.js :

async function cmdMonCmd(jid, args, name, msg, from) {
  const result = args.join(" ");
  await sendText(jid, `✅ Résultat : ${result}`);
  // La réponse citera automatiquement le message!
}

// Ajouter à COMMANDS :
COMMANDS.moncmd = cmdMonCmd;
```

---

## 🤖 Intégrer une IA (OpenRouter)

```js
// Dans dispatch() (section "AGENT IA"):
if (agentMode && body.startsWith("/ai ")) {
  const prompt = body.slice("/ai ".length).trim();
  const response = await aiChat(prompt, from);
  return sendText(jid, response);
}
```

Modifie `openrouter_ai.js` pour tes clés API.

---

## 🐛 Troubleshooting

### ❌ QR code ne s'affiche pas

```bash
# Solution:
rm -rf wa_session/
node connect.js
# Refais la procédure de scan
```

### ❌ `Cannot find module 'sharp'`

```bash
npm install sharp jimp
```

### ❌ Les commandes ne répondent pas

1. Vérifie que le bot est connecté (connexion WhatsApp établie)
2. Regarde les logs de `node connect.js`
3. Assure-toi que le message commenço par `/` (le PREFIX)

### ❌ Session perdue après redémarrage

**Normal** la première fois — la session est sauvegardée après connexion réussie. La prochaine fois, elle se reconnectera automatiquement.

---

## 📈 Performances

- **Latence réponse** : 500ms–2s (délai anti-ban inclus)
- **Mémoire** : ~150MB au démarrage, +50MB par session (multi-tenant)
- **CPU** : ~5% idle, pics à 20% lors de commandes gourmandes (image IA, scan ports…)

Pour optimiser, utilise Node 20+ et laisse au moins 512MB RAM libre.

---

## 📄 Licence

MIT — Libre d'utilisation (inclure la mention du dev dans les crédits).

---

## 👨‍💻 Auteur

**Seven7path Bot — Baileys Edition v2.0**

dev : m̷̖̋ô̶̘n̴̬̐d̵̰͋ë̶̠s̷̯̕i̸̙̍ř̶̻͚̿

---

## 🚀 Changelog v2.1

### ✨ Nouvelles features
- ✅ Réponses quotées automatiquement (avec `currentMessage`)
- ✅ Fix commande `/me` et ses alias
- ✅ Ajout SETUP_GUIDE.md pour multi-utilisateurs
- ✅ Amélioration documentation

### 🔧 Fixes
- 🐛 Paramètres des commandes corrigés
- 🐛 Gestion d'erreurs améliorée
- 🐛 Encodage UTF-8 optimisé

### 📚 Documentation
- 📖 README.md mis à jour
- 📖 SETUP_GUIDE.md complet (architecture, installation, API)

---

**Bon développement! 🎉**

## 📦 Installation

```bash
# 1. Cloner / copier les fichiers
mkdir seven7path-bot && cd seven7path-bot
# Copie connect.js, commands_extra.js, package.json ici

# 2. Installer les dépendances de base
npm install

# 3. (Optionnel) Commandes images avancées
npm install sharp jimp

# 4. (Optionnel) node-fetch si Node < 18
npm install node-fetch
```

**Prérequis :** Node.js ≥ 18

---

## 🚀 Lancement

```bash
# Menu interactif (choix QR ou Pairing Code)
node connect.js

# Forcer QR Code
QR=1 node connect.js

# Forcer Pairing Code (ton numéro dans connect.js → C.OWNER)
PAIR=1 node connect.js

# Mode développement (auto-reload)
npm run dev
```

### Première connexion

**QR Code :**
1. Lance `node connect.js`
2. Choisis `1`
3. Scanne le QR avec WhatsApp → ⚙️ Appareils liés → Lier un appareil

**Pairing Code :**
1. Lance `node connect.js`
2. Choisis `2`
3. Le code s'affiche dans le terminal (ex: `ABCD-EFGH`)
4. WhatsApp → ⚙️ → Appareils liés → Lier avec numéro de téléphone → Entre le code

La session est sauvegardée dans `./wa_session/` → reconnexion automatique aux prochains lancements.

---

## ⚙️ Configuration

Dans `connect.js`, modifie l'objet `C` :

```js
const C = {
  SESSION_DIR   : "./wa_session",
  OWNER         : "212608595612",   // ← TON numéro sans +
  PREFIX        : "/",              // Préfixe commandes
  GIPHY_KEY     : "...",            // Clé API Giphy (gratuite)
  WEATHER_KEY   : "...",            // Clé OpenWeatherMap (gratuite)
};
```

### Variables d'environnement

```bash
OWNER=212XXXXXXXXX node connect.js
GIPHY_KEY=xxx WEATHER_KEY=yyy node connect.js
```

---

## 📁 Structure des fichiers

```
seven7path-bot/
├── connect.js          ← Bot principal (connexion + dispatch + toutes commandes)
├── commands_extra.js   ← Commandes avancées (sticker, meme, image IA, poll…)
├── package.json
├── wa_session/         ← Session WhatsApp (auto-créé)
├── images/             ← Images de bienvenue (jpg/png/webp)
├── data_users.json     ← Base utilisateurs (auto-créé)
├── data_history.json   ← Historique commandes
├── data_warns.json     ← Avertissements
├── data_mod.json       ← Paramètres modération par groupe
├── data_notes.json     ← Notes utilisateurs
├── data_riddle.json    ← État devinettes/trivia en cours
└── README.md
```

### Images de bienvenue

Place des images `.jpg`, `.png` ou `.webp` dans le dossier `./images/` — une sera choisie aléatoirement à chaque `/start`.

---

## 📋 Liste des commandes

### 🗂️ Générales
| Commande | Description |
|----------|-------------|
| `/start` | Accueil + menu principal |
| `/menu` | Menu principal |
| `/help` ou `/cmd` | Liste complète des commandes |
| `/about` | À propos du bot |
| `/owner` | Infos du propriétaire |

### 🎲 Divertissement
| Commande | Description |
|----------|-------------|
| `/dice [faces]` | Lancer un dé (6 par défaut) |
| `/flip` | Pile ou face |
| `/8ball <question>` | Boule magique |
| `/joke` | Blague aléatoire |
| `/quote` | Citation du jour |
| `/random [min] [max]` | Nombre aléatoire |
| `/rps pierre\|feuille\|ciseaux` | Pierre-Feuille-Ciseaux |
| `/riddle` | Devinette |
| `/riddle_answer` | Réponse devinette |
| `/trivia` | Question culture générale |
| `/trivia_answer <réponse>` | Répondre au trivia |
| `/advice` | Conseil aléatoire |
| `/dilem` | Dilemme interactif (réponds a ou b) |

### 🛠️ Outils
| Commande | Description |
|----------|-------------|
| `/calc <expression>` | Calculatrice (ex: `2+2*5`) |
| `/time` | Heure UTC et locale |
| `/date` | Date du jour |
| `/convert <val> <src> <dst>` | Convertisseur (km↔miles, kg↔lbs, °C↔°F…) |
| `/password [longueur]` | Générateur de mot de passe |
| `/uuid` | UUID aléatoire |
| `/hash <texte>` | MD5, SHA-256, SHA-512 |
| `/qr <texte>` | Générer un QR code |
| `/translate <langue> <texte>` | Traduction (ex: `/translate en Bonjour`) |
| `/search <recherche>` | Liens Google + DuckDuckGo |
| `/remind <durée> <message>` | Rappel (ex: `/remind 10m Appeler`) |
| `/note save\|get\|list\|clear` | Gestionnaire de notes |
| `/short <url>` | Raccourcir une URL |
| `/httpstatus <code>` | Signification d'un code HTTP |
| `/morse <texte>` | Encoder en morse |
| `/wiki <recherche>` | Résumé Wikipedia |

### 🌐 Web & API
| Commande | Description |
|----------|-------------|
| `/weather <ville>` | Météo (nécessite clé OpenWeatherMap) |
| `/myip` | IP publique du bot |
| `/crypto [symbole]` | Prix crypto (BTC, ETH, SOL…) |
| `/catfact` | Fait aléatoire sur les chats |
| `/dogpic` | Photo de chien aléatoire |
| `/animals cat\|dog\|fox` | Photo d'animal |
| `/news` | Actualités du moment |
| `/gif <recherche>` | GIF via Giphy |
| `/lyrics <artiste - titre>` | Paroles de chanson |
| `/track <recherche>` | Recherche musicale (iTunes) |
| `/ost [numéro]` | OST aléatoire ou par numéro |
| `/ostlist` | Liste complète OST |
| `/naza` | Photo du jour NASA |
| `/newsletter info <id>` | Info canal WhatsApp |

### 🎨 Média (nécessite sharp/jimp)
| Commande | Description |
|----------|-------------|
| `/sticker` | Convertir une image en sticker (envoie ou cite) |
| `/vv` | Récupérer un media view-once (cite le message) |
| `/meme haut \| bas` | Ajouter texte meme sur une image |
| `/compress` | Compresser une image |
| `/image <prompt>` | Générer une image IA (Pollinations) |
| `/texttoimg <prompt>` | Alias de `/image` |
| `/poll question \| opt1 \| opt2` | Créer un sondage WhatsApp |

### 🔍 OSINT & Réseau
| Commande | Description |
|----------|-------------|
| `/ping <IP/domaine>` | Ping |
| `/tracert <IP/domaine>` | Traceroute |
| `/dnslookup <domaine>` | Résolution DNS |
| `/iplookup <IP>` | Infos sur une IP |
| `/ipgeo <IP>` | Géolocalisation IP |
| `/whois <domaine>` | WHOIS |
| `/ssl <domaine>` | Analyse SSL |
| `/check_headers <URL>` | En-têtes HTTP |
| `/tech <site>` | Technologies utilisées |
| `/robots <site>` | Fichier robots.txt |
| `/scan_ports <IP>` | Scan de ports (nmap requis) |
| `/emailfinder <domaine>` | Recherche emails |
| `/socialfinder <pseudo>` | Recherche réseaux sociaux |
| `/dorks [cible]` | Google Dorks |
| `/pwned <email>` | Vérifier si email compromis |
| `/macvendor <MAC>` | Fabricant depuis adresse MAC |

### 👤 Mon compte
| Commande | Description |
|----------|-------------|
| `/myid` | Mon JID / numéro |
| `/myhistory` | Mes 10 dernières actions |
| `/mystats` | Mes statistiques |
| `/allusers` | Tous les utilisateurs *(owner only)* |

### 👥 Modération groupe *(owner only)*
| Commande | Description |
|----------|-------------|
| `/antilink on\|off` | Bloquer les liens |
| `/antispam on\|off` | Anti-spam automatique |
| `/warn @user <raison>` | Avertir un membre |
| `/warnlist` | Liste des avertissements |
| `/resetwarn [@user]` | Réinitialiser les warns |
| `/mute @user` | Mute un membre |
| `/unmute @user` | Unmute un membre |
| `/promote @user` | Promouvoir admin |
| `/demote @user` | Rétrograder admin |
| `/tagall [message]` | Mentionner tout le monde |
| `/groupinfo` | Infos du groupe |

### 📢 Canaux
| Commande | Description |
|----------|-------------|
| `/canaux` | Menu des catégories |
| `/canaux 1` | Animes & Manga |
| `/canaux 2` | Films & Séries |
| `/canaux 3` | Formations |
| `/canaux 4` | Gaming |
| `/canaux 5` | Tech & High-Tech |
| `/canaux 6` | Actualités |

### ⚙️ Paramètres *(owner only)*
| Commande | Description |
|----------|-------------|
| `/agent on\|off` | Activer/désactiver l'IA |
| `/audio on\|off` | Activer/désactiver la voix |

---

## 🛡️ Techniques anti-ban intégrées

| Technique | Détail |
|-----------|--------|
| **Fingerprint navigateur** | `Chrome 120.0.6099.199 Desktop` — identique à un vrai navigateur |
| **Délai humain** | 600–2200ms aléatoire entre chaque envoi |
| **Typing indicator** | Simulation de frappe proportionnelle à la longueur |
| **markOnlineOnConnect: false** | N'apparaît pas "En ligne" dès la connexion |
| **syncFullHistory: false** | Pas de sync massive des messages (flag suspect) |
| **Backoff exponentiel** | Reconnexions progressives (1s, 2s, 4s… max 30s) |
| **patchMessageBeforeSending** | Format natif WhatsApp Web, invisible aux filtres |
| **Pairing Code** | Connexion sans QR = moins de trace serveur |

---

## 🔧 Clés API gratuites

| API | Obtenir gratuitement |
|-----|---------------------|
| OpenWeatherMap | https://openweathermap.org/api |
| Giphy | https://developers.giphy.com |
| NASA | `DEMO_KEY` fonctionne (30 req/j) |

---

## 📝 Ajouter une commande

```js
// Dans connect.js, ajoute une fonction :
async function cmdMaCommande(jid, args, name, msg, from) {
  await sendText(jid, `✅ Ta commande : ${args.join(" ")}`);
}

// Puis dans la table COMMANDS :
COMMANDS.macommande = cmdMaCommande;
```

---

## 🔗 Brancher ton module IA (puterai)

Dans `dispatch()`, à la section `// AGENT IA` :

```js
if (agentMode && body.startsWith("/agent ")) {
  const prompt = body.replace("/agent ", "").trim();
  const rep    = await require("./puterai").ask(prompt); // ← ton module
  return sendText(jid, `🤖 ${rep}`);
}
```

---

*Seven7path Bot — Baileys Edition v2.0 — dev : m̷̖̋ô̶̘n̴̬̐d̵̰͋ë̶̠s̷̯̕i̸̙̍ř̶̻͚̿*

```
WBOT-BAILEYS
├─ commands_extra.js
├─ connect.js
├─ dashboard.py
├─ data_history.json
├─ data_riddle.json
├─ data_users.json
├─ db_logger.js
├─ deep_translator
├─ edge_tts.js
├─ extra.txt
├─ multi_bot.js
├─ openrouter_ai.js
├─ others
│  ├─ edge_tts.py
│  ├─ puterai.js
│  ├─ puterai.py
│  ├─ simple_memory.py
│  └─ voice.py
├─ package-lock.json
├─ package.json
├─ pinterest_scraper.py
├─ README.md
├─ reset.js
├─ SETUP_GUIDE.md
├─ simple_memory.js
├─ temp_music_1778015442517.webm.part
├─ voice.js
├─ wa_session_212608595612
├─ wa_session_33698765432
└─ yt-dlp.exe

```