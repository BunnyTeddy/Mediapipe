/**
 * firebase_init.js — Firebase Web SDK Initialization
 * ===================================================
 * Initializes the Firebase app and Realtime Database reference.
 *
 * INSTRUCTIONS:
 * Replace the placeholder values below with your actual Firebase
 * project configuration from Firebase Console > Project Settings.
 */

const firebaseConfig = {
    apiKey: "AIzaSyBvkSm-Xe9Kdakx80WR0keai7i3nmibuFs",
    authDomain: "smart-rehab-5g.firebaseapp.com",
    databaseURL: "https://smart-rehab-5g-default-rtdb.firebaseio.com",
    projectId: "smart-rehab-5g",
    storageBucket: "smart-rehab-5g.firebasestorage.app",
    messagingSenderId: "610684867207",
    appId: "1:610684867207:web:1ca24893545e0a60e9de22"
};


// Initialize Firebase
let app, database;
try {
    app = firebase.initializeApp(firebaseConfig);
    database = firebase.database();
    console.log("[Firebase] Initialized successfully");
} catch (e) {
    console.warn("[Firebase] Could not initialize:", e.message);
    console.warn("[Firebase] Running in DEMO mode — replace config in firebase_init.js");
}
