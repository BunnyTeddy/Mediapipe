/**
 * audio_feedback.js — Text-to-Speech Feedback
 * ==============================================
 * JavaScript port of edge_device/utils/audio_feedback.py
 *
 * Uses the Web Speech API (speechSynthesis) for browser-native TTS.
 * Non-blocking with cooldown to prevent speech overlap.
 */

class AudioFeedback {
    /**
     * @param {number} [rate=1.0]   - Speech rate (0.1–10, default 1.0)
     * @param {number} [volume=0.9] - Volume (0.0–1.0)
     */
    constructor(rate = 1.0, volume = 0.9) {
        this._rate = rate;
        this._volume = volume;
        this._lastSpeakTime = 0;
        this._cooldownSeconds = 2.0; // Minimum 2 seconds between utterances
        this._isSpeaking = false;
        this._supported = 'speechSynthesis' in window;

        if (!this._supported) {
            console.warn('[Audio] Web Speech API not supported in this browser');
        }
    }

    /**
     * Speak text asynchronously (non-blocking).
     * Respects cooldown to avoid rapid-fire speech.
     *
     * @param {string} text - Text to speak
     */
    speakAsync(text) {
        if (!this._supported) return;
        if (this._isSpeaking) return;

        const now = Date.now() / 1000;
        if (now - this._lastSpeakTime < this._cooldownSeconds) return;

        this._isSpeaking = true;
        this._lastSpeakTime = now;

        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = this._rate;
        utterance.volume = this._volume;
        utterance.lang = 'en-US';

        utterance.onend = () => {
            this._isSpeaking = false;
        };
        utterance.onerror = (e) => {
            console.warn('[Audio] TTS error:', e.error);
            this._isSpeaking = false;
        };

        speechSynthesis.speak(utterance);
    }

    /**
     * Set the cooldown between utterances.
     * @param {number} seconds
     */
    setCooldown(seconds) {
        this._cooldownSeconds = seconds;
    }
}
