from datetime import timezone

from fastapi import HTTPException

from dao.app_user import (
    AppUserDAO,
    AppUserSignup,
    AppUserLogin,
    AppUserPublic,
)


class AppUserHandler:

    def _normalize_created_at(self, user):
        if user.created_at is not None:
            user.created_at = user.created_at.replace(tzinfo=timezone.utc)
        return user

    def signup(self, signup: AppUserSignup):
        username = signup.username.strip().lower()
        password = signup.password

        if not username:
            raise HTTPException(status_code=400, detail="Username cannot be empty")

        if not password:
            raise HTTPException(status_code=400, detail="Password cannot be empty")

        dao = AppUserDAO()

        if dao.get_by_username(username) is not None:
            raise HTTPException(status_code=409, detail="Username already exists")

        result = dao.create_user(username, password)
        return self._normalize_created_at(result)

    def login(self, login: AppUserLogin):
        username = login.username.strip().lower()
        password = login.password

        if not username:
            raise HTTPException(status_code=400, detail="Username cannot be empty")

        if not password:
            raise HTTPException(status_code=400, detail="Password cannot be empty")

        dao = AppUserDAO()
        user = dao.get_by_username(username)

        if user is None:
            raise HTTPException(status_code=401, detail="Invalid username or password")

        if user.password != password:
            raise HTTPException(status_code=401, detail="Invalid username or password")

        public_user = AppUserPublic(
            user_id=user.user_id,
            username=user.username,
            created_at=user.created_at,
        )
        return self._normalize_created_at(public_user)
