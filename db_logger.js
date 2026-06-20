// db_logger.js
const Database = require("better-sqlite3");
const path = require("path");

const DB_PATH = path.join(__dirname, "bot_data.db");
const db = new Database(DB_PATH);

db.pragma("journal_mode = WAL");
db.exec(`
  CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    phone_number TEXT,
    status TEXT DEFAULT 'connecting',
    last_seen DATETIME DEFAULT CURRENT_TIMESTAMP
  );
  CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    jid TEXT,
    message_type TEXT,
    content TEXT
  );
  CREATE TABLE IF NOT EXISTS users (
    jid TEXT,
    session_id TEXT,
    name TEXT,
    last_interaction DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (jid, session_id)
  );
  CREATE TABLE IF NOT EXISTS errors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    error TEXT
  );
`);

module.exports = {
  updateSession: (sessionId, status) => {
    db.prepare(`INSERT OR REPLACE INTO sessions (session_id, phone_number, status, last_seen) VALUES (?, ?, ?, CURRENT_TIMESTAMP)`)
      .run(sessionId, sessionId, status);
  },
  logMessage: (sessionId, jid, type, content) => {
    db.prepare(`INSERT INTO messages (session_id, jid, message_type, content) VALUES (?, ?, ?, ?)`)
      .run(sessionId, jid, type, content?.slice(0, 1000));
  },
  updateUser: (sessionId, jid, name) => {
    db.prepare(`INSERT OR REPLACE INTO users (jid, session_id, name, last_interaction) VALUES (?, ?, ?, CURRENT_TIMESTAMP)`)
      .run(jid, sessionId, name || "Inconnu");
  },
  logError: (sessionId, error) => {
    db.prepare(`INSERT INTO errors (session_id, error) VALUES (?, ?)`)
      .run(sessionId, error.toString().slice(0, 2000));
  },
};