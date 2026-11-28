from typing import Optional
from datetime import datetime

from pydantic import BaseModel, ConfigDict
from psycopg2.extras import DictCursor

from config.pool import pool


class AppUser(BaseModel):
    user_id: Optional[int] = None
    username: str
    password: str
    created_at: datetime


class AppUserPublic(BaseModel):
    user_id: int
    username: str
    created_at: datetime


class AppUserSignup(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str
    password: str


class AppUserLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str
    password: str


class AppUserDAO:

    def get_by_username(self, username: str) -> Optional[AppUser]:
        conn = pool.getconn()

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)
            cursor.execute(
                """
                select user_id,
                       username,
                       password,
                       created_at
                from app_user
                where lower(username) = lower(%s)
                """,
                (username,),
            )

            row = cursor.fetchone()
            cursor.close()

            if row is None:
                return None

            return AppUser(**row)

        finally:
            pool.putconn(conn)

    def create_user(self, username: str, password: str) -> AppUserPublic:
        conn = pool.getconn()

        try:
            cursor = conn.cursor(cursor_factory=DictCursor)
            cursor.execute(
                """
                insert into app_user (
                    username,
                    password,
                    created_at
                )
                values (
                    %s,
                    %s,
                    current_timestamp
                )
                returning user_id,
                          username,
                          created_at
                """,
                (username, password),
            )

            row = cursor.fetchone()
            conn.commit()
            cursor.close()

            return AppUserPublic(**row)

        except Exception:
            conn.rollback()
            raise

        finally:
            pool.putconn(conn)
