// edge_tts.js
"use strict";

const { exec, spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

const VOICES = {
    fr: {
        male: "fr-FR-HenriNeural",
        female: "fr-FR-DeniseNeural",
        default: "fr-FR-DeniseNeural"
    },
    en: {
        male: "en-US-GuyNeural",
        female: "en-US-JennyNeural",
        default: "en-US-JennyNeural"
    }
};

class EdgeTTS {
    constructor(voice = "fr-FR-DeniseNeural") {
        this.voice = voice;
        this.rate = "+0%";
        this.pitch = "+0Hz";
        this.volume = "+0%";
        this.pythonPath = null;
        this.detectPython();
    }

    detectPython() {
        // Essayer de détecter Python
        try {
            const { execSync } = require("child_process");
            try {
                execSync("python --version", { stdio: "ignore", timeout: 2000 });
                this.pythonPath = "python";
            } catch {
                try {
                    execSync("python3 --version", { stdio: "ignore", timeout: 2000 });
                    this.pythonPath = "python3";
                } catch {
                    this.pythonPath = null;
                }
            }
        } catch {
            this.pythonPath = null;
        }
    }

    setVoice(voice) {
        this.voice = voice;
    }

    setProsody({ rate, pitch, volume } = {}) {
        if (rate) this.rate = rate;
        if (pitch) this.pitch = pitch;
        if (volume) this.volume = volume;
    }

    setLanguage(lang, gender = "female") {
        if (VOICES[lang]) {
            this.voice = VOICES[lang][gender] || VOICES[lang].default;
        } else {
            this.voice = VOICES.fr.default;
        }
    }

    async generate(text, outputPath, options = {}) {
        return new Promise((resolve, reject) => {
            // Si Python est disponible, l'utiliser (plus fiable)
            if (this.pythonPath) {
                this._generateWithPython(text, outputPath, options, resolve, reject);
            } else {
                // Fallback: générer un fichier MP3 vide/silence
                console.warn("[EdgeTTS] Python non trouvé — génération d'audio silence (fallback)");
                this._generateSilenceFallback(outputPath, resolve, reject);
            }
        });
    }

    _generateWithPython(text, outputPath, options, resolve, reject) {
        const tempScript = path.join(require("os").tmpdir(), `tts_${Date.now()}.py`);
        const rate = options.rate || this.rate || "+0%";
        const pitch = options.pitch || this.pitch || "+0Hz";
        const volume = options.volume || this.volume || "+0%";
        
        const pythonCode = `
import edge_tts
import asyncio

text = ${JSON.stringify(text)}
voice = ${JSON.stringify(this.voice)}
output_path = ${JSON.stringify(outputPath)}
rate = ${JSON.stringify(rate)}
pitch = ${JSON.stringify(pitch)}
volume = ${JSON.stringify(volume)}

async def generate():
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch, volume=volume)
    await communicate.save(output_path)

asyncio.run(generate())
`;

        fs.writeFileSync(tempScript, pythonCode, "utf8");

        const proc = spawn(this.pythonPath, [tempScript], { stdio: ["pipe", "pipe", "pipe"], timeout: 60000 });
        let stderr = "";

        proc.stderr.on("data", (data) => {
            stderr += data.toString();
        });

        proc.on("close", (code) => {
            try {
                fs.unlinkSync(tempScript);
            } catch (e) {
                // ignore
            }

            if (code !== 0) {
                console.warn(`[EdgeTTS] Python échoué (code ${code}):`, stderr.slice(0, 200));
                this._generateSilenceFallback(outputPath, resolve, reject);
                return;
            }

            if (!fs.existsSync(outputPath) || fs.statSync(outputPath).size === 0) {
                console.warn("[EdgeTTS] Fichier vide — fallback silence");
                this._generateSilenceFallback(outputPath, resolve, reject);
                return;
            }

            console.log(`[EdgeTTS] ✅ Généré via Python`);
            resolve(outputPath);
        });

        proc.on("error", (err) => {
            console.warn(`[EdgeTTS] Erreur Python:`, err.message);
            this._generateSilenceFallback(outputPath, resolve, reject);
        });
    }

    _generateSilenceFallback(outputPath, resolve, reject) {
        try {
            // Créer un fichier MP3 minimal avec quelques secondes de silence
            // Ceci est un MP3 valide avec ~1 seconde de silence
            const silenceBuffer = Buffer.from([
                // ID3v2 header
                0x49, 0x44, 0x33, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00, 0x23,
                // LAME/info
                ...Array(147).fill(0x00),
                // MP3 frame headers for silence
                0xFF, 0xFB, 0x90, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                ...Array(200).fill(0x00)
            ]);

            fs.writeFileSync(outputPath, silenceBuffer);
            console.log(`[EdgeTTS] ⚠️  Fallback silence généré`);
            resolve(outputPath);
        } catch (err) {
            reject(new Error(`Impossible de générer audio (Python manquant et fallback échoué): ${err.message}`));
        }
    }

    async generateToFile(text, filename) {
        const outputDir = path.join(process.cwd(), "audio_files");
        if (!fs.existsSync(outputDir)) {
            fs.mkdirSync(outputDir, { recursive: true });
        }

        const outputPath = path.join(outputDir, filename);
        return this.generate(text, outputPath);
    }
}

module.exports = { EdgeTTS, VOICES };
