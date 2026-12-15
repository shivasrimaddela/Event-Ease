"""Grant roles to an existing account, e.g. to create the first admin.

Run from the backend/ directory with the venv active:
    python scripts/set_roles.py you@example.com admin
    python scripts/set_roles.py organizer@example.com participant organizer
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import db  # noqa: E402
from deps import VALID_ROLES  # noqa: E402


async def main(email: str, roles: list[str]) -> None:
    invalid = set(roles) - VALID_ROLES
    if invalid:
        sys.exit(f"Unknown role(s): {', '.join(sorted(invalid))}. Valid: {', '.join(sorted(VALID_ROLES))}")
    result = await db.users.update_one({"email": email}, {"$set": {"roles": roles}})
    if result.matched_count == 0:
        sys.exit(f"No user with email {email}. Sign up in the app first.")
    print(f"{email} now has roles: {', '.join(roles)}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1], sys.argv[2:]))
