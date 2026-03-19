/**
 * bicep_curl.js — Bicep Curl Exercise Logic
 * ============================================
 * JavaScript port of edge_device/exercises/bicep_curl.py
 *
 * Features:
 * - Auto-detect left/right arm based on wrist visibility
 * - Rep counting via state machine (Extend → Flex → Extend)
 * - Form error detection: elbow drift, shoulder raise, back lean
 */

class BicepCurlExercise extends BaseExercise {

    // Angle thresholds (degrees)
    static ANGLE_START = 160;   // Arm fully extended (start position)
    static ANGLE_END   = 40;    // Arm fully flexed (end position)

    // Error detection thresholds (normalized coordinates)
    static ELBOW_DRIFT_THRESHOLD    = 0.05;  // Max horizontal elbow movement
    static SHOULDER_RAISE_THRESHOLD = 0.03;  // Max shoulder raise
    static BACK_LEAN_THRESHOLD      = 155;   // Min back angle (shoulder-hip-knee)

    constructor() {
        super('Bicep Curl');
        this._prevElbowX = null;
        this._prevShoulderY = null;
        this._activeSide = null; // 'left' or 'right', auto-detected
    }

    /**
     * Auto-detect which arm is being exercised based on wrist visibility.
     * The side with higher wrist visibility is considered active.
     */
    _detectActiveSide(landmarks) {
        const leftVis  = getLandmarkVisibility(landmarks, LANDMARKS.LEFT_WRIST);
        const rightVis = getLandmarkVisibility(landmarks, LANDMARKS.RIGHT_WRIST);

        // Avoid rapid switching when visibility difference is small
        if (this._activeSide && Math.abs(leftVis - rightVis) < 0.1) {
            return this._activeSide;
        }

        return leftVis >= rightVis ? 'left' : 'right';
    }

    /** Get landmark indices for the active side. */
    _getJointIndices(side) {
        if (side === 'left') {
            return {
                shoulder: LANDMARKS.LEFT_SHOULDER,
                elbow:    LANDMARKS.LEFT_ELBOW,
                wrist:    LANDMARKS.LEFT_WRIST,
                hip:      LANDMARKS.LEFT_HIP,
                knee:     LANDMARKS.LEFT_KNEE,
            };
        }
        return {
            shoulder: LANDMARKS.RIGHT_SHOULDER,
            elbow:    LANDMARKS.RIGHT_ELBOW,
            wrist:    LANDMARKS.RIGHT_WRIST,
            hip:      LANDMARKS.RIGHT_HIP,
            knee:     LANDMARKS.RIGHT_KNEE,
        };
    }

    /**
     * Process one frame and return analysis results.
     *
     * @param {Array<Object>} landmarks - 33 landmarks from MediaPipe Pose
     * @returns {Object} { angle, reps, phase, is_error, error_message, new_rep, side }
     */
    process(landmarks) {
        let newRep = false;
        this._clearErrors();

        // --- Auto-detect active side ---
        this._activeSide = this._detectActiveSide(landmarks);
        const joints = this._getJointIndices(this._activeSide);

        // --- Get joint coordinates ---
        const shoulder = getLandmarkCoords(landmarks, joints.shoulder);
        const elbow    = getLandmarkCoords(landmarks, joints.elbow);
        const wrist    = getLandmarkCoords(landmarks, joints.wrist);
        const hip      = getLandmarkCoords(landmarks, joints.hip);
        const knee     = getLandmarkCoords(landmarks, joints.knee);

        // --- Calculate elbow angle ---
        const angle = calculateAngle(shoulder, elbow, wrist);

        // --- State machine for rep counting ---
        if (this.phase === ExercisePhase.IDLE) {
            if (angle > BicepCurlExercise.ANGLE_START) {
                this.phase = ExercisePhase.READY;
            }
        } else if (this.phase === ExercisePhase.READY) {
            if (angle < BicepCurlExercise.ANGLE_END) {
                this.phase = ExercisePhase.DOWN;
            }
        } else if (this.phase === ExercisePhase.DOWN) {
            if (angle > BicepCurlExercise.ANGLE_START) {
                this.phase = ExercisePhase.UP;
                this.repCount++;
                newRep = true;
            }
        }

        // Reset to READY after completing a rep
        if (this.phase === ExercisePhase.UP) {
            this.phase = ExercisePhase.READY;
        }

        // --- Form error detection ---

        // Error 1: Elbow drifting horizontally
        if (this._prevElbowX !== null) {
            const elbowDrift = Math.abs(elbow[0] - this._prevElbowX);
            if (elbowDrift > BicepCurlExercise.ELBOW_DRIFT_THRESHOLD) {
                this._addError('Keep your elbow stationary!');
            }
        }

        // Error 2: Shoulder shrugging
        if (this._prevShoulderY !== null) {
            const shoulderRaise = this._prevShoulderY - shoulder[1];
            if (shoulderRaise > BicepCurlExercise.SHOULDER_RAISE_THRESHOLD) {
                this._addError('Don\'t shrug! Use your arm muscles.');
            }
        }

        // Error 3: Back leaning (shoulder-hip-knee angle too small)
        const backAngle = calculateAngle(shoulder, hip, knee);
        if (backAngle < BicepCurlExercise.BACK_LEAN_THRESHOLD) {
            this._addError('Keep your back straight!');
        }

        // Update previous positions
        this._prevElbowX = elbow[0];
        this._prevShoulderY = shoulder[1];

        // Get primary error
        const { isError, errorMessage } = this._getPrimaryError();

        return {
            angle:         angle,
            reps:          this.repCount,
            phase:         this.phase,
            is_error:      isError,
            error_message: errorMessage,
            new_rep:       newRep,
            side:          this._activeSide,
        };
    }

    /** Reset to initial state. */
    reset() {
        this.repCount = 0;
        this.phase = ExercisePhase.IDLE;
        this._prevElbowX = null;
        this._prevShoulderY = null;
        this._activeSide = null;
    }
}
