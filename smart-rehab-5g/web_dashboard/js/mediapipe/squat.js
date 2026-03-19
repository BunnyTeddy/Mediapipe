/**
 * squat.js — Squat Exercise Logic
 * ==================================
 * JavaScript port of edge_device/exercises/squat.py
 *
 * Features:
 * - Tracks both left and right knee angles
 * - Rep counting via state machine (Stand → Squat → Stand)
 * - Form error detection: knee over toe, back lean, leg asymmetry, depth
 */

class SquatExercise extends BaseExercise {

    // Angle thresholds (degrees)
    static ANGLE_STANDING = 160;  // Knee angle when standing
    static ANGLE_SQUAT    = 90;   // Knee angle for full squat
    static ANGLE_PARTIAL  = 120;  // Warning threshold for insufficient depth

    // Error detection thresholds
    static KNEE_OVER_TOE_THRESHOLD = 0.02;  // Knee past toe (normalized)
    static BACK_LEAN_THRESHOLD     = 30;    // Max back lean (degrees)
    static SYMMETRY_THRESHOLD      = 15;    // Max angle difference between legs (degrees)

    constructor() {
        super('Squat');
        this._minAngleInRep = 180; // Tracks deepest angle in current rep
    }

    /**
     * Process one frame and return analysis results.
     *
     * @param {Array<Object>} landmarks - 33 landmarks from MediaPipe Pose
     * @returns {Object} { angle, reps, phase, is_error, error_message, new_rep, left_knee_angle, right_knee_angle }
     */
    process(landmarks) {
        let newRep = false;
        this._clearErrors();

        // --- Get joint coordinates (BOTH SIDES) ---
        const leftHip      = getLandmarkCoords(landmarks, LANDMARKS.LEFT_HIP);
        const leftKnee     = getLandmarkCoords(landmarks, LANDMARKS.LEFT_KNEE);
        const leftAnkle    = getLandmarkCoords(landmarks, LANDMARKS.LEFT_ANKLE);
        const leftShoulder = getLandmarkCoords(landmarks, LANDMARKS.LEFT_SHOULDER);
        const leftFoot     = getLandmarkCoords(landmarks, LANDMARKS.LEFT_FOOT_INDEX);

        const rightHip   = getLandmarkCoords(landmarks, LANDMARKS.RIGHT_HIP);
        const rightKnee  = getLandmarkCoords(landmarks, LANDMARKS.RIGHT_KNEE);
        const rightAnkle = getLandmarkCoords(landmarks, LANDMARKS.RIGHT_ANKLE);

        // --- Calculate knee angles (both sides) ---
        const leftKneeAngle  = calculateAngle(leftHip, leftKnee, leftAnkle);
        const rightKneeAngle = calculateAngle(rightHip, rightKnee, rightAnkle);

        // Use average as primary angle
        const kneeAngle = (leftKneeAngle + rightKneeAngle) / 2;

        // --- Calculate back angle (Shoulder → Hip → Knee) ---
        const backAngle = calculateAngle(leftShoulder, leftHip, leftKnee);

        // --- Track minimum angle in current rep ---
        if (this.phase === ExercisePhase.READY || this.phase === ExercisePhase.DOWN) {
            this._minAngleInRep = Math.min(this._minAngleInRep, kneeAngle);
        }

        // --- State machine for rep counting ---
        if (this.phase === ExercisePhase.IDLE) {
            if (kneeAngle > SquatExercise.ANGLE_STANDING) {
                this.phase = ExercisePhase.READY;
                this._minAngleInRep = kneeAngle;
            }
        } else if (this.phase === ExercisePhase.READY) {
            if (kneeAngle < SquatExercise.ANGLE_SQUAT) {
                this.phase = ExercisePhase.DOWN;
            }
        } else if (this.phase === ExercisePhase.DOWN) {
            if (kneeAngle > SquatExercise.ANGLE_STANDING) {
                this.phase = ExercisePhase.UP;
                this.repCount++;
                newRep = true;
            }
        }

        // Reset to READY after completing a rep
        if (this.phase === ExercisePhase.UP) {
            // Warn if squat wasn't deep enough
            if (this._minAngleInRep > SquatExercise.ANGLE_PARTIAL) {
                this._addError(`Squat deeper! Min angle: ${this._minAngleInRep.toFixed(0)}°`);
            }
            this.phase = ExercisePhase.READY;
            this._minAngleInRep = kneeAngle;
        }

        // --- Form error detection ---

        // Error 1: Knee past toes
        const kneeX = leftKnee[0];
        const toeX  = leftFoot[0];
        if (kneeX - toeX > SquatExercise.KNEE_OVER_TOE_THRESHOLD) {
            this._addError('Knees should not go past your toes!');
        }

        // Error 2: Back leaning too much
        if (backAngle < (180 - SquatExercise.BACK_LEAN_THRESHOLD)) {
            this._addError('Keep your back straight!');
        }

        // Error 3: Leg asymmetry
        const angleDiff = Math.abs(leftKneeAngle - rightKneeAngle);
        if (angleDiff > SquatExercise.SYMMETRY_THRESHOLD) {
            this._addError(`Legs uneven! Difference: ${angleDiff.toFixed(0)}°`);
        }

        // Get primary error
        const { isError, errorMessage } = this._getPrimaryError();

        return {
            angle:            kneeAngle,
            reps:             this.repCount,
            phase:            this.phase,
            is_error:         isError,
            error_message:    errorMessage,
            new_rep:          newRep,
            left_knee_angle:  Math.round(leftKneeAngle * 10) / 10,
            right_knee_angle: Math.round(rightKneeAngle * 10) / 10,
        };
    }

    /** Reset to initial state. */
    reset() {
        this.repCount = 0;
        this.phase = ExercisePhase.IDLE;
        this._minAngleInRep = 180;
    }
}
