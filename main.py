
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from typing import Annotated, Literal
import models
from database import engine, SessionLocal
from models import Movies, MovieCreate, MovieUpdate

app = FastAPI()

models.Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


def movie_to_dict(movie: Movies):
    return {
        'movie_id': movie.movie_id,
        'title': movie.title,
        'director': movie.director,
        'genre': movie.genre,
        'duration': movie.duration,
        'rating': movie.rating,
    }


@app.get('/movies')
def read_movies(db: db_dependency):
    movies = db.query(Movies).all()
    return [movie_to_dict(movie) for movie in movies]


@app.get('/movies/sort')
def sort_movies(
    db: db_dependency,
    sort_by: Literal['duration', 'rating'] = 'rating',
    order: Literal['asc', 'desc'] = 'desc',
):
    column = getattr(Movies, sort_by)
    column = column.asc() if order == 'asc' else column.desc()
    movies = db.query(Movies).order_by(column).all()
    return [movie_to_dict(movie) for movie in movies]


@app.get('/movies/{movie_id}')
def read_movie(db: db_dependency, movie_id: int):
    movie = db.query(Movies).filter(Movies.movie_id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail='Movie not found')
    return movie_to_dict(movie)



@app.post('/create_movies')
def create_movie(db: db_dependency, new_movie: MovieCreate):
    existing_movie = db.query(Movies).filter(Movies.movie_id == new_movie.movie_id).first()
    if existing_movie is not None:
        raise HTTPException(status_code=400, detail='Movie with this movie id already exists')

    movie_model = Movies(**new_movie.model_dump())
    db.add(movie_model)
    db.commit()
    db.refresh(movie_model)

    return JSONResponse(status_code=201, content=movie_to_dict(movie_model))



@app.put('/movies/{movie_id}')
def update_movie(db: db_dependency, movie_id: int, update_movie: MovieUpdate):
    movie = db.query(Movies).filter(Movies.movie_id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail='Movie not found')

    update_data = update_movie.model_dump()
    for key, value in update_data.items():
        setattr(movie, key, value)

    db.commit()
    db.refresh(movie)

    return JSONResponse(status_code=200, content=movie_to_dict(movie))



@app.delete('/movies/{movie_id}')
def delete_movie(db: db_dependency, movie_id: int):
    movie = db.query(Movies).filter(Movies.movie_id == movie_id).first()
    if movie is None:
        raise HTTPException(status_code=404, detail='Movie not found')

    db.query(Movies).filter(Movies.movie_id == movie_id).delete()
    db.commit()

    return JSONResponse(status_code=200, content={'message': 'Movie deleted successfully'})
