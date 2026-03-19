/**
 * dashboard.js — Real-time Dashboard Logic
 * ==========================================
 * Connects to Firebase Realtime Database and updates the UI.
 * Handles: stat cards, alerts, video stream, chart, history table, clock.
 *
 * Adapted for the new bright Tailwind-based UI.
 */

// ============================================================
// CONFIGURATION
// ============================================================
let SESSION_ID = 'default_session';
const MAX_HISTORY_ROWS = 50;

// ============================================================
// DOM ELEMENTS
// ============================================================
const dom = {
    exerciseName: document.getElementById('exerciseName'),
    repCount:     document.getElementById('repCount'),
    currentAngle: document.getElementById('currentAngle'),
    angleProgress:document.getElementById('angleProgress'),
    currentPhase: document.getElementById('currentPhase'),
    statusDot:    document.getElementById('statusDot'),
    statusText:   document.getElementById('statusText'),
    connectionStatus: document.getElementById('connectionStatus'),
    currentTime:  document.getElementById('currentTime'),
    currentDate:  document.getElementById('currentDate'),
    sessionId:    document.getElementById('sessionId'),
    alertSection: document.getElementById('alertSection'),
    alertText:    document.getElementById('alertText'),
    liveStream:   document.getElementById('liveStream'),
    videoOverlay: document.getElementById('videoOverlay'),
    historyBody:  document.getElementById('historyBody'),
    historyCount: document.getElementById('historyCount'),
};

let historyEntries = 0;
let isFirstHistoryEntry = true;

