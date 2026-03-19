/**
 * geometry.js — Angle and landmark utilities for MediaPipe Pose
 * ==============================================================
 * JavaScript port of edge_device/utils/geometry.py
 *
 * Provides angle calculation between 3 joints and landmark extraction.
 * Uses pure Math (no numpy dependency).
 */

/**
 * Calculate the angle at vertex B in triangle ABC.
 *
 * Uses the formula:
 *   angle = arccos( (BA · BC) / (|BA| × |BC|) )
 *
 * @param {Array<number>} pointA - [x, y] or [x, y, z] — Point A
 * @param {Array<number>} pointB - [x, y] or [x, y, z] — Point B (vertex)
 * @param {Array<number>} pointC - [x, y] or [x, y, z] — Point C
 * @returns {number} Angle at B in degrees (0–180)
 */
function calculateAngle(pointA, pointB, pointC) {
    // Only use x, y
    const ax = pointA[0], ay = pointA[1];
    const bx = pointB[0], by = pointB[1];
    const cx = pointC[0], cy = pointC[1];

    // Vectors BA and BC
    const baX = ax - bx, baY = ay - by;
    const bcX = cx - bx, bcY = cy - by;

    // Dot product
    const dot = baX * bcX + baY * bcY;

    // Magnitudes
    const magBA = Math.sqrt(baX * baX + baY * baY);
    const magBC = Math.sqrt(bcX * bcX + bcY * bcY);

    // Cosine of angle (with epsilon to avoid division by zero)
    let cosAngle = dot / (magBA * magBC + 1e-6);

    // Clamp to [-1, 1] to avoid NaN from arccos
    cosAngle = Math.max(-1, Math.min(1, cosAngle));

    // Convert radians to degrees
    return Math.acos(cosAngle) * (180 / Math.PI);
}

/**
 * Extract (x, y, z) coordinates from a MediaPipe landmark.
 *
 * @param {Array<Object>} landmarks - Array of landmarks from MediaPipe Pose
 * @param {number} index - Landmark index (0–32)
 * @returns {Array<number>} [x, y, z] normalized coordinates
 */
function getLandmarkCoords(landmarks, index) {
    const lm = landmarks[index];
    return [lm.x, lm.y, lm.z];
}

/**
 * Get the visibility score of a landmark.
 *
 * @param {Array<Object>} landmarks - Array of landmarks from MediaPipe Pose
 * @param {number} index - Landmark index
 * @returns {number} Visibility (0.0–1.0)
 */
function getLandmarkVisibility(landmarks, index) {
    return landmarks[index].visibility;
}

/**
 * Calculate Euclidean distance between two 2D points.
 *
 * @param {Array<number>} pointA - [x, y]
 * @param {Array<number>} pointB - [x, y]
 * @returns {number} Distance
 */
function calculateDistance(pointA, pointB) {
    const dx = pointA[0] - pointB[0];
    const dy = pointA[1] - pointB[1];
    return Math.sqrt(dx * dx + dy * dy);
}

// ============================================================
// MEDIAPIPE POSE LANDMARK INDICES (33 points)
// ============================================================
const LANDMARKS = {
    NOSE: 0,
    LEFT_EYE_INNER: 1,
    LEFT_EYE: 2,
    LEFT_EYE_OUTER: 3,
    RIGHT_EYE_INNER: 4,
    RIGHT_EYE: 5,
    RIGHT_EYE_OUTER: 6,
    LEFT_EAR: 7,
    RIGHT_EAR: 8,
    MOUTH_LEFT: 9,
    MOUTH_RIGHT: 10,
    LEFT_SHOULDER: 11,
    RIGHT_SHOULDER: 12,
    LEFT_ELBOW: 13,
    RIGHT_ELBOW: 14,
    LEFT_WRIST: 15,
    RIGHT_WRIST: 16,
    LEFT_PINKY: 17,
    RIGHT_PINKY: 18,
    LEFT_INDEX: 19,
    RIGHT_INDEX: 20,
    LEFT_THUMB: 21,
    RIGHT_THUMB: 22,
    LEFT_HIP: 23,
    RIGHT_HIP: 24,
    LEFT_KNEE: 25,
    RIGHT_KNEE: 26,
    LEFT_ANKLE: 27,
    RIGHT_ANKLE: 28,
    LEFT_HEEL: 29,
    RIGHT_HEEL: 30,
    LEFT_FOOT_INDEX: 31,
    RIGHT_FOOT_INDEX: 32,
};
