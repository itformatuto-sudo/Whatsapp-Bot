// voice.js
"use strict";

const { exec } = require("child_process");
const fs = require("fs");
const path = require("path");
const https = require("https");
const http = require("http");

const VOICE = process.env.TTS_VOICE || "fr-FR-DeniseNeural";

// Pattern pour supprimer les emojis (identique au Python)
const EMOJI_PATTERN = new RegExp(
    "[" +
    "\u{1F600}-\u{1F64F}" +  // emoticons
    "\u{1F300}-\u{1F5FF}" +  // symbols & pictographs
    "\u{1F680}-\u{1F6FF}" +  // transport & map
    "\u{1F700}-\u{1F77F}" +
    "\u{1F780}-\u{1F7FF}" +
    "\u{1F800}-\u{1F8FF}" +
    "\u{1F900}-\u{1F9FF}" +
    "\u{1FA00}-\u{1FAFF}" +
    "\u{2702}-\u{27B0}" +
    "]+",
    "gu"
);

/**
 * Supprime les emojis d'un texte
 */
function removeEmojis(text) {
    return text.replace(EMOJI_PATTERN, "").trim();
}

/**
 * Génère un fichier audio MP3 via Google TTS (gratuit)
 * @param {string} text - Texte à synthétiser
 * @param {string} outputPath - Chemin de sortie
 * @param {string} lang - Langue (fr, en, etc.)
 */
function googleTTS(text, outputPath, lang = "fr") {
    return new Promise((resolve, reject) => {
        const encoded = encodeURIComponent(text);
        const url = `https://translate.google.com/translate_tts?ie=UTF-8&tl=${lang}&client=tw-ob&q=${encoded}`;

        const file = fs.createWriteStream(outputPath);

        https.get(url, (response) => {
            // Gérer les redirections
            if (response.statusCode >= 300 && response.statusCode < 400 && response.headers.location) {
                https.get(response.headers.location, (res2) => {
                    if (res2.statusCode === 200) {
                        res2.pipe(file);
                        file.on("finish", () => {
                            file.close();
                            resolve(outputPath);
                        });
                    } else {
                        file.close();
                        fs.unlinkSync(outputPath);
                        reject(new Error(`HTTP ${res2.statusCode}`));
                    }
                }).on("error", reject);
                return;
            }

            if (response.statusCode === 200) {
                response.pipe(file);
                file.on("finish", () => {
                    file.close();
                    resolve(outputPath);
                });
            } else {
                file.close();
                if (fs.existsSync(outputPath)) fs.unlinkSync(outputPath);
                reject(new Error(`HTTP ${response.statusCode}`));
            }
        }).on("error", (err) => {
            file.close();
            if (fs.existsSync(outputPath)) fs.unlinkSync(outputPath);
            reject(err);
        });
    });
}

/**
 * Vérifie si edge-tts est installé
 */
function isEdgeTTSAvailable() {
    try {
        const result = require("child_process").execSync("edge-tts --version", { timeout: 5000 });
        return !!result;
    } catch {
        return false;
    }
}

/**
 * Génère un fichier audio via Edge-TTS
 * @param {string} text - Texte à synthétiser
 * @param {string} outputPath - Chemin de sortie
 * @param {string} voice - Voix à utiliser
 */
function edgeTTS(text, outputPath, voice = VOICE) {
    return new Promise((resolve, reject) => {
        const tempDir = path.dirname(outputPath);
        if (!fs.existsSync(tempDir)) {
            fs.mkdirSync(tempDir, { recursive: true });
        }

        const tempFile = outputPath.replace(/\.\w+$/, ".txt");
        fs.writeFileSync(tempFile, text, "utf8");

        const cmd = `edge-tts --voice "${voice}" -f "${tempFile}" --write-media "${outputPath}"`;

        exec(cmd, { timeout: 30000, windowsHide: true }, (error, stdout, stderr) => {
            // Nettoyer le fichier temporaire
            if (fs.existsSync(tempFile)) {
                try { fs.unlinkSync(tempFile); } catch {}
            }

            if (error) {
                console.warn("edge-tts failed, falling back to Google TTS:", error.message);
                // Fallback à Google TTS
                googleTTS(text, outputPath, voice.startsWith("fr") ? "fr" : "en")
                    .then(resolve)
                    .catch(reject);
                return;
            }
            resolve(outputPath);
        });
    });
}

/**
 * Fonction principale de synthèse vocale
 * Essaie edge-tts d'abord, puis Google TTS en fallback
 * @param {string} text - Texte à synthétiser
 * @param {string} outputPath - Chemin de sortie
 * @param {string} voice - Voix (optionnel)
 */
async function generateSpeech(text, outputPath, voice = VOICE) {
    const cleanText = removeEmojis(text);
    
    if (!cleanText || cleanText.length < 2) {
        throw new Error("Texte vide après suppression des emojis");
    }

    console.log(`🎤 Génération audio pour: ${cleanText.slice(0, 50)}...`);

    // Créer le dossier de sortie si nécessaire
    const outputDir = path.dirname(outputPath);
    if (outputDir && !fs.existsSync(outputDir)) {
        fs.mkdirSync(outputDir, { recursive: true });
    }

    // Essayer edge-tts si installé
    if (isEdgeTTSAvailable()) {
        try {
            return await edgeTTS(cleanText, outputPath, voice);
        } catch (e) {
            console.warn("Edge-TTS error, trying Google TTS:", e.message);
        }
    }

    // Fallback: Google TTS
    const lang = voice.startsWith("fr") ? "fr" : "en";
    return await googleTTS(cleanText, outputPath, lang);
}

/**
 * Version synchrone simplifiée (pour les cas où on ne veut pas attendre)
 */
function generateSpeechSync(text, outputPath, voice = VOICE) {
    return generateSpeech(text, outputPath, voice);
}

module.exports = {
    generateSpeech,
    generateSpeechSync,
    googleTTS,
    edgeTTS,
    removeEmojis,
    isEdgeTTSAvailable,
    VOICE
};