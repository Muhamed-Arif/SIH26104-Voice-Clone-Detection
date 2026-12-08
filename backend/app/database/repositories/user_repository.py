import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.base import User
from app.security.authentication import verify_password, get_password_hash


class UserRepository:
    """Data access repository for Users and Credentials."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_user(
        self,
        username: str,
        password: str,
        role: str = "analyst",
        additional_metadata: Optional[Dict[str, Any]] = None,
        user_id: Optional[uuid.UUID] = None,
    ) -> User:
        """Creates a new user record with hashed password stored securely in auth_metadata."""
        user_id = user_id or uuid.uuid4()
        metadata = dict(additional_metadata) if additional_metadata else {}
        metadata["username"] = username
        metadata["password_hash"] = get_password_hash(password)

        user = User(
            id=user_id,
            role=role,
            auth_metadata=metadata,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def get_user_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        """Retrieves a user by their UUID primary key."""
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Retrieves a user by their unique username from auth_metadata."""
        # Primary query: Use SQLAlchemy JSON extract expression
        try:
            result = await self.db.execute(
                select(User).where(User.auth_metadata["username"].as_string() == username)
            )
            user = result.scalar_one_or_none()
            if user is not None:
                return user
        except Exception:
            pass

        # Robust cross-dialect fallback (guarantees compatibility across SQLite versions / mock engines)
        result = await self.db.execute(select(User))
        all_users = result.scalars().all()
        for u in all_users:
            if isinstance(u.auth_metadata, dict) and u.auth_metadata.get("username") == username:
                return u
        return None

    async def authenticate_user(self, username: str, plain_password: str) -> Optional[User]:
        """Verifies credentials; returns User if valid, otherwise None."""
        user = await self.get_user_by_username(username)
        if not user:
            return None
        metadata = user.auth_metadata or {}
        password_hash = metadata.get("password_hash")
        if not password_hash or not verify_password(plain_password, password_hash):
            return None
        return user

    async def update_password(self, user_id: uuid.UUID, new_password: str) -> Optional[User]:
        """Updates a user's password with a new bcrypt hash."""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        metadata = dict(user.auth_metadata or {})
        metadata["password_hash"] = get_password_hash(new_password)
        user.auth_metadata = metadata
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def list_users(self, limit: int = 50, offset: int = 0) -> List[User]:
        """Returns paginated list of users."""
        result = await self.db.execute(
            select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)
        )
        return list(result.scalars().all())
