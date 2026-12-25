from datetime import datetime

from sqlalchemy import String, DateTime, Text, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(
        primary_key=True
        )
    
    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )
    
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )
    
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    
    created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now()
    )
    
    news: Mapped[list["News"]] = relationship(
    back_populates="author"
    )

    comments: Mapped[list["Comment"]] = relationship(
    back_populates="user"
    )
    
class News(Base):
    __tablename__ = "news"
    
    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    
    author_id: Mapped[int] = mapped_column(
    ForeignKey("users.id"),
    nullable=False
    )
    
    author: Mapped["User"] = relationship(
    back_populates="news"
    )
    
    comments: Mapped[list["Comment"]] = relationship(
    back_populates="news",
    passive_deletes=True
    )

    created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now()
    )
    
class Comment(Base):
    __tablename__ = "comments"
    
    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    news_id: Mapped[int] = mapped_column(
        ForeignKey("news.id", ondelete="CASCADE"),
        nullable=False
    )
    
    news: Mapped["News"] = relationship(
        back_populates="comments"
        )
    
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )
    
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now()
    )
    
    user: Mapped["News"] = relationship(
        back_populates="comments"
    )    
    
    user: Mapped["User"] = relationship(
        back_populates="comments"
    )    