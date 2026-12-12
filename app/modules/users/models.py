import uuid
from app.db.base import Base,TimestampMixin
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy import String,Boolean
class User(Base,TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(length=255),unique=True,index=True)
    hashed_password: Mapped[str] = mapped_column(String(length=255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True,server_default="true")
   