// ============================================================
// CLOCK
// ============================================================
function updateClock() {
    const now = new Date();
    const timeStr = now.toLocaleTimeString('en-US', {
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
    const dateStr = now.toLocaleDateString('en-US', {
        weekday: 'short',
        month: 'short',
        day: 'numeric'
    });

    if (dom.currentTime) dom.currentTime.textContent = timeStr;
    if (dom.currentDate) dom.currentDate.textContent = dateStr;
}

// ============================================================
// CONNECTION STATUS
// ============================================================
function setConnectionStatus(online) {
    if (!dom.statusDot || !dom.statusText || !dom.connectionStatus) return;

    if (online) {
        dom.statusDot.className = 'w-2 h-2 rounded-full bg-primary live-dot';
        dom.statusText.textContent = 'LIVE';
        dom.connectionStatus.className = 'flex items-center gap-2 px-3 py-1.5 rounded-full bg-primary/10 text-primary text-xs font-bold';
    } else {
        dom.statusDot.className = 'w-2 h-2 rounded-full bg-slate-400';
        dom.statusText.textContent = 'OFFLINE';
        dom.connectionStatus.className = 'flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-100 text-slate-500 text-xs font-bold';
    }
}

// ============================================================
// STAT CARDS UPDATE
// ============================================================
function updateStats(data) {
    if (!data) return;

    // Exercise name
    if (dom.exerciseName && data.exercise) {
        dom.exerciseName.textContent = formatExerciseName(data.exercise);
    }

    // Rep count
    if (dom.repCount && data.rep_count !== undefined) {
        dom.repCount.textContent = data.rep_count;
    }

    // Angle
    if (data.angle !== undefined) {
        const angle = parseFloat(data.angle).toFixed(1);
        if (dom.currentAngle) dom.currentAngle.textContent = angle;

        // Update progress bar (0-180 range)
        if (dom.angleProgress) {
            const pct = Math.min((parseFloat(angle) / 180) * 100, 100);
            dom.angleProgress.style.width = pct + '%';
        }
    }

    // Phase
    if (dom.currentPhase && data.phase) {
        dom.currentPhase.textContent = data.phase;
    }
}

/**
 * Format exercise name from snake_case to Title Case.
 */
function formatExerciseName(name) {
    if (!name) return 'Unknown';
    return name
        .replace(/_/g, ' ')
        .replace(/\b\w/g, (c) => c.toUpperCase());
}

// ============================================================
// ALERTS
// ============================================================
function updateAlerts(data) {
    if (!data || !dom.alertSection) return;

    const hasAlert = data.status === 'ERROR' ||
                     data.status === 'error' ||
                     (data.angle && parseFloat(data.angle) > 160);

    if (hasAlert) {
        let msg = 'Posture alert detected — ';
        if (data.angle && parseFloat(data.angle) > 160) {
            msg += `Joint angle (${parseFloat(data.angle).toFixed(1)}°) exceeds safe range!`;
        } else {
            msg += `Status: ${data.status}`;
        }
        dom.alertText.textContent = msg;
        dom.alertSection.classList.remove('hidden');
    }
}

function dismissAlert() {
    if (dom.alertSection) {
        dom.alertSection.classList.add('hidden');
    }
}

// Make dismissAlert available globally for the onclick handler
window.dismissAlert = dismissAlert;

// ============================================================
// SESSION HISTORY TABLE
// ============================================================
function addHistoryRow(data) {
    if (!dom.historyBody || !data) return;

    // Clear the "No session data yet" placeholder on first entry
    if (isFirstHistoryEntry) {
        dom.historyBody.innerHTML = '';
        isFirstHistoryEntry = false;
    }

    const time = data.timestamp ?
        new Date(data.timestamp).toLocaleTimeString('en-US', { hour12: false }) :
        new Date().toLocaleTimeString('en-US', { hour12: false });

    const exercise = formatExerciseName(data.exercise || 'Unknown');
    const reps = data.rep_count ?? '--';
    const angle = data.angle ? parseFloat(data.angle).toFixed(1) + '°' : '--';
    const phase = data.phase || '--';
    const isOk = data.status !== 'ERROR' && data.status !== 'error';

    const statusHtml = isOk
        ? `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-primary/10 text-primary text-xs font-bold">
               <span class="material-symbols-outlined text-xs">check_circle</span> OK
           </span>`
        : `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-coral/10 text-coral text-xs font-bold">
               <span class="material-symbols-outlined text-xs">error</span> Alert
           </span>`;

    const row = document.createElement('tr');
    row.className = 'hover:bg-slate-50/50 transition-colors';
    row.innerHTML = `
        <td class="px-5 py-3 text-slate-500 font-mono text-xs">${time}</td>
        <td class="px-5 py-3 font-semibold text-slate-800">${exercise}</td>
        <td class="px-5 py-3 font-bold text-slate-900">${reps}</td>
        <td class="px-5 py-3 font-mono text-slate-700">${angle}</td>
        <td class="px-5 py-3 capitalize text-slate-600">${phase}</td>
        <td class="px-5 py-3">${statusHtml}</td>
    `;

    // Insert at top (newest first)
    dom.historyBody.insertBefore(row, dom.historyBody.firstChild);

    // Trim old rows
    historyEntries++;
    if (historyEntries > MAX_HISTORY_ROWS) {
        dom.historyBody.removeChild(dom.historyBody.lastChild);
    }

    // Update count
    if (dom.historyCount) {
        dom.historyCount.textContent = `${Math.min(historyEntries, MAX_HISTORY_ROWS)} entries`;
    }
}

// ============================================================
// VIDEO STREAM UPDATE
// ============================================================
function updateVideoStream(frameData) {
    if (!dom.liveStream || !frameData) return;

    dom.liveStream.src = 'data:image/jpeg;base64,' + frameData;
    dom.liveStream.style.display = 'block';
    if (dom.videoOverlay) dom.videoOverlay.style.display = 'none';
}

// ============================================================
// FIREBASE LISTENERS
// ============================================================
function startFirebaseListeners() {
    if (typeof firebase === 'undefined' || !database) {
        console.warn('[Dashboard] Firebase not available — running in demo mode');
        setConnectionStatus(false);
        // Skip demo mode if web MediaPipe is active (it handles UI updates directly)
        if (!window.__webMediaPipeActive) {
            startDemoMode();
        }
        return;
    }

    // Set session ID display
    if (dom.sessionId) dom.sessionId.textContent = SESSION_ID;

    // 1. Listen to latest exercise data (URLLC)
    const latestRef = database.ref(`sessions/${SESSION_ID}/latest`);
    latestRef.on('value', (snapshot) => {
        const data = snapshot.val();
        if (!data) return;

        setConnectionStatus(true);
        updateStats(data);
        updateAlerts(data);

        // Add data point to chart
        const timeLabel = new Date().toLocaleTimeString('en-US', {
            hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit'
        });
        if (data.angle !== undefined) {
            addChartPoint(timeLabel, parseFloat(data.angle));
        }
    }, (error) => {
        console.error('[Firebase] Listener error:', error);
        setConnectionStatus(false);
    });

    // 2. Listen to history entries
    const historyRef = database.ref(`sessions/${SESSION_ID}/history`);
    historyRef.orderByKey().limitToLast(MAX_HISTORY_ROWS).on('child_added', (snapshot) => {
        addHistoryRow(snapshot.val());
    });

    // 3. Listen to video stream (eMBB)
    const streamRef = database.ref(`stream/${SESSION_ID}/frame`);
    streamRef.on('value', (snapshot) => {
        const frameData = snapshot.val();
        if (frameData && frameData.data) {
            updateVideoStream(frameData.data);
        }
    });

    // 4. Monitor connection state
    database.ref('.info/connected').on('value', (snap) => {
        setConnectionStatus(snap.val() === true);
    });
}

// ============================================================
// DEMO MODE (when Firebase is not configured)
// ============================================================
function startDemoMode() {
    console.log('[Dashboard] Starting demo mode with sample data...');
    if (dom.sessionId) dom.sessionId.textContent = 'DEMO';

    const exercises = ['bicep_curl', 'shoulder_press', 'lateral_raise', 'knee_extension'];
    const phases = ['up', 'down', 'hold', 'rest'];
    let demoReps = 0;

    setInterval(() => {
        demoReps++;
        const exercise = exercises[Math.floor(Math.random() * exercises.length)];
        const phase = phases[Math.floor(Math.random() * phases.length)];
        const angle = (Math.random() * 140 + 20).toFixed(1);
        const isOk = Math.random() > 0.15;

        const data = {
            exercise: exercise,
            rep_count: demoReps,
            angle: angle,
            phase: phase,
            status: isOk ? 'OK' : 'ERROR',
            timestamp: Date.now(),
        };

        updateStats(data);
        updateAlerts(data);
        addHistoryRow(data);

        const timeLabel = new Date().toLocaleTimeString('en-US', {
            hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit'
        });
        addChartPoint(timeLabel, parseFloat(angle));

        setConnectionStatus(true);
    }, 2000);
}

// ============================================================
// INITIALIZATION
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
    // Start clock
    updateClock();
    setInterval(updateClock, 1000);

    // Start Firebase listeners (or demo mode)
    startFirebaseListeners();
});
