# Contributing to Student Helper

## Get started

Follow the [local setup instructions](README.md#run-locally). The Expo app lives in `studentHelper/`. The Flask API, database models, and Socket.IO handlers live in `backend/`. Use a separate database and demo accounts for development.

For a bug report, include the app version or commit, device or browser, steps to reproduce, and expected and actual behavior. Use sample data and remove personal information and credentials from screenshots or logs.

## Make a change

1. Fork the repository and create a branch from `main`.
2. Keep the change focused and use the surrounding code’s conventions. Keep Bulgarian interface text consistent with the affected screens.
3. Run the checks below. For UI changes, try the affected workflow in the app and include screenshots if they help reviewers.
4. Open a pull request describing the change, how you verified it, and any setup or database changes reviewers need to know about.

Keep API keys, `.env` files, local databases, Chroma indexes, and student data out of commits.

## Run checks

For the frontend, run these commands from `studentHelper/`:

```bash
npm ci
npm run lint
npx tsc --noEmit
npx expo export --platform web
```

For the backend, install the requirements and run the integration suite from `backend/`. Use a separate PostgreSQL database and a role with permission to create schemas. The suite creates and removes its own schema and uses a local substitute for Gemini.

```bash
TEST_DATABASE_URL=postgresql+psycopg://studenthelper:local-password@localhost:5432/studenthelper_test \
  python -m unittest discover -s tests -v
```

Before changing a calendar, quiz, or account workflow, verify it in the app with a demo account. For AI changes, test with sample notes or images and a local Gemini key.
