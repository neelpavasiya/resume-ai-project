# Firebase Cloud Services Integration & Setup Guide

This guide details how Firebase Cloud services (Authentication, Firestore, Storage) are configured for the **AI Resume Screening & Career Recommendation System**.

---

## 1. Firebase Project Overview

The system uses Firebase to provide:
1. **Firebase Authentication (Email/Password)**: Authenticates recruiters and candidate users securely.
2. **Cloud Firestore (NoSQL Document Database)**: Persists user-isolated analysis history, skill gaps, and match explanations under `users/{uid}/analyses/{analysis_id}`.
3. **Firebase Storage (Cloud Object Storage)**: Stores candidate resume files under `resumes/{uid}/{timestamp}_{filename}`.
4. **Firebase Admin SDK (Python)**: Provides privileged server-side management without requiring complex client SDKs.

---

## 2. Step-by-Step Firebase Console Configuration

### Step A: Create Firebase Project
1. Go to the [Firebase Console](https://console.firebase.google.com/).
2. Click **Add Project** and name it (e.g., `resume-ai-msc-project`).
3. (Optional) Disable Google Analytics for academic development.
4. Click **Create Project**.

### Step B: Enable Email/Password Authentication
1. Navigation Menu: **Build** -> **Authentication**.
2. Click **Get Started**.
3. Under **Sign-in method**, select **Email/Password**.
4. Enable **Email/Password** and click **Save**.

### Step C: Enable Cloud Firestore Database
1. Navigation Menu: **Build** -> **Firestore Database**.
2. Click **Create Database**.
3. Choose **Production mode**.
4. Select your preferred Cloud region (e.g., `asia-south1` or `us-central1`).
5. Click **Enable**.

### Step D: Enable Firebase Storage
1. Navigation Menu: **Build** -> **Storage**.
2. Click **Get Started**.
3. Choose **Production mode**.
4. Select default Cloud Storage location.
5. Click **Done**.

---

## 3. Web API Key & Credentials Configuration

### Obtaining Web API Key
1. Go to **Project Settings** (gear icon) -> **General**.
2. Scroll to **Your apps** and select the **Web app** (`</>`) icon.
3. Register the app with nickname `Resume AI Web`.
4. Copy the `apiKey` value (e.g., `AIzaSy...`).
5. Paste it in your local `.env` file or `.streamlit/secrets.toml`:

```env
FIREBASE_WEB_API_KEY=AIzaSy...
```

### Service Account Key Setup (Optional for Full Admin Access)
1. Go to **Project Settings** -> **Service Accounts**.
2. Click **Generate new private key** and download the JSON file.
3. Save the file as `.streamlit/firebase_key.json` or paste credentials into `.streamlit/secrets.toml`:

```toml
[firebase_credentials]
type = "service_account"
project_id = "your-project-id"
private_key_id = "your-private-key-id"
private_key = "-----BEGIN PRIVATE KEY-----\n..."
client_email = "firebase-adminsdk-xxx@your-project-id.iam.gserviceaccount.com"
client_id = "xxx"
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
```

> **Note**: If no service account JSON is provided, the application gracefully degrades to local SQLite storage while maintaining complete UI functionality.

---

## 4. Deploying Security Rules

### Firestore Security Rules ([firestore.rules](file:///c:/Users/Neel/OneDrive/Documents/resume_ai_project/firestore.rules))
Go to **Firestore Database** -> **Rules** tab in the Firebase Console and deploy:

```javascript
rules_version = '2';

service cloud.firestore {
  match /databases/{database}/documents {
    match /users/{userId} {
      allow read, write: if request.auth != null && request.auth.uid == userId;
      match /analyses/{analysisId} {
        allow read, write, create, delete: if request.auth != null && request.auth.uid == userId;
      }
    }
    match /{document=**} {
      allow read, write: if false;
    }
  }
}
```

### Storage Security Rules ([storage.rules](file:///c:/Users/Neel/OneDrive/Documents/resume_ai_project/storage.rules))
Go to **Storage** -> **Rules** tab in the Firebase Console and deploy:

```javascript
rules_version = '2';

service firebase.storage {
  match /b/{bucket}/o {
    match /resumes/{userId}/{allPaths=**} {
      allow read, write, create, delete: if request.auth != null && request.auth.uid == userId;
    }
    match /{allPaths=**} {
      allow read, write: if false;
    }
  }
}
```

---

## 5. Security & Isolation Verification

Run the automated isolation test to verify multi-user cloud security:

```powershell
.\.venv\Scripts\pytest.exe tests/test_user_isolation.py
```

This verifies that User A cannot read, modify, or delete User B's records in Firestore or Storage.
