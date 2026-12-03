from sqlalchemy import ARRAY, Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship
from src.database import Base


# Смежная таблица для реализации подписок (Many-to-Many)
followers_table = Table(
    "followers",
    Base.metadata,
    Column("follower_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("following_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)

# Смежная таблица для реализации лайков (Many-to-Many)
likes_table = Table(
    "likes",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("tweet_id", Integer, ForeignKey("tweets.id", ondelete="CASCADE"), primary_key=True),
)


class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    api_key = Column(String(100), unique=True, nullable=False, index=True)

    following = relationship(
        "UserModel",
        secondary=followers_table,
        primaryjoin=(id == followers_table.c.follower_id),
        secondaryjoin=(id == followers_table.c.following_id),
        backref="followers"
    )


class TweetModel(Base):
    __tablename__ = "tweets"

    id = Column(Integer, primary_key=True, index=True)
    tweet_data = Column(String(280), nullable=False)
    
    tweet_media_ids = Column(ARRAY(Integer), nullable=True)
    
    author_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    author = relationship("UserModel")
    
    # Связь для получения пользователей, лайкнувших твит
    likes = relationship("UserModel", secondary=likes_table, backref="liked_tweets")
