/**
 * mediapipe_runner.js — Main Web MediaPipe Orchestrator
 * ======================================================
 * JavaScript equivalent of edge_device/main.py
 *
 * Activated via URL parameter: dashboard.html?exercise=bicep_curl
 *
 * Responsibilities:
 *  1. Initialize MediaPipe Pose (via @mediapipe/pose CDN)
 *  2. Capture webcam via getUserMedia()
 *  3. Draw pose skeleton on <canvas> overlay
 *  4. Run selected exercise processor on each frame
 *  5. Push data to Firebase (URLLC channel) every SYNC_INTERVAL_MS
 *  6. Call existing dashboard functions for instant local UI updates
 */

// ============================================================
// CONFIGURATION
// ============================================================
const MP_CONFIG = {
    SYNC_INTERVAL_MS: 2000,       // Firebase sync interval (2 seconds)
    MODEL_COMPLEXITY: 1,          // 0 = Lite, 1 = Full, 2 = Heavy
    MIN_DETECTION_CONFIDENCE: 0.5,
    MIN_TRACKING_CONFIDENCE: 0.5,
    CAMERA_WIDTH: 640,
    CAMERA_HEIGHT: 480,
};

// Available exercises — maps URL param value to constructor
const WEB_EXERCISES = {
    'bicep_curl': () => new BicepCurlExercise(),
    'squat':      () => new SquatExercise(),
};

// ============================================================
// MEDIAPIPE RUNNER CLASS
// ============================================================
class MediaPipeRunner {
    constructor() {
        this.exercise = null;
        this.exerciseName = '';
        this.sessionId = '';
        this.audio = new AudioFeedback();
        this.isRunning = false;

        // DOM references
        this.videoEl = null;
        this.canvasEl = null;
        this.canvasCtx = null;

        // Firebase sync timing
        this._lastSyncTime = 0;
        this._sessionStartTime = 0;
        this._frameCount = 0;

        // MediaPipe instances
        this._pose = null;
        this._camera = null;
    }

    /**
     * Check URL params and prepare web MediaPipe if exercise param is present.
     * Does NOT auto-start — waits for user to click Start.
     * @returns {boolean} true if web mode was activated
     */
    tryActivate() {
        const params = new URLSearchParams(window.location.search);
        const exerciseParam = params.get('exercise');

        if (!exerciseParam) return false;

        const exerciseFactory = WEB_EXERCISES[exerciseParam];
        if (!exerciseFactory) {
            console.error(`[MediaPipe] Unknown exercise: "${exerciseParam}". Available: ${Object.keys(WEB_EXERCISES).join(', ')}`);
            return false;
        }

        this.exerciseName = exerciseParam;
        this.exercise = exerciseFactory();
        this.sessionId = this._createSessionId();

        console.log(`[MediaPipe] Web mode ready — Exercise: ${exerciseParam}. Press Start to begin.`);

        // Show Start button, hide Stop
        const btnStart = document.getElementById('btnStart');
        const btnStop = document.getElementById('btnStop');
        if (btnStart) btnStart.style.display = 'flex';
        if (btnStop) btnStop.style.display = 'none';

        return true;
    }

    /** Public method to start the session (called after countdown). */
    startSession() {
        this._initAndStart();
    }

    /** Generate a unique session ID based on current time. */
    _createSessionId() {
        const now = new Date();
        const pad = (n) => String(n).padStart(2, '0');
        return `session_${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}_${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}`;
    }

    /** Initialize MediaPipe, camera, and start processing. */
    async _initAndStart() {
        // Update dashboard session display
        if (typeof SESSION_ID !== 'undefined') {
            SESSION_ID = this.sessionId;
        }
        const sessionIdEl = document.getElementById('sessionId');
        if (sessionIdEl) sessionIdEl.textContent = this.sessionId;

        // Get DOM elements
        this.videoEl = document.getElementById('webcamVideo');
        this.canvasEl = document.getElementById('poseCanvas');

        if (!this.videoEl || !this.canvasEl) {
            console.error('[MediaPipe] Missing video or canvas elements in DOM');
            return;
        }

        this.canvasCtx = this.canvasEl.getContext('2d');

        // Show loading state in overlay
        const overlay = document.getElementById('videoOverlay');
        if (overlay) {
            overlay.innerHTML = `
                <span class="material-symbols-outlined text-6xl animate-pulse">neurology</span>
                <p class="text-sm font-medium">Loading AI Model...</p>
                <div class="flex items-center gap-2 text-xs text-white/30">
                    <span class="material-symbols-outlined text-sm">cell_tower</span>
                    Initializing MediaPipe Pose
                </div>
            `;
        }

        // Set up connection status
        if (typeof setConnectionStatus === 'function') {
            setConnectionStatus(true);
        }

        try {
            await this._initMediaPipe();
            await this._startCamera();
            this.isRunning = true;
            this._sessionStartTime = Date.now();
            console.log('[MediaPipe] Running — press Q or close tab to stop');
        } catch (err) {
            console.error('[MediaPipe] Failed to initialize:', err);
            if (overlay) {
                overlay.innerHTML = `
                    <span class="material-symbols-outlined text-6xl text-coral">error</span>
                    <p class="text-sm font-medium text-coral">Failed to start</p>
                    <p class="text-xs text-white/40">${err.message}</p>
                `;
            }
        }
    }

