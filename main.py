from fastapi import FastAPI, HTTPException, Query, Depends 

from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from schemas import NewsCreate, NewsUpdate, CommentCreate, CommentUpdate, UserCreate, UserPublic, UserUpdate, NewsPublic, CommentPublic

from security import password_hash
from database import get_db
from models import User, News, Comment

import os
from dotenv import load_dotenv 

from datetime import datetime, timezone, timedelta


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL: 
    raise RuntimeError("Переменная DATABASE_URL не задана")

app = FastAPI()

def check_news_rate_limit(db: Session, author_id: int):
    statement = (
    select(News)
    .where(News.author_id == author_id)
    .order_by(News.created_at.desc())
    .limit(1)
    )

    last_news = db.scalars(statement).first()

    if last_news is None:
        return

    now = datetime.now(timezone.utc)

    time_difference = now - last_news.created_at

    if time_difference < timedelta(seconds=60):
        raise HTTPException(
            status_code=429,
            detail="Можно публиковать не чаще одного раза в минуту"
        )


@app.get("/users", response_model=list[UserPublic])
def get_users(db: Session = Depends(get_db)):
    statement = select(User).order_by(User.id)

    users = db.scalars(statement).all()
    
    return users

@app.get("/users/{user_id}", response_model=UserPublic)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Пользователь не найден"
        )
    
    return user
    
@app.get("/news", response_model=list[NewsPublic])
def get_news(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db)
):
        
    offset = (page - 1) * limit

    statement = (
    select(News)
    .order_by(News.id)
    .offset(offset)
    .limit(limit)
    )

    news = db.scalars(statement).all()

    return news

@app.post("/news", status_code=201, response_model=NewsPublic)
def create_news(news_data: NewsCreate, db: Session = Depends(get_db)):
    author = db.get(User, news_data.author_id)

    if author is None:
            raise HTTPException(
            status_code=404,
            detail="Пользователь не найден",
        )    
            
    check_news_rate_limit(db, news_data.author_id)
    
    news = News(
        title=news_data.title,
        content=news_data.content,
        author_id=news_data.author_id
    )
        
    db.add(news)
    db.commit()
    db.refresh(news)

    return news     

@app.put("/news/{news_id}", response_model=NewsPublic) 
def update_news(news_id: int, news_data: NewsUpdate, db: Session = Depends(get_db)):
    updated_news = db.get(News, news_id)

    if updated_news is None:
        raise HTTPException(
            status_code=404,
            detail="Новость не найдена",
        )        
            
    update_data = news_data.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(updated_news, field, value)
        
    db.commit()
   
    return updated_news

@app.delete("/news/{news_id}") 
def delete_news(news_id: int, db: Session = Depends(get_db)):
    deleted_news = db.get(News, news_id)
            
    if deleted_news is None:
        raise HTTPException(
            status_code=404,
            detail="Новость не найдена",
    )    
            
    db.delete(deleted_news)
    db.commit()

    return {"detail": "Новость успешно удалена"}           
    
@app.get("/news/{news_id}", response_model=NewsPublic)
def get_news_by_id(news_id: int, db: Session = Depends(get_db)):
    news = db.get(News, news_id)

    if news is None:
        raise HTTPException(
            status_code=404,
            detail="Новость не найдена",
        )

    return news

@app.get("/news/{news_id}/comments", response_model=list[CommentPublic])
def get_comments(
    news_id: int,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db)
):    
    news = db.get(News, news_id)
    
    if news is None:
        raise HTTPException(
            status_code=404,
            detail="Новость не найдена",
        )

    offset = (page - 1) * limit
    
    statement = (
    select(Comment)
    .where(Comment.news_id == news_id)
    .order_by(Comment.id)
    .offset(offset)
    .limit(limit)
    )
    
    comments = db.scalars(statement).all()

    return comments

@app.get("/comments/{comment_id}", response_model=CommentPublic)
def get_comment(comment_id: int, db: Session = Depends(get_db)):
    comment = db.get(Comment, comment_id)
                
    if comment is None:
        raise HTTPException(
            status_code=404,
            detail="Комментарий не найден",
    )

    return comment

@app.post("/news/{news_id}/comments", status_code=201, response_model=CommentPublic)
def create_comment(news_id: int, comment_data: CommentCreate, db: Session = Depends(get_db)):
    
    news = db.get(News, news_id)

    if news is None:
        raise HTTPException(
        status_code=404,
        detail="Новость не найдена",
    )    
    
    user = db.get(User, comment_data.user_id)
               
    if user is None:
        raise HTTPException(
        status_code=404,
        detail="Пользователь не найден",
    )
        
    comment = Comment(
        news_id=news_id,
        user_id=comment_data.user_id,
        content=comment_data.content
    )
    try:    
        db.add(comment)
        db.commit()
        db.refresh(comment)
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Нарушено ограничение целостности данных"
        )

    return comment

@app.put("/comments/{comment_id}", response_model=CommentPublic) 
def update_comment(comment_id: int, comment_data: CommentUpdate, db: Session = Depends(get_db)):
    updated_comment = db.get(Comment, comment_id)
    
    if updated_comment is None:
        raise HTTPException(
            status_code=404,
            detail="Комментарий не найден",
        )     
        
    update_data = comment_data.model_dump(exclude_unset=True) 
    
    for field, value in update_data.items():
        setattr(updated_comment, field, value)
        
    db.commit()
   
    return updated_comment

@app.delete("/comments/{comment_id}") 
def delete_comment(comment_id: int, db: Session = Depends(get_db)):
    deleted_comment = db.get(Comment, comment_id)
    
    if deleted_comment is None:
        raise HTTPException(
            status_code=404,
            detail="Комментарий не найден",
        )        
        
    db.delete(deleted_comment)
    db.commit()
   
    return {"detail": "Комментарий успешно удален"} 

@app.post("/users", response_model=UserPublic, status_code=201)
def create_user(user_data: UserCreate, db: Session = Depends(get_db)):
    
    hashed_password = password_hash.hash(user_data.password)
    
    user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=hashed_password
    )
    
    try:    
        db.add(user)
        db.commit()
        db.refresh(user)
              
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Пользователь с таким email или username уже существует"
        )     
        
    return user          

@app.put("/users/{user_id}", response_model=UserPublic)
def update_user(user_id: int, user_data: UserUpdate, db: Session = Depends(get_db)):
    updated_user = db.get(User, user_id)
                
    if updated_user is None:
        raise HTTPException(
            status_code=404,
            detail="Пользователь не найден",
    )        
            
    update_data = user_data.model_dump(exclude_unset=True) 
    
    if "password" in update_data:
        update_data["password_hash"] = password_hash.hash(update_data["password"])
        del update_data["password"]
    
    for field, value in update_data.items():
        setattr(updated_user, field, value)
        
    try:
        db.commit()
        db.refresh(updated_user)
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Такой email или username уже существует"
        )
   
    return updated_user

@app.delete("/users/{user_id}") 
def delete_user(user_id: int, db: Session = Depends(get_db)):
    deleted_user = db.get(User, user_id)
                
    if deleted_user is None:
        raise HTTPException(
            status_code=404,
            detail="Пользователь не найден",
        )        
        
    try:
        db.delete(deleted_user)
        db.commit()  
              
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Нельзя удалить пользователя: существуют связанные записи"
        )
    
    return {"detail": "Пользователь успешно удален"}