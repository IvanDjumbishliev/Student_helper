# Student Helper

Student Helper combines a school planner, study assistant, and practice quizzes in a Bulgarian-language app. The Expo frontend connects to a Flask API that stores accounts, events, conversations, and study progress.

## Screenshots

These screenshots were captured from the running Expo web app at a phone-sized viewport using sample data.

| Dashboard | Calendar |
| --- | --- |
| <img src="docs/screenshots/dashboard.png" width="270" alt="Dashboard with the next deadline, quick actions, schedule, and quiz statistics"> | <img src="docs/screenshots/calendar.png" width="270" alt="Monthly calendar with homework and project entries for the selected date"> |

| Practice quiz setup | Schoolwork review |
| --- | --- |
| <img src="docs/screenshots/practice-quiz.png" width="270" alt="Practice quiz setup with a selected math test, topic notes, and question count"> | <img src="docs/screenshots/schoolwork.png" width="270" alt="Schoolwork review form with work type, subject, grade, notes, and photo attachments"> |

## Features

| Feature | What you can do |
| --- | --- |
| Dashboard | See the next deadline, upcoming schoolwork, recent AI analyses, completed practice quizzes, and your average quiz score. |
| Calendar | Add and delete homework, tests, and projects. Use the camera to scan a school schedule and let the app extract and add dated entries. |
| Practice quizzes | Select a test from the calendar, enter study notes or attach up to two photos, and choose a question count. Answer the generated multiple-choice questions, see which answers were correct, and save the score to your account. |
| AI chat | Ask study questions with text or an image. Replies stream as they arrive, and you can reopen past conversations. The assistant can use relevant calendar items to answer planning questions. |
| Schoolwork review | Submit notes and optional photos about homework, a project, or a previous exam. The assistant gives topic-specific guidance and can use past quiz performance for the subject. Reopen saved reviews from your activity. |
| Account | Register and sign in, update your profile photo or password, and view recent schoolwork activity. |

AI chat, schedule scanning, quizzes, and schoolwork review use Gemini. Prompts can include the notes, images, and relevant study context you provide. Use a phone to try the camera workflows.

## Run locally

You’ll need Node.js 22, npm, Python 3.12, a local PostgreSQL database, and a Gemini API key to try AI features.

```bash
git clone https://github.com/IvanDjumbishliev/Student_helper.git
cd Student_helper
```

### Backend

Create an empty PostgreSQL database and make sure your local database user can create tables in it. Create `backend/.env` with your own values.

```dotenv
DATABASE_URL=postgresql+psycopg://studenthelper:local-password@localhost:5432/studenthelper
JWT_SECRET_KEY=replace-with-a-long-random-secret
GEMINI_API_KEY=replace-with-your-key
```

```bash
cd backend
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

The API listens on port 5000 and creates its tables at startup. The first run downloads the sentence-transformer model used by the local Chroma search index.

### Frontend

From the repository root, open a second terminal and run:

```bash
cd studentHelper
npm ci
npm run web
```

Register a demo account in the browser to try the app. For Expo Go on a physical device, connect the phone and computer to the same network and start Expo with the computer’s LAN IP address.

```bash
EXPO_PUBLIC_API_URL=http://192.168.1.10:5000 npm start
```

Replace the example address with your computer’s LAN IP, then scan the Expo QR code.

## Student testing

If you’re a student trying the app, add a sample deadline, find it on the dashboard, and try a practice quiz or schoolwork review. Tell us which task you tried, where you got stuck, and what would make the app more useful for your schoolwork. Include your device, app version or commit, and what you expected to happen. Use sample coursework and leave out names, email addresses, grades, and identifiable photos. [Share feedback on GitHub Issues](https://github.com/IvanDjumbishliev/Student_helper/issues/new).

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and testing instructions. The project is licensed under the [GNU General Public License v3.0](LICENSE.txt).
