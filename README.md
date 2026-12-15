# EventEase

A full-stack event platform: **organizers** publish events, **participants** discover and register for them, and an optional AI assistant (Google Gemini) answers questions about the events.

- **Frontend:** React 19, Vite 7, Tailwind CSS v4, React Router, Axios
- **Backend:** Python, FastAPI, Pydantic, JWT authentication, bcrypt
- **Database:** MongoDB (accessed with the async Motor driver)
- **Tests:** pytest with an in-memory MongoDB, so no database is needed to run them

---

## Features

- Sign up and sign in with JWT authentication. Every new account is a **participant**.
- Browse events and view their details without an account.
- Participants register for events (one registration per event) and see them under **My Registrations**.
- Organizers create, edit and delete **their own** events and see who registered.
- Admins manage users and grant the organizer or admin role.
- Optional chatbot that answers questions about listed events.

---

## Prerequisites

Install these first. The versions shown are the minimum.

| Tool | Version | Check with | Get it |
|---|---|---|---|
| Git | any | `git --version` | https://git-scm.com |
| Python | **3.10+** | `python3 --version` (Windows: `python --version`) | https://www.python.org/downloads/ |
| Node.js | **20.19+ or 22.12+** (needed by Vite 7) | `node --version` | https://nodejs.org (LTS) |
| MongoDB | 6.0+ | `mongod --version` | see step 2 |

You **don't** need to create the database or its collections by hand. MongoDB creates the `eventease` database and its `users`, `events` and `registrations` collections automatically the first time the app writes to them.

---

## Setup (first time)

All commands are run from a terminal. Windows differences are noted where they matter.

### 1. Clone the repository
```bash
git clone https://github.com/shivasrimaddela/Event-Ease.git
cd Event-Ease
```

### 2. Start MongoDB

Choose **one** of these options.

**Option A: install MongoDB locally**
- **macOS (Homebrew):**
  ```bash
  brew tap mongodb/brew
  brew install mongodb-community
  brew services start mongodb-community
  ```
- **Windows:** install "MongoDB Community Server" from https://www.mongodb.com/try/download/community and keep "Install as a Service" ticked. It then starts automatically.
- **Linux (Ubuntu/Debian):** follow https://www.mongodb.com/docs/manual/administration/install-on-linux/, then run `sudo systemctl start mongod`.

By default MongoDB listens only on your own machine (`127.0.0.1:27017`), which is what you want for development.

**Option B: Docker**
```bash
docker run -d --name eventease-mongo -p 127.0.0.1:27017:27017 -v eventease-data:/data/db mongo:8
```
Keep the `127.0.0.1:` prefix so the database is reachable only from your computer.

**Option C: MongoDB Atlas (free cloud database)**
1. Create a free cluster at https://www.mongodb.com/cloud/atlas.
2. Create a database user, and allow your own IP address under *Network Access*. Don't use `0.0.0.0/0`.
3. Copy the connection string (`mongodb+srv://...`). You'll use it as `MONGO_URI` in step 3.

### 3. Set up the backend
```bash
cd backend

# Create and activate a virtual environment (an isolated set of Python packages)
python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate

# Install the dependencies
pip install -r requirements.txt

# Create your local settings file from the template
cp .env.example .env                # Windows: copy .env.example .env
```

Now open `backend/.env` in an editor and fill it in:

| Setting | Required? | What to put |
|---|---|---|
| `JWT_SECRET` | **Yes**: the server refuses to start without it | A random string of at least 32 characters. Generate one with `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `MONGO_URI` | No (default `mongodb://localhost:27017`) | Change it only if you used Atlas or a different host or port |
| `DB_NAME` | No (default `eventease`) | Any database name |
| `GEMINI_API_KEY` | No | Leave it empty to turn the chatbot off. To turn it on, get a free key at https://aistudio.google.com/apikey |
| `GEMINI_MODEL` | No | The Gemini model to use; the default is set in `.env.example` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No (default 60) | How long a login lasts |

> `.env` holds your secrets and is listed in `.gitignore`. **Never commit it.** Put real values only in `.env`, never in `.env.example`.

Start the API:
```bash
uvicorn main:app --reload
```
The API runs at http://127.0.0.1:8000. Interactive API docs are at http://127.0.0.1:8000/docs.

### 4. Set up the frontend
Open a **second terminal** and leave the backend running in the first.
```bash
cd frontend
npm ci          # installs the exact versions listed in package-lock.json
npm run dev
```
Open **http://localhost:5173** in your browser.

