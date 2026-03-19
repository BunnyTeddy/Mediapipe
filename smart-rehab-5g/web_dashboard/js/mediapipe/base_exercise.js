/**
 * base_exercise.js — Base class for all exercises
 * ==================================================
 * JavaScript port of edge_device/exercises/base_exercise.py
 *
 * Defines a common interface so new exercises can be added easily.
 * All exercise modules (BicepCurl, Squat, …) extend this class.
 */

// ============================================================
// Exercise Phase Enum (State Machine)
// ============================================================
const ExercisePhase = Object.freeze({
    IDLE:  'IDLE',    // Not started
    READY: 'READY',   // In starting position
    DOWN:  'DOWN',    // Descending / flexing phase
    UP:    'UP',      // Ascending / extending phase
    HOLD:  'HOLD',    // Holding position (if needed)
});

// ============================================================
// Base Exercise Class
// ============================================================
class BaseExercise {
    /**
     * @param {string} name - Display name of the exercise
     */
    constructor(name) {
        this.name = name;
        this.repCount = 0;
        this.phase = ExercisePhase.IDLE;
        this._errors = [];
    }

    /**
     * Process a single frame from MediaPipe.
     * Must be overridden by subclasses.
     *
     * @param {Array<Object>} landmarks - 33 landmarks from MediaPipe Pose
     * @returns {Object} Analysis result
     */
    process(landmarks) {
        throw new Error('process() must be implemented by subclass');
    }

    /**
     * Reset exercise to initial state.
     * Must be overridden by subclasses.
     */
    reset() {
        throw new Error('reset() must be implemented by subclass');
    }

    /** Add an error to the current frame's error list. */
    _addError(message) {
        this._errors.push(message);
    }

    /** Clear the error list. */
    _clearErrors() {
        this._errors = [];
    }

    /**
     * Get the most important error (first one).
     * @returns {Object} { isError: boolean, errorMessage: string }
     */
    _getPrimaryError() {
        if (this._errors.length > 0) {
            return { isError: true, errorMessage: this._errors[0] };
        }
        return { isError: false, errorMessage: '' };
    }

    /** Get exercise info summary. */
    getInfo() {
        return {
            name: this.name,
            reps: this.repCount,
            phase: this.phase,
        };
    }
}
