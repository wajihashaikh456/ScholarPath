from sqlalchemy import JSON, Column, Integer, MetaData, String, Table, UniqueConstraint, create_engine, select

from .config import setting
from .engine.models import Profile


database_url = setting("DATABASE_URL", "sqlite:///./scholarpath.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(database_url, pool_pre_ping=True)
metadata = MetaData()
profiles = Table(
    "profiles",
    metadata,
    Column("student_id", String(128), primary_key=True),
    Column("payload", JSON, nullable=False),
    Column("version", Integer, nullable=False, default=1),
)
users = Table(
    "users",
    metadata,
    Column("student_id", String(36), primary_key=True),
    Column("email", String(320), nullable=False),
    Column("password_hash", String(256), nullable=False),
    UniqueConstraint("email", name="uq_users_email"),
)
chat_threads = Table(
    "chat_threads",
    metadata,
    Column("student_id", String(128), primary_key=True),
    Column("thread_id", String(255), primary_key=True),
)
metadata.create_all(engine)


def _student_key(student_id: str) -> str:
    if not student_id or len(student_id) > 128 or any(ord(c) < 32 for c in student_id):
        raise ValueError("Invalid student identifier")
    return student_id


def load_profile(student_id: str) -> Profile:
    key = _student_key(student_id)
    with engine.connect() as connection:
        row = connection.execute(select(profiles.c.payload).where(profiles.c.student_id == key)).first()
    return Profile.model_validate(row[0]) if row else Profile()


def save_profile(student_id: str, profile: Profile) -> None:
    key = _student_key(student_id)
    payload = profile.model_dump(mode="json")
    with engine.begin() as connection:
        exists = connection.execute(select(profiles.c.student_id).where(profiles.c.student_id == key)).first()
        if exists:
            connection.execute(profiles.update().where(profiles.c.student_id == key).values(payload=payload, version=profiles.c.version + 1))
        else:
            connection.execute(profiles.insert().values(student_id=key, payload=payload, version=1))


def delete_profile(student_id: str) -> None:
    with engine.begin() as connection:
        connection.execute(profiles.delete().where(profiles.c.student_id == _student_key(student_id)))


def create_user(student_id: str, email: str, password_hash: str) -> None:
    with engine.begin() as connection:
        connection.execute(users.insert().values(student_id=student_id, email=email, password_hash=password_hash))


def find_user(email: str) -> dict | None:
    with engine.connect() as connection:
        row = connection.execute(select(users).where(users.c.email == email)).mappings().first()
    return dict(row) if row else None


def user_exists(student_id: str) -> bool:
    with engine.connect() as connection:
        return connection.execute(select(users.c.student_id).where(users.c.student_id == student_id)).first() is not None


def register_chat_thread(student_id: str, thread_id: str) -> None:
    with engine.begin() as connection:
        exists = connection.execute(select(chat_threads.c.thread_id).where(chat_threads.c.student_id == student_id, chat_threads.c.thread_id == thread_id)).first()
        if not exists:
            connection.execute(chat_threads.insert().values(student_id=student_id, thread_id=thread_id))


def get_chat_threads(student_id: str) -> list[str]:
    with engine.connect() as connection:
        rows = connection.execute(select(chat_threads.c.thread_id).where(chat_threads.c.student_id == student_id)).all()
    return [row[0] for row in rows]


def delete_chat_threads(student_id: str) -> None:
    with engine.begin() as connection:
        connection.execute(chat_threads.delete().where(chat_threads.c.student_id == student_id))


def delete_user(student_id: str) -> None:
    with engine.begin() as connection:
        connection.execute(users.delete().where(users.c.student_id == _student_key(student_id)))
