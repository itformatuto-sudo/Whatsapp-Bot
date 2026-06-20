// simple_memory.js
"use strict";

const fs = require("fs");
const path = require("path");

const MEMORY_FILE = path.join(__dirname, "./data/chat_memory.json");
const MAX_MESSAGES = 100;

class SimpleMemory {
    constructor(filePath = MEMORY_FILE) {
        this.filePath = filePath;
        this.memory = this._loadMemory();
    }

    /**
     * Charge la mémoire depuis le fichier JSON
     */
    _loadMemory() {
        try {
            if (fs.existsSync(this.filePath)) {
                const data = fs.readFileSync(this.filePath, "utf8");
                return JSON.parse(data);
            }
        } catch (e) {
            console.warn("Erreur chargement mémoire:", e.message);
        }
        return {};
    }

    /**
     * Sauvegarde la mémoire dans le fichier JSON
     */
    _saveMemory() {
        try {
            fs.writeFileSync(this.filePath, JSON.stringify(this.memory, null, 2), "utf8");
        } catch (e) {
            console.error("Erreur sauvegarde mémoire:", e.message);
        }
    }

    /**
     * Récupère le contexte des derniers messages d'un utilisateur
     * @param {string} userId - ID de l'utilisateur
     * @param {number} maxMessages - Nombre max de messages à récupérer (défaut: 3)
     * @returns {string} - Contexte formaté
     */
    getContext(userId, maxMessages = 3) {
        if (!this.memory[userId]) {
            return "";
        }

        const messages = this.memory[userId].messages || [];
        const lastMessages = messages.slice(-maxMessages);

        if (!lastMessages.length) return "";

        const contextLines = [];
        for (const msg of lastMessages) {
            contextLines.push(`Utilisateur: ${msg.user || ""}`);
            contextLines.push(`Assistant: ${msg.bot || ""}`);
        }

        return contextLines.join("\n");
    }

    /**
     * Sauvegarde un échange utilisateur/bot
     * @param {string} userId - ID de l'utilisateur
     * @param {string} userMessage - Message de l'utilisateur
     * @param {string} botResponse - Réponse du bot
     */
    saveMessage(userId, userMessage, botResponse) {
        if (!this.memory[userId]) {
            this.memory[userId] = {
                created: new Date().toISOString(),
                messages: []
            };
        }

        // Ajouter le nouvel échange
        this.memory[userId].messages.push({
            user: userMessage,
            bot: botResponse,
            time: new Date().toISOString()
        });

        // Garder seulement les MAX_MESSAGES derniers messages
        if (this.memory[userId].messages.length > MAX_MESSAGES) {
            this.memory[userId].messages = this.memory[userId].messages.slice(-MAX_MESSAGES);
        }

        // Mettre à jour la date de modification
        this.memory[userId].updated = new Date().toISOString();

        // Sauvegarder
        this._saveMemory();

        console.log(`💾 Mémoire sauvegardée pour ${userId}`);
    }

    /**
     * Efface la mémoire d'un utilisateur
     */
    clearUser(userId) {
        delete this.memory[userId];
        this._saveMemory();
    }

    /**
     * Efface toute la mémoire
     */
    clearAll() {
        this.memory = {};
        this._saveMemory();
    }
}

// Instance globale - UNE SEULE LIGNE comme en Python
const memory = new SimpleMemory();

module.exports = { memory, SimpleMemory };