#!/usr/bin/env node
/**
 * ╔══⟨ 🤖 ⟩══════════════════════════════╗
 *       WBOT — Multi-Session Manager
 * ╚══⟨ 🤖 ⟩══════════════════════════════╝
 *
 * Usage :
 *   node session-manager.js start <id|all>
 *   node session-manager.js stop  <id|all>
 *   node session-manager.js status
 *   node session-manager.js add    <id>
 *   node session-manager.js remove <id>
 *   node session-manager.js enable/disable <id>
 *   node session-manager.js logs   <id>
 *   node session-manager.js config
 */

"use strict";

const { spawn, exec } = require("child_process");
const fs   = require("fs");
const path = require("path");

// ── Chalk compat (ESM ou CJS, fallback no-op) ───────────────────────────────
let chalk;
try {
  const _c = require("chalk");
  const c  = _c?.default ?? _c;
  chalk = {
    cyan   : (s) => (typeof c?.cyan   === "function" ? c.cyan(s)   : s),
    gray   : (s) => (typeof c?.gray   === "function" ? c.gray(s)   : s),
    green  : (s) => (typeof c?.green  === "function" ? c.green(s)  : s),
    yellow : (s) => (typeof c?.yellow === "function" ? c.yellow(s) : s),
    red    : (s) => (typeof c?.red    === "function" ? c.red(s)    : s),
    bold   : (s) => (typeof c?.bold   === "function" ? c.bold(s)   : s),
  };
} catch {
  const id = (s) => String(s);
  chalk = { cyan: id, gray: id, green: id, yellow: id, red: id, bold: id };
}

// ════════════════════════════════════════════════════════════════════════════
//  CONFIG
// ════════════════════════════════════════════════════════════════════════════

const SESSIONS_DIR  = path.join(__dirname, "SESSIONS");
const SESSIONS_FILE = path.join(SESSIONS_DIR, ".sessions.json");
const PID_FILE      = path.join(SESSIONS_DIR, ".sessions.pids.json"); // ← NOUVEAU : suivi PIDs

const DEFAULT_CONFIG = {
  sessions: [
    // { "id": "bot1", "enabled": true, "phone": "212612345678" }
  ],
  settings: {
    autoRestart  : true,
    restartDelay : 5000,   // ms avant redémarrage auto
    maxRestarts  : 5,      // max redémarrages en 10 min avant abandon
    logDir       : "./logs",
  },
};

function loadConfig() {
  try {
    if (fs.existsSync(SESSIONS_FILE))
      return JSON.parse(fs.readFileSync(SESSIONS_FILE, "utf8"));
  } catch {
    console.warn("⚠️  Config invalide — réinitialisation...");
  }
  fs.writeFileSync(SESSIONS_FILE, JSON.stringify(DEFAULT_CONFIG, null, 2));
  return DEFAULT_CONFIG;
}

function saveConfig(cfg) {
  fs.writeFileSync(SESSIONS_FILE, JSON.stringify(cfg, null, 2));
}

// ── Suivi PIDs persistant (survive aux redémarrages du manager) ─────────────
function loadPids() {
  try {
    if (fs.existsSync(PID_FILE))
      return JSON.parse(fs.readFileSync(PID_FILE, "utf8"));
  } catch {}
  return {};
}

function savePids(pids) {
  fs.writeFileSync(PID_FILE, JSON.stringify(pids, null, 2));
}

function isPidAlive(pid) {
  if (!pid) return false;
  try { process.kill(pid, 0); return true; }
  catch { return false; }
}

// ════════════════════════════════════════════════════════════════════════════
//  SESSION MANAGER
// ════════════════════════════════════════════════════════════════════════════

class SessionManager {
  constructor() {
    this.config    = loadConfig();
    this.processes = new Map();   // sessionId → { process, startTime, restartCount, logFile }
    this.pids      = loadPids();  // sessionId → PID (persistant)

    // Créer dossier SESSIONS s'il n'existe pas
    if (!fs.existsSync(SESSIONS_DIR)) fs.mkdirSync(SESSIONS_DIR, { recursive: true });
    // Créer dossier logs
    const logDir = this.config.settings.logDir;
    if (!fs.existsSync(logDir)) fs.mkdirSync(logDir, { recursive: true });
  }

