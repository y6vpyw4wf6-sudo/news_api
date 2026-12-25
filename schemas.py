from pydantic import BaseModel, Field, EmailStr, ConfigDict, AliasPath
from datetime import datetime


class NewsCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    author_id: int
    
class NewsUpdate(BaseModel):
    title: str
    content: str
    
class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    user_id: int
    
class CommentUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    
class UserPublic(BaseModel):
    id: int
    username: str
    email: EmailStr
    created_at: datetime
    
class UserUpdate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    
class NewsPublic(BaseModel):
    id: int
    title: str
    content: str
    author_id: int
    author_name: str = Field(
        validation_alias=AliasPath("author", "username")
    )
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class CommentPublic(BaseModel):
    id: int
    news_id: int
    user_id: int
    content: str
    author_name: str = Field(
        validation_alias=AliasPath("user", "username")
    )
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
    
    
# news
# id: int
# content: text 
# comment_ids: int[]

# comments
# id: int
# content: text