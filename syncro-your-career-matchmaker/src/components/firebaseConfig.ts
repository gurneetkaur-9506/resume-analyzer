import { initializeApp, FirebaseApp } from 'firebase/app';
import { getAuth, Auth } from 'firebase/auth';
import { getFirestore, Firestore } from 'firebase/firestore';
import { getStorage, FirebaseStorage } from 'firebase/storage';

interface FirebaseConfig {
  apiKey: string;
  authDomain: string;
  projectId: string;
  storageBucket: string;
  messagingSenderId: string;
  appId: string;
  measurementId?: string;
}

const firebaseConfig: FirebaseConfig = {
  apiKey: "AIzaSyCyI0_8lWZETH58vjzD821sssUZVIr9nAI",
  authDomain: "resume-analyser-a54a8.firebaseapp.com",
  projectId: "resume-analyser-a54a8",
  storageBucket: "resume-analyser-a54a8.firebasestorage.app",
  messagingSenderId: "1049890318826",
  appId: "1:1049890318826:web:e3e2ff9e52c9a7a27daa93",
  measurementId: "G-3PN96NMXFM"
};

// Lazy initialization
let app: FirebaseApp | null = null;
let auth: Auth | null = null;
let db: Firestore | null = null;
let storage: FirebaseStorage | null = null;

const initializeFirebase = () => {
  if (!app) {
    console.log("Initializing Firebase app...");
    app = initializeApp(firebaseConfig);
    auth = getAuth(app);
    db = getFirestore(app);
    storage = getStorage(app);
    console.log("Firebase initialized successfully");
  }
  return { app, auth, db, storage };
};

export const getFirebaseAuth = (): Auth => {
  if (!auth) initializeFirebase();
  return auth!;
};

export const getFirebaseDb = (): Firestore => {
  if (!db) initializeFirebase();
  return db!;
};

export const getFirebaseStorage = (): FirebaseStorage => {
  if (!storage) initializeFirebase();
  return storage!;
};

export const getFirebaseApp = (): FirebaseApp => {
  if (!app) initializeFirebase();
  return app!;
};