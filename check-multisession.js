#!/usr/bin/env node
/**
 * ✅ Script de vérification Multi-Session
 * Lance les tests pour s'assurer que tout fonctionne
 */

const fs = require('fs');
const path = require('path');

const colors = {
  green: text => `\x1b[32m${text}\x1b[0m`,
  red: text => `\x1b[31m${text}\x1b[0m`,
  yellow: text => `\x1b[33m${text}\x1b[0m`,
  blue: text => `\x1b[36m${text}\x1b[0m`,
};

let passedTests = 0;
let failedTests = 0;

function test(name, condition) {
  if (condition) {
    console.log(`  ${colors.green('✓')} ${name}`);
    passedTests++;
  } else {
    console.log(`  ${colors.red('✗')} ${name}`);
    failedTests++;
  }
}

console.log(`\n${colors.blue('🧪 Vérification Multi-Session WBOT')}\n`);

// Test 1: Fichiers existants
console.log(colors.blue('📋 Fichiers requis:'));
test('connect.js existe', fs.existsSync('./connect.js'));
test('session-manager.js existe', fs.existsSync('./session-manager.js'));
test('.sessions.json existe', fs.existsSync('./.sessions.json'));
test('multi_bot.bat existe', fs.existsSync('./multi_bot.bat'));
test('multi_bot.sh existe', fs.existsSync('./multi_bot.sh'));
test('MULTI_SESSION_GUIDE.md existe', fs.existsSync('./MULTI_SESSION_GUIDE.md'));
test('MULTI_SESSION_QUICKSTART.md existe', fs.existsSync('./MULTI_SESSION_QUICKSTART.md'));

// Test 2: Contenu des fichiers
console.log(`\n${colors.blue('🔍 Contenu des fichiers:')}`);

const connectContent = fs.readFileSync('./connect.js', 'utf8');
test('connect.js utilise SESSION_ID', connectContent.includes('SESSION_ID'));
test('connect.js a wa_session_${sessionId}', connectContent.includes('wa_session_'));

const sessionMgrContent = fs.readFileSync('./session-manager.js', 'utf8');
test('session-manager.js a class SessionManager', sessionMgrContent.includes('class SessionManager'));
test('session-manager.js peut lancer des sessions', sessionMgrContent.includes('launchSession'));

const sessionsConfig = JSON.parse(fs.readFileSync('./.sessions.json', 'utf8'));
test('.sessions.json a sessions array', Array.isArray(sessionsConfig.sessions));
test('.sessions.json a settings', sessionsConfig.settings !== undefined);

// Test 3: Structure de session.json
console.log(`\n${colors.blue('⚙️ Configuration sessions:')}`);
if (sessionsConfig.sessions.length > 0) {
  const firstSession = sessionsConfig.sessions[0];
  test('Session a id', firstSession.id !== undefined);
  test('Session a enabled', typeof firstSession.enabled === 'boolean');
  console.log(`   ${colors.yellow('→')} Sessions trouvées: ${sessionsConfig.sessions.length}`);
} else {
  console.log(`   ${colors.yellow('→')} Aucune session configurée (créer avec: multi_bot.bat add bot1)`);
}

test('autoRestart activé', sessionsConfig.settings?.autoRestart === true);
test('logDir configuré', sessionsConfig.settings?.logDir === './logs');

// Test 4: Dépendances
console.log(`\n${colors.blue('📦 Dépendances:')}`);
try {
  require('chalk');
  console.log(`  ${colors.green('✓')} chalk installé`);
  passedTests++;
} catch (e) {
  console.log(`  ${colors.red('✗')} chalk non installé (install avec: npm install chalk)`);
  failedTests++;
}

try {
  require('@whiskeysockets/baileys');
  console.log(`  ${colors.green('✓')} @whiskeysockets/baileys installé`);
  passedTests++;
} catch (e) {
  console.log(`  ${colors.red('✗')} @whiskeysockets/baileys non installé`);
  failedTests++;
}

// Test 5: Node version
console.log(`\n${colors.blue('🔧 Environnement:')}`);
const nodeVersion = process.version;
test(`Node.js 14+ (actuellement ${nodeVersion})`, parseInt(nodeVersion.slice(1)) >= 14);

// Résumé
console.log(`\n${colors.blue('📊 Résumé:')}`);
console.log(`  ${colors.green(`${passedTests} tests réussis`)}`);
if (failedTests > 0) {
  console.log(`  ${colors.red(`${failedTests} tests échoués`)}`);
}

console.log(`\n${colors.blue('🚀 Prochaines étapes:')}`);
console.log(`  1. npm install chalk`);
console.log(`  2. multi_bot.bat add bot1`);
console.log(`  3. Éditer .sessions.json (enabled: true)`);
console.log(`  4. multi_bot.bat start all`);
console.log(`  5. multi_bot.bat status`);

console.log(`\n${colors.blue('📚 Documentation:')}`);
console.log(`  • MULTI_SESSION_QUICKSTART.md  → Démarrage rapide`);
console.log(`  • MULTI_SESSION_GUIDE.md       → Guide complet`);
console.log(`  • session-manager.js           → Code du gestionnaire\n`);

if (failedTests === 0) {
  console.log(colors.green('✅ Tous les tests réussis! Tu es prêt à utiliser multi-session.\n'));
  process.exit(0);
} else {
  console.log(colors.yellow(`⚠️  ${failedTests} problème(s) à corriger avant de démarrer.\n`));
  process.exit(1);
}
