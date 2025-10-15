📸 ##Instagram Replica (FastAPI + Firebase + Firestore + Cloud Storage)

This is a simplified Instagram-like web application built using FastAPI, Firebase Authentication, Firestore, and Google Cloud Storage.
Users can create profiles, follow each other, post images with captions, view timelines, and comment on posts.

🚀 #Features
🔐 Authentication

Secure login/logout implemented exactly via firebase-login.js.

No other login methods are allowed.

🧩 #Firestore Collections

User – Stores profile data, followers, and following relationships.

Post – Contains Username (ascending) and Date (descending) for indexed queries.

Each user’s profile is initialized automatically upon first login.

📸 #Core Functionalities

Create and view user profiles.

Upload image posts (PNG or JPG) with captions.

View user’s posts in reverse chronological order.

Follow/Unfollow users from their profile pages.

Search users by profile name prefix and visit their profiles.

See followers/following lists with clickable usernames.

Timeline showing the latest 50 posts from followed users.

Comment on posts (max 200 characters) and view comments in reverse order.

Expand button for loading more comments.

Clean, intuitive user interface.

📁 #Project Structure


├── static/
│   ├── firebase-login.js       # Handles Firebase authentication
│   └── styles.css              # App styling
│
├── templates/
│   ├── main.html               # Home / timeline page
│   ├── profile.html            # User profile page
│   ├── search.html             # User search page
│   ├── timeline.html           # Timeline feed view
│   └── user_list.html          # Followers / following list
│
├── local_constants.py          # Firebase and Firestore configuration
│
├── main.py                     # FastAPI backend entry point
│
└── README.md                   # Project documentation

⚙️ #Setup Instructions
1️⃣ Create and Activate Virtual Environment
python -m venv insta_venv


Windows:

insta_venv\Scripts\activate.bat


2️⃣ Install Dependencies

3️⃣ Run the FastAPI App
python main.py

4️⃣ Access the App

Visit in your browser:
👉 http://127.0.0.1:8000

🧠 Notes

Image uploads are stored in Google Cloud Storage.

All non-image file formats are automatically rejected.

Firestore is used for all structured data.

Each post and comment is shown in reverse chronological order.

UI designed for simplicity and responsiveness.