The frontend expects the API at `http://127.0.0.1:8000`, which is set in `frontend/src/api/axios.js` and `frontend/src/components/Chatbot/Chatbot.jsx`. The backend only accepts requests from `http://localhost:5173` and `http://127.0.0.1:5173` (CORS, set in `backend/main.py`). If you change either port, update both places.

### 5. Create your first admin and organizer
Every account starts as a **participant**, so nobody can make themselves an organizer. To get an organizer account:

1. Sign up in the app.
2. In a terminal, from `backend/`, with the virtual environment active, run:
   ```bash
   python scripts/set_roles.py you@example.com admin
   ```
   Valid roles are `participant`, `organizer` and `admin`, and you can give more than one, for example `participant organizer`. Admins can do everything an organizer can.
3. **Log out and log back in** so the navbar shows the Dashboard.

After that, an admin can grant roles to other users through the API at `PUT /users/{user_id}/roles`. You can try it from http://127.0.0.1:8000/docs.

---

## Running it again later
```bash
# Terminal 1: backend
cd backend
source venv/bin/activate            # Windows: venv\Scripts\activate
uvicorn main:app --reload

# Terminal 2: frontend
cd frontend
npm run dev
```
Make sure MongoDB is running too. If you used Homebrew: `brew services start mongodb-community`. If you used Docker: `docker start eventease-mongo`.

---

## Running the tests
The tests use an in-memory MongoDB, so they don't need a database server or a `.env` file.
```bash
cd backend
source venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

---

## Project structure
```
backend/
  main.py              FastAPI app: CORS and router registration (entry point)
  config.py            Reads settings from .env; refuses to start without JWT_SECRET
  database.py          MongoDB connection (Motor)
  auth.py              Password hashing (bcrypt) and JWT creation
  deps.py              Shared auth dependencies: get_current_user, require_role
  routes/              auth_routes, events, registrations, users (admin), ai_agent
  schemas/             Pydantic request/response models
  models/helpers.py    Converts MongoDB documents to JSON
  scripts/set_roles.py Grants roles from the command line
  tests/               pytest suite
frontend/
  src/main.jsx         React entry point
  src/App.jsx          Routes
  src/context/         AuthProvider (login state)
  src/api/axios.js     HTTP client that attaches the login token
  src/pages/           Home, Signup, Signin, Dashboard, EventDetails, MyRegistrations
  src/components/      Navbar, EventCard, Chatbot, Footer
```

---

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| `RuntimeError: Environment variable JWT_SECRET is not set` | You haven't created `backend/.env`, or `JWT_SECRET` is empty. Do step 3. |
| `JWT_SECRET must be at least 32 characters long` | Generate a longer secret with the command in step 3. |
| `ServerSelectionTimeoutError` or `Connection refused :27017` | MongoDB isn't running. Start it (step 2) or check `MONGO_URI`. |
| `pip install` fails on `bcrypt` or `cryptography` | Upgrade pip first with `pip install --upgrade pip`, and check `python3 --version` is 3.10+. |
| `uvicorn: command not found` | The virtual environment isn't active. Run `source venv/bin/activate` (Windows: `venv\Scripts\activate`). |
| `npm run dev` says Vite needs a newer Node | Install Node 20.19+ or 22 LTS. |
| Browser console shows a CORS error | Use exactly `http://localhost:5173`, and make sure the backend is on port 8000. |
| The Dashboard link doesn't appear after you were granted the organizer role | Log out and log back in. |
| Chatbot says "The assistant is not configured" | Add `GEMINI_API_KEY` to `backend/.env` and restart the backend. |
| Chatbot shows a model "not found / no longer available" error | Set `GEMINI_MODEL` in `.env` to a current model from https://ai.google.dev/gemini-api/docs/models. |
| Requests start failing with 401 after about an hour | Your login expired (`ACCESS_TOKEN_EXPIRE_MINUTES`). Log out and back in. |

---

## Contributors

| Contributor | Areas |
|---|---|
| Vamshi Krishna, Rama Krishna, Althaf | Product features, React frontend, FastAPI routes, data model, chatbot ([vk-2828/EventEase](https://github.com/vk-2828/EventEase)) |
| Shiva Sri Maddela | Security architecture (centralized authentication, role- and ownership-based authorization, admin API, secret handling), data integrity, test suite, dependency packaging, AI model integration, setup documentation |

See the commit history for the details of each change.
