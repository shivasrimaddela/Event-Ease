import os

from dotenv import load_dotenv

load_dotenv()


def _require(name: str) -> str:
    """Read a required setting; refuse to start if it is missing or blank."""
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Environment variable {name} is not set. "
            "Copy backend/.env.example to backend/.env and fill it in."
        )
    return value


MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "eventease")

# Tokens are signed with this secret: anyone who knows it can mint tokens for
# any user and role, so there is deliberately no default value.
JWT_SECRET = _require("JWT_SECRET")
if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters long.")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

# Optional: the chatbot is disabled when no key is configured.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