    /** Initialize the MediaPipe Pose solution. */
    _initMediaPipe() {
        return new Promise((resolve, reject) => {
            if (typeof Pose === 'undefined') {
                reject(new Error('MediaPipe Pose SDK not loaded. Check CDN script tags.'));
                return;
            }

            this._pose = new Pose({
                locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/pose/${file}`,
            });

            this._pose.setOptions({
                modelComplexity:       MP_CONFIG.MODEL_COMPLEXITY,
                smoothLandmarks:       true,
                enableSegmentation:    false,
                smoothSegmentation:    false,
                minDetectionConfidence: MP_CONFIG.MIN_DETECTION_CONFIDENCE,
                minTrackingConfidence:  MP_CONFIG.MIN_TRACKING_CONFIDENCE,
            });

            this._pose.onResults((results) => this._onPoseResults(results));

            // Initialize the model (downloads WASM + model)
            this._pose.initialize().then(resolve).catch(reject);
        });
    }

    /** Start webcam capture using MediaPipe Camera utility. */
    _startCamera() {
        return new Promise((resolve, reject) => {
            if (typeof Camera === 'undefined') {
                reject(new Error('MediaPipe Camera Utils not loaded. Check CDN script tags.'));
                return;
            }

            this._camera = new Camera(this.videoEl, {
                onFrame: async () => {
                    if (this._pose && this.isRunning) {
                        await this._pose.send({ image: this.videoEl });
                    }
                },
                width: MP_CONFIG.CAMERA_WIDTH,
                height: MP_CONFIG.CAMERA_HEIGHT,
            });

            this._camera.start()
                .then(() => {
                    console.log('[MediaPipe] Camera started');
                    resolve();
                })
                .catch((err) => {
                    reject(new Error(`Camera access denied: ${err.message}`));
                });
        });
    }

    /**
     * Called on every frame with pose detection results.
     * This is the core processing loop — equivalent to the while loop in main.py.
     */
    _onPoseResults(results) {
        if (!this.canvasEl || !this.canvasCtx) return;

        const w = this.videoEl.videoWidth || MP_CONFIG.CAMERA_WIDTH;
        const h = this.videoEl.videoHeight || MP_CONFIG.CAMERA_HEIGHT;

        // Resize canvas to match video
        this.canvasEl.width = w;
        this.canvasEl.height = h;

        // Show canvas, hide overlay and static image
        this.canvasEl.style.display = 'block';
        const overlay = document.getElementById('videoOverlay');
        if (overlay) overlay.style.display = 'none';
        const liveStream = document.getElementById('liveStream');
        if (liveStream) liveStream.style.display = 'none';

        // Draw the camera frame
        this.canvasCtx.save();
        this.canvasCtx.clearRect(0, 0, w, h);
        this.canvasCtx.drawImage(results.image, 0, 0, w, h);

        this._frameCount++;

        // Default values
        let angle = 0;
        let reps = this.exercise.repCount;
        let phase = this.exercise.phase;
        let isError = false;
        let errorMessage = '';
        let newRep = false;

        if (results.poseLandmarks) {
            const landmarks = results.poseLandmarks;

            // --- Draw skeleton ---
            this._drawSkeleton(landmarks, w, h);

            // --- Process exercise ---
            const result = this.exercise.process(landmarks);
            angle        = result.angle || 0;
            reps         = result.reps || 0;
            phase        = result.phase || 'IDLE';
            isError      = result.is_error || false;
            errorMessage = result.error_message || '';
            newRep       = result.new_rep || false;

            // --- Audio feedback ---
            if (isError) {
                this.audio.speakAsync(errorMessage);
            }
            if (newRep) {
                this.audio.speakAsync(`Rep ${reps}`);
            }
        }

        // --- Draw on-screen info (angle display) ---
        this._drawAngleOverlay(angle, w, h);

        this.canvasCtx.restore();

        // --- Update dashboard UI directly ---
        this._updateDashboardUI(angle, reps, phase, isError, errorMessage);

        // --- Sync to Firebase at configured interval ---
        const now = Date.now();
        if (now - this._lastSyncTime >= MP_CONFIG.SYNC_INTERVAL_MS) {
            this._syncToFirebase(angle, reps, phase, isError, errorMessage);
            this._lastSyncTime = now;
        }
    }

    /**
     * Draw the pose skeleton on canvas using MediaPipe drawing utils.
     */
    _drawSkeleton(landmarks, canvasWidth, canvasHeight) {
        if (typeof drawConnectors !== 'undefined' && typeof POSE_CONNECTIONS !== 'undefined') {
            drawConnectors(this.canvasCtx, landmarks, POSE_CONNECTIONS, {
                color: '#00BFA6',
                lineWidth: 3,
            });
        }
        if (typeof drawLandmarks !== 'undefined') {
            drawLandmarks(this.canvasCtx, landmarks, {
                color: '#FF6B6B',
                lineWidth: 1,
                radius: 4,
                fillColor: '#FFB347',
            });
        }
    }

    /**
     * Draw angle value on the canvas as an overlay.
     */
    _drawAngleOverlay(angle, w, h) {
        this.canvasCtx.fillStyle = 'rgba(0, 0, 0, 0.5)';
        this.canvasCtx.fillRect(10, 10, 180, 40);

        this.canvasCtx.fillStyle = '#00BFA6';
        this.canvasCtx.font = 'bold 14px Inter, sans-serif';
        this.canvasCtx.fillText(`Angle: ${angle.toFixed(1)}°`, 20, 35);

        this.canvasCtx.fillStyle = '#FFB347';
        this.canvasCtx.fillText(`${this.exerciseName.replace('_', ' ').toUpperCase()}`, 120, 35);
    }

    /**
     * Update the existing dashboard UI elements directly.
     * Calls the global functions defined in dashboard.js and charts.js.
     */
    _updateDashboardUI(angle, reps, phase, isError, errorMessage) {
        // Build a data object that matches what the dashboard expects
        const data = {
            exercise:      this.exerciseName,
            rep_count:     reps,
            angle:         angle.toFixed(2),
            phase:         phase,
            status:        isError ? 'ERROR' : 'OK',
            error_message: errorMessage,
            timestamp:     Date.now(),
        };

        // Update stat cards
        if (typeof updateStats === 'function') {
            updateStats(data);
        }

        // Update alerts
        if (typeof updateAlerts === 'function') {
            updateAlerts(data);
        }

        // Update chart (throttled — every 5th frame to avoid overwhelming the chart)
        if (this._frameCount % 5 === 0 && typeof addChartPoint === 'function') {
            const timeLabel = new Date().toLocaleTimeString('en-US', {
                hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit',
            });
            addChartPoint(timeLabel, parseFloat(angle));
        }
    }

    /**
     * Push exercise data to Firebase.
     * Uses the same data structure as the Python edge_device.
     */
    _syncToFirebase(angle, reps, phase, isError, errorMessage) {
        if (typeof database === 'undefined' || !database) return;

        const data = {
            session_id:    this.sessionId,
            timestamp:     Date.now(),
            exercise:      this.exerciseName,
            angle:         Math.round(angle * 100) / 100,
            reps:          reps,
            is_error:      isError,
            error_message: errorMessage,
            phase:         phase,
        };

        try {
            // URLLC channel — latest exercise data
            database.ref(`sessions/${this.sessionId}/latest`).set(data);

            // History log
            database.ref(`sessions/${this.sessionId}/history`).push(data);

            // Also add to history table via direct UI call
            if (typeof addHistoryRow === 'function') {
                addHistoryRow({
                    ...data,
                    rep_count: reps,
                    status: isError ? 'ERROR' : 'OK',
                });
            }
        } catch (err) {
            console.warn('[MediaPipe] Firebase sync error:', err.message);
        }
    }

    /** Stop the runner and release resources. */
    stop() {
        this.isRunning = false;
        if (this._camera) {
            this._camera.stop();
            this._camera = null;
        }
        if (this._pose) {
            this._pose.close();
            this._pose = null;
        }

        const duration = (Date.now() - this._sessionStartTime) / 1000;
        console.log(`[MediaPipe] Session ended — ${this.exercise.repCount} reps in ${duration.toFixed(1)}s`);

        // Hide canvas, show overlay
        const canvas = document.getElementById('poseCanvas');
        if (canvas) canvas.style.display = 'none';
        const overlay = document.getElementById('videoOverlay');
        if (overlay) {
            overlay.style.display = 'flex';
            overlay.innerHTML = `
                <span class="material-symbols-outlined text-6xl text-primary">check_circle</span>
                <p class="text-sm font-medium text-white/70">Session ended — ${this.exercise.repCount} reps in ${duration.toFixed(0)}s</p>
                <p class="text-xs text-white/30">Press Start to begin a new session</p>
            `;
        }

        // Show Start, hide Stop
        const btnStart = document.getElementById('btnStart');
        const btnStop = document.getElementById('btnStop');
        if (btnStart) btnStart.style.display = 'flex';
        if (btnStop) btnStop.style.display = 'none';
    }

    /** Reset exercise state for a new session. */
    resetForNewSession() {
        this.exercise.reset();
        this.sessionId = this._createSessionId();
        this._frameCount = 0;
        this._lastSyncTime = 0;
    }
}

// ============================================================
// AUTO-INITIALIZATION
// ============================================================
// Global runner instance
let mediapipeRunner = null;

document.addEventListener('DOMContentLoaded', () => {
    // Check if we should activate web MediaPipe mode
    const runner = new MediaPipeRunner();
    const activated = runner.tryActivate();

    if (activated) {
        mediapipeRunner = runner;

        // Prevent default Firebase listeners / demo mode from starting
        // by setting a global flag that dashboard.js can check
        window.__webMediaPipeActive = true;

        // Handle page close — stop runner gracefully
        window.addEventListener('beforeunload', () => {
            if (mediapipeRunner) mediapipeRunner.stop();
        });
    }
});