  // ── Lancer une session ────────────────────────────────────────────────────
  launchSession(sessionId, _restartCount = 0) {
    // Vérifie si déjà vivant
    if (this.processes.has(sessionId)) {
      const existing = this.processes.get(sessionId);
      if (existing.process && !existing.process.killed) {
        console.log(chalk.yellow(`⚠️  ${sessionId} est déjà en cours (PID ${existing.process.pid})`));
        return;
      }
      this.processes.delete(sessionId);
    }

    console.log(`\n🚀 Lancement de ${chalk.cyan(sessionId)}${_restartCount > 0 ? ` (redémarrage #${_restartCount})` : ""}...`);

    const logFile = path.join(this.config.settings.logDir, `${sessionId}.log`);
    const append  = fs.createWriteStream(logFile, { flags: "a" });
    append.write(`\n${"═".repeat(60)}\n⏰ ${new Date().toISOString()} — démarrage${_restartCount > 0 ? ` (restart #${_restartCount})` : ""}\n${"═".repeat(60)}\n\n`);
    append.end();

    // let child;
    // try {
    //   child = spawn("node", ["connect.js"], {
    //     env     : { ...process.env, SESSION_ID: sessionId, QR: '1' },
    //     cwd     : __dirname,
    //     detached: false,              // ← false : on garde le contrôle
    //     stdio   : ["ignore", "pipe", "pipe"],
    //   });
    // } catch (e) {
    //   console.error(chalk.red(`❌ Impossible de lancer ${sessionId} : ${e.message}`));
    //   return;
    // }
    let env = { ...process.env, SESSION_ID: sessionId };

    // Chercher la session dans la config
    const sessionCfg = this.config.sessions.find(s => s.id === sessionId);
    if (sessionCfg && sessionCfg.pairing && sessionCfg.phone) {
      env.PAIR = "1";
      env.PHONE = sessionCfg.phone;
      console.log(`📱 Mode pairing activé pour ${sessionId} (${sessionCfg.phone})`);
    } else {
      env.QR = "1";
    }

    const child = spawn("node", ["connect.js"], {
      env,
      cwd: __dirname,
      detached: false,
      stdio: ["ignore", "pipe", "pipe"],
    });

    // Rediriger stdout/stderr vers le fichier log
    const logStream = fs.createWriteStream(logFile, { flags: "a" });
    child.stdout?.pipe(logStream, { end: false });
    child.stderr?.pipe(logStream, { end: false });

    // Afficher stdout en console avec préfixe
    child.stdout?.on("data", (d) => process.stdout.write(`[${sessionId}] ${d}`));
    child.stderr?.on("data", (d) => process.stderr.write(`[${sessionId}][ERR] ${d}`));

    // Stocker
    this.processes.set(sessionId, {
      process      : child,
      startTime    : Date.now(),
      restartCount : _restartCount,
      logFile,
    });

    // Mémoriser PID
    this.pids[sessionId] = child.pid;
    savePids(this.pids);
    console.log(chalk.green(`✅ ${sessionId} démarrée (PID: ${child.pid})`));

    // Afficher QR automatiquement
    this.watchQR(sessionId).catch(() => {});

    // Gestion exit + auto-restart
    child.on("exit", (code, signal) => {
      console.log(chalk.yellow(`\n[${sessionId}] Process terminé (code=${code}, signal=${signal})`));

      // Nettoyer Map + PID
      this.processes.delete(sessionId);
      delete this.pids[sessionId];
      savePids(this.pids);

      // Auto-restart
      const cfg     = { ...DEFAULT_CONFIG.settings, ...this.config.settings };
      const session = this.config.sessions.find((s) => s.id === sessionId);

      if (
        cfg.autoRestart &&
        session?.enabled &&
        code !== 0 &&          // exit propre = pas de restart
        signal !== "SIGTERM" && // arrêt manuel = pas de restart
        _restartCount < cfg.maxRestarts
      ) {
        console.log(chalk.cyan(`🔄 Redémarrage de ${sessionId} dans ${cfg.restartDelay / 1000}s...`));
        setTimeout(() => {
          // Vérifie que la session est toujours activée au moment du restart
          const stillEnabled = this.config.sessions.find((s) => s.id === sessionId)?.enabled;
          if (stillEnabled) this.launchSession(sessionId, _restartCount + 1);
        }, cfg.restartDelay);
      } else if (_restartCount >= cfg.maxRestarts) {
        console.error(chalk.red(`❌ ${sessionId} a crashé ${cfg.maxRestarts} fois — abandon.`));
      }
    });
  }

  // ── Surveiller le QR et l'afficher ───────────────────────────────────────
  async watchQR(sessionId, timeoutMs = 60_000) {
    const sessionDir = path.join(SESSIONS_DIR, `wa_session_${sessionId}`);
    const pngPath    = path.join(sessionDir, "qr.png");
    const txtPath    = path.join(sessionDir, "qr.txt");
    const deadline   = Date.now() + timeoutMs;

    return new Promise((resolve) => {
      const iv = setInterval(() => {
        try {
          if (fs.existsSync(pngPath)) {
            console.log(`📷 QR image disponible pour ${sessionId} : ${pngPath}`);
            const opener =
              process.platform === "win32" ? `start "" "${pngPath}"` :
              process.platform === "darwin" ? `open "${pngPath}"` : `xdg-open "${pngPath}"`;
            // exec(opener);
            clearInterval(iv);
            return resolve();
          }
          if (fs.existsSync(txtPath)) {
            try { console.log(`\n📄 QR texte (${sessionId}) :\n` + fs.readFileSync(txtPath, "utf8")); }
            catch { console.log(`📄 QR texte disponible : ${txtPath}`); }
            clearInterval(iv);
            return resolve();
          }
          if (Date.now() > deadline) {
            console.log(chalk.yellow(`⏱️  Aucun QR détecté pour ${sessionId} (timeout ${timeoutMs / 1000}s)`));
            clearInterval(iv);
            return resolve();
          }
        } catch (e) {
          clearInterval(iv);
          return resolve();
        }
      }, 1_000);
    });
  }

  // ── Arrêter une session ───────────────────────────────────────────────────
  stopSession(sessionId) {
    const entry = this.processes.get(sessionId);

    // Essaie aussi via PID persistant si pas en Map
    const pid = entry?.process?.pid ?? this.pids[sessionId];

    if (!pid || !entry) {
      // Essai de kill par PID persistant
      if (pid && isPidAlive(pid)) {
        console.log(`🛑 Arrêt de ${chalk.cyan(sessionId)} (PID ${pid} depuis fichier)...`);
        try { process.kill(pid, "SIGTERM"); } catch {}
        delete this.pids[sessionId];
        savePids(this.pids);

        // Escalade SIGKILL si le process ignore le SIGTERM (ex: Puppeteer/Chrome bloqué)
        setTimeout(() => {
          if (isPidAlive(pid)) {
            console.warn(chalk.yellow(`⚠️  ${sessionId} (PID ${pid}) ne répond pas au SIGTERM — SIGKILL`));
            try { process.kill(pid, "SIGKILL"); } catch {}
          }
        }, 4_000);

        return;
      }
      console.log(chalk.yellow(`⚠️  ${sessionId} n'est pas en cours d'exécution`));
      return;
    }

    console.log(`🛑 Arrêt de ${chalk.cyan(sessionId)} (PID ${pid})...`);

    // SIGTERM d'abord, SIGKILL après 4s si pas mort
    try { entry.process.kill("SIGTERM"); } catch {}

    const killTimer = setTimeout(() => {
      if (!entry.process.killed) {
        console.warn(chalk.yellow(`⚠️  ${sessionId} ne répond pas — SIGKILL`));
        try { entry.process.kill("SIGKILL"); } catch {}
      }
    }, 4_000);

    // Nettoyer quand mort
    entry.process.once("exit", () => {
      clearTimeout(killTimer);
      this.processes.delete(sessionId);
      delete this.pids[sessionId];
      savePids(this.pids);
      console.log(chalk.green(`✅ ${sessionId} arrêtée`));
    });
  }

  // ── Lancer toutes les sessions activées ──────────────────────────────────
  launchAll() {
    const active = this.config.sessions.filter((s) => s.enabled);
    if (!active.length) {
      console.log("ℹ️  Aucune session activée dans .sessions.json");
      return;
    }
    console.log(`\n🚀 Lancement de ${chalk.cyan(active.length)} session(s)...\n`);
    active.forEach((s) => this.launchSession(s.id));
  }

  // ── Arrêter toutes les sessions ───────────────────────────────────────────
  stopAll() {
    console.log("\n🛑 Arrêt de toutes les sessions...");
    const ids = [...this.processes.keys()];
    if (!ids.length) {
      // Essai via PIDs persistants
      Object.keys(this.pids).forEach((id) => this.stopSession(id));
    } else {
      ids.forEach((id) => this.stopSession(id));
    }
  }

  // ── Status ────────────────────────────────────────────────────────────────
  status() {
    const pids  = loadPids();
    const cfgSessions = this.config.sessions;

    console.log(`\n${chalk.bold("📊 État des sessions:")}\n`);

    if (!cfgSessions.length) {
      console.log("  ❌ Aucune session configurée");
      return;
    }

    for (const s of cfgSessions) {
      const entry = this.processes.get(s.id);
      const pid   = entry?.process?.pid ?? pids[s.id];
      const alive = pid ? isPidAlive(pid) : false;

      let uptime = "";
      if (entry?.startTime && alive) {
        uptime = `⏱  ${formatUptime(Math.floor((Date.now() - entry.startTime) / 1000))}`;
      }

      const stateIcon = !s.enabled ? "⚫ désactivée" : alive ? "🟢 active" : "🔴 arrêtée";
      const pidStr    = pid ? `PID: ${String(pid).padEnd(7)}` : "PID: —      ";
      const restarts  = entry?.restartCount ? `reStart: ${entry.restartCount}` : "";

      console.log(
        `  ${chalk.cyan(s.id.padEnd(20))} ${stateIcon.padEnd(20)} ${pidStr} ${uptime} ${chalk.gray(restarts)}`
      );
    }

    console.log(`\n  📁 Logs : ${chalk.gray(this.config.settings.logDir)}\n`);
  }

  // ── Logs ──────────────────────────────────────────────────────────────────
  showLogs(sessionId, lines = 60) {
    // FIX : ne plus dépendre de this.processes — lire directement le fichier
    const logFile = path.join(this.config.settings.logDir, `${sessionId}.log`);

    if (!fs.existsSync(logFile)) {
      console.log(chalk.yellow(`⚠️  Aucun fichier log trouvé pour ${sessionId} (${logFile})`));
      return;
    }

    try {
      const content = fs.readFileSync(logFile, "utf8");
      const logLines = content.split("\n").slice(-lines);
      console.log(`\n${chalk.bold(`📋 Dernières ${lines} lignes — ${sessionId}`)}\n`);
      console.log(logLines.join("\n"));
    } catch (e) {
      console.error(chalk.red(`❌ Impossible de lire les logs : ${e.message}`));
    }
  }

  // ── Ajouter une session ───────────────────────────────────────────────────
  addSession(id, enabled = true, phone = null) {
    if (this.config.sessions.find((s) => s.id === id)) {
      console.log(chalk.yellow(`⚠️  ${id} existe déjà`));
      return;
    }
    const entry = { id, enabled };
    if (phone) entry.phone = phone;
    this.config.sessions.push(entry);
    // Créer le dossier de session dans SESSIONS
    const sessionPath = path.join(SESSIONS_DIR, `wa_session_${id}`);
    if (!fs.existsSync(sessionPath)) {
      try { fs.mkdirSync(sessionPath, { recursive: true }); }
      catch (e) { console.warn(chalk.yellow(`⚠️  Impossible de créer le dossier ${sessionPath}: ${e.message}`)); }
    }
    saveConfig(this.config);
    console.log(chalk.green(`✅ Session ${chalk.cyan(id)} ajoutée à .sessions.json et dossier créé`));
  }

  // ── Supprimer une session ─────────────────────────────────────────────────
  removeSession(id) {
    if (this.processes.has(id)) this.stopSession(id);
    // Supprimer le dossier de session s'il existe
    const sessionPath = path.join(SESSIONS_DIR, `wa_session_${id}`);
    if (fs.existsSync(sessionPath)) {
      try { fs.rmdirSync(sessionPath, { recursive: true }); }
      catch (e) { console.warn(chalk.yellow(`⚠️  Impossible de supprimer le dossier ${sessionPath}: ${e.message}`)); }
    }
    this.config.sessions = this.config.sessions.filter((s) => s.id !== id);
    saveConfig(this.config);
    console.log(chalk.green(`✅ Session ${chalk.cyan(id)} supprimée`));
  }

  // ── Activer / Désactiver ──────────────────────────────────────────────────
  toggleSession(id, enabled) {
    const s = this.config.sessions.find((s) => s.id === id);
    if (!s) {
      console.log(chalk.yellow(`⚠️  ${id} introuvable dans .sessions.json`));
      return;
    }
    s.enabled = enabled;
    saveConfig(this.config);
    console.log(chalk.green(`✅ ${chalk.cyan(id)} ${enabled ? "activée" : "désactivée"}`));
    if (!enabled && this.processes.has(id)) this.stopSession(id);
  }

  // ── Afficher config ───────────────────────────────────────────────────────
  showConfig() {
    console.log(`\n${chalk.bold("📄 Configuration :")}\n`);
    console.log(JSON.stringify(this.config, null, 2));
  }
}

// ════════════════════════════════════════════════════════════════════════════
//  UTILITAIRES
// ════════════════════════════════════════════════════════════════════════════

function formatUptime(s) {
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  if (h > 0) return `${h}h ${m}m ${sec}s`;
  if (m > 0) return `${m}m ${sec}s`;
  return `${sec}s`;
}

// ════════════════════════════════════════════════════════════════════════════
//  CLI
// ════════════════════════════════════════════════════════════════════════════

const manager = new SessionManager();
const cmd     = process.argv[2];
const arg     = process.argv[3];

switch (cmd) {
  case "start":
    if (arg === "all") manager.launchAll();
    else if (arg)      manager.launchSession(arg);
    else               console.log("Usage : node session-manager.js start <id|all>");
    break;

  case "stop":
    if (arg === "all") manager.stopAll();
    else if (arg)      manager.stopSession(arg);
    else               console.log("Usage : node session-manager.js stop <id|all>");
    break;

  case "status":
    manager.status();
    break;

  case "add":
    if (arg) manager.addSession(arg, true, process.argv[4] || null);
    else     console.log("Usage : node session-manager.js add <id> [phone]");
    break;

  case "remove":
    if (arg) manager.removeSession(arg);
    else     console.log("Usage : node session-manager.js remove <id>");
    break;

  case "enable":
    if (arg) manager.toggleSession(arg, true);
    else     console.log("Usage : node session-manager.js enable <id>");
    break;

  case "disable":
    if (arg) manager.toggleSession(arg, false);
    else     console.log("Usage : node session-manager.js disable <id>");
    break;

  case "logs":
    manager.showLogs(arg || "bot1", parseInt(process.argv[4]) || 60);
    break;

  case "config":
    manager.showConfig();
    break;

  default:
    console.log(`
╔══⟨ 🤖 ⟩══════════════════════════════════╗
       WBOT — Multi-Session Manager
╠══⟨ ⚙️ ⟩══════════════════════════════════╣
  start <id|all>       Démarrer session(s)
  stop  <id|all>       Arrêter session(s)
  status               État de toutes les sessions
  add   <id> [phone]   Ajouter une session
  remove <id>          Supprimer une session
  enable <id>          Activer une session
  disable <id>         Désactiver une session
  logs  <id> [n]       Dernières n lignes de log
  config               Afficher la config
╠══⟨ 📖 ⟩══════════════════════════════════╣
  Exemples :
  node session-manager.js start all
  node session-manager.js add bot1 212612345678
  node session-manager.js logs bot1 100
  node session-manager.js status
╚══⟨ 🤖 ⟩══════════════════════════════════╝`);
}

// Graceful shutdown
process.on("SIGINT", () => {
  console.log("\n\n🛑 Interruption — arrêt de toutes les sessions...");
  manager.stopAll();
  setTimeout(() => process.exit(0), 3_000);
});

module.exports = { SessionManager, loadConfig, saveConfig };