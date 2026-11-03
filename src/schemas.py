from typing import List, Optional
from pydantic import BaseModel, Field

# Схемы для создания твитов
class TweetCreate(BaseModel):
    tweet_data: str = Field(..., min_length=1, max_length=280)
    tweet_media_ids: Optional[List[int]] = Field(default=None)

class TweetResponse(BaseModel):
    result: bool = True
    tweet_id: int

# Схемы для получения профилей
class ProfileUserShort(BaseModel):
    id: int
    name: str

class ProfileData(BaseModel):
    id: int
    name: str
    followers: List[ProfileUserShort]
    following: List[ProfileUserShort]

class ProfileResponse(BaseModel):
    result: bool = True
    user: ProfileData
