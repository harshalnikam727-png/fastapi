from fastapi import Depends,FastAPI,status,HTTPException,Query
from pydantic import BaseModel,Field
from sqlalchemy import String,create_engine,select,ForeignKey,func,Select
from sqlalchemy.orm import DeclarativeBase,Mapped,Session,mapped_column,sessionmaker,relationship
app=FastAPI()

engine=create_engine("sqlite:///./app.db",connect_args={"check_same_thread":False})
SessionLocal=sessionmaker(bind=engine,autoflush=False,autocommit=False)
def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()
class Base(DeclarativeBase):
    pass


#problem 1 persistent expense tracker table
class Expense(Base):
    __tablename__="expenses"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(100))
    category:Mapped[str]=mapped_column(String(50))
    amount:Mapped[float]
class ExpenseIn(BaseModel):
    title:str=Field(min_length=2,max_length=100)
    category:str=Field(min_length=2,max_length=50)
    amount:float=Field(gt=0)
class ExpenseOut(BaseModel):
    id:int
    title:str
    category:str
    amount:float

    model_config={"from_attributes":True}
@app.post("/expenses",response_model=ExpenseOut,status_code=status.HTTP_201_CREATED)
def create_expense(expense:ExpenseIn,db:Session=Depends(get_db)):
    new_expense=Expense(**expense.model_dump())
    db.add(new_expense)
    db.commit()
    db.refresh(new_expense)
    return new_expense
@app.get("/expenses",response_model=list[ExpenseOut])
def get_expenses(db:Session=Depends(get_db)):
    expenses=db.scalars(select(Expense)).all()
    return expenses


#problem 2 persistent book library
class Book(Base):
    __tablename__="books"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(100))
    author:Mapped[str]=mapped_column(String(50))
    pages:Mapped[int]
class BookIn(BaseModel):
    title:str=Field(min_length=2)
    author:str=Field(min_length=2)
    pages:int=Field(gt=0)
class BookOut(BaseModel):
    id:int
    title:str
    author:str
    pages:int
    model_config={"from_attributes":True}
@app.post("/books",response_model=BookOut,status_code=status.HTTP_201_CREATED)
def add_book(book:BookIn,db:Session=Depends(get_db)):
    new_book=Book(**book.model_dump())
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return new_book
@app.get("/books",response_model=list[BookOut])
def get_books(db:Session=Depends(get_db)):
    books=db.scalars(select(Book)).all()
    return books


#problem 3 persistent study tasks
class Task(Base):
    __tablename__="Task"
    id:Mapped[int]=mapped_column(primary_key=True)
    task_name:Mapped[str]=mapped_column(String(100))
    subject:Mapped[str]=mapped_column(String(100))
    is_done:Mapped[bool]
class TaskIn(BaseModel):
    task_name:str=Field(min_length=2)
    subject:str=Field(min_length=2)
    is_done:bool=Field(default=False)
class TaskOut(BaseModel):
    id:int
    task_name:str=Field(min_length=2)
    subject:str=Field(min_length=2)
    is_done:bool=Field(default=False)
    model_config={"from_attributes":True}
@app.post("/tasks",response_model=TaskOut,status_code=status.HTTP_201_CREATED)
def add_task(task:TaskIn,db:Session=Depends(get_db)):
    new_task=Task(**task.model_dump())
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task
@app.get("/tasks",response_model=list[TaskOut])
def get_task(db:Session=Depends(get_db)):
    tasks=db.scalars(select(Task)).all()
    return tasks
@app.delete("/tasks/{task_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id:int,db:Session=Depends(get_db)):
    task=db.get(Task,task_id)
    if not task:
        raise HTTPException(status_code=404,detail="task not found")
    db.delete(task)
    db.commit()
    return


#problem 4 persistent task updater & single row lookup
@app.put("/tasks/{task_id}",response_model=TaskOut)
def change_task(task_id:int,updated:TaskIn,db:Session=Depends(get_db)):
    task=db.get(Task,task_id)
    if not task:
        raise HTTPException(status_code=404,detail="no task found")
    task.task_name=updated.task_name
    task.subject=updated.subject
    task.is_done=updated.is_done
    db.commit()
    db.refresh(task)
    return task
@app.get("/task/{task_id}",response_model=TaskOut)
def show_task(task_id:int,db:Session=Depends(get_db)):
    task=db.get(Task,task_id)
    if not task:
        raise HTTPException(status_code=404,detail="no task found")
    return task


#problem 5 users & linked Expenses 
class User(Base):
    __tablename__="users"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100))
    email:Mapped[str]=mapped_column(String(50),unique=True)
    expenses: Mapped[list["UserExpense"]] = relationship(back_populates="owner")
class UserExpense(Base):
    __tablename__="user_expenses"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(100))
    amount:Mapped[float]
    owner_id:Mapped[int]=mapped_column(ForeignKey("users.id"))
    owner:Mapped["User"]=relationship(back_populates="expenses")
Base.metadata.create_all(bind=engine)
class UserIn(BaseModel):
    name:str=Field(min_length=2)
    email:str=Field(min_length=2)
class UserExpenseIn(BaseModel):
    title:str=Field(min_length=2)
    amount:float=Field(gt=0)
class UserExpenseOut(BaseModel):
    id:int
    title:str
    amount:float
    owner_id:int
    model_config={"from_attributes":True}
class UserwithExpenseOut(BaseModel):
    id:int
    name:str
    email:str
    expenses:list[UserExpenseOut]=[]
    model_config={"from_attributes":True}
@app.post("/users",response_model=UserwithExpenseOut,status_code=status.HTTP_201_CREATED)
def create_user(user:UserIn,db:Session=Depends(get_db)):
    new_user=User(**user.model_dump())
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user
@app.post("/users/{user_id}/expenses",response_model=UserExpenseOut,status_code=status.HTTP_201_CREATED)
def add_user_expenses(user_id:int,expense:UserExpenseIn,db:Session=Depends(get_db)):
    user=db.get(User,user_id)
    if not user:
        raise HTTPException(status_code=404,detail="user id not found")
    new_expense=UserExpense(**expense.model_dump(),owner_id=user_id)
    db.add(new_expense)
    db.commit()
    db.refresh(new_expense)
    return new_expense
@app.get("/users/{user_id}",response_model=UserwithExpenseOut)
def get_user(user_id:int,db:Session=Depends(get_db)):
    user=db.get(User,user_id)
    if not user:
        raise HTTPException(status_code=404,detail="user id not found")
    return user


#problem 6 persistant workout log
class Workout(Base):
    __tablename__="workout"
    id:Mapped[int]=mapped_column(primary_key=True)
    exercise_name:Mapped[str]=mapped_column(String(100))
    sets:Mapped[int]=mapped_column()
    reps:Mapped[int]=mapped_column()
    is_completed:Mapped[bool]
Base.metadata.create_all(bind=engine)
class WorkoutIn(BaseModel):
    exercise_name:str=Field(min_length=2)
    sets:int=Field(gt=0)
    reps:int=Field(gt=0)
    is_completed:bool=Field(default=False)
class WorkoutOut(BaseModel):
    id:int
    exercise_name:str=Field(min_length=2)
    sets:int=Field(gt=0)
    reps:int=Field(gt=0)
    is_completed:bool=Field(default=False)
    model_config={"from_attributes":True}
@app.post("/workouts",response_model=WorkoutOut,status_code=status.HTTP_201_CREATED)
def add_workout(work:WorkoutIn,db:Session=Depends(get_db)):
    new_workout=Workout(**work.model_dump())
    db.add(new_workout)
    db.commit()
    db.refresh(new_workout)
    return new_workout
@app.get("/workouts",response_model=list[WorkoutOut])
def get_workout(db:Session=Depends(get_db)):
    works=db.scalars(select(Workout)).all()
    return works
@app.get("/workouts/{workout_id}",response_model=WorkoutOut)
def get_workout_id(workout_id:int,db:Session=Depends(get_db)):
    work=db.get(Workout,workout_id)
    if not work:
        raise HTTPException(status_code=404,detail="id not found")
    return work
@app.delete("/workouts/{workout_id}",status_code=status.HTTP_204_NO_CONTENT)
def del_workout(workout_id:int,db:Session=Depends(get_db)):
    work=db.get(Workout,workout_id)
    if not work:
        raise HTTPException(status_code=404,detail="id not found")
    db.delete(work)
    db.commit()
    return
@app.put("/workouts/{workout_id}",response_model=WorkoutOut)
def update_workout(workout_id:int,updated:WorkoutIn,db:Session=Depends(get_db)):
    work=db.get(Workout,workout_id)
    if not work:
        raise HTTPException(status_code=404,detail="id not found")
    work.exercise_name=updated.exercise_name
    work.sets=updated.sets
    work.reps=updated.reps
    work.is_completed=updated.is_completed
    db.commit()
    db.refresh(work)
    return work


#problem 7 persistent movie catalog with private internal fields
class Movie(Base):
    __tablename__="movies"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(100))
    director:Mapped[str]=mapped_column(String(50))
    rating:Mapped[float]=mapped_column()
    admin_note:Mapped[str]=mapped_column(String(200))
Base.metadata.create_all(bind=engine)
class MovieIn(BaseModel):
    title:str=Field(min_length=2)
    director:str=Field(min_length=2)
    rating:float=Field(gt=0)
    admin_note:str=Field(min_length=2,default=None)
class MovieOut(BaseModel):
    id:int
    title:str
    director:str
    rating:float
    model_config={"from_attributes":True}
@app.post("/movies",response_model=MovieOut,status_code=status.HTTP_201_CREATED)
def add_movies(movie:MovieIn,db:Session=Depends(get_db)):
    new_movie=Movie(**movie.model_dump())
    db.add(new_movie)
    db.commit()
    db.refresh(new_movie)
    return new_movie
@app.get("/movies",response_model=list[MovieOut])
def get_movies(db:Session=Depends(get_db)):
    movie=db.scalars(select(Movie)).all()
    return movie
@app.get("/movies/{movie_id}",response_model=MovieOut)
def get_movie_id(movie_id:int,db:Session=Depends(get_db)):
    movie=db.get(Movie,movie_id)
    if not movie:
        raise HTTPException(status_code=404,detail="id not found")
    return movie
@app.put("/movies/{movie_id}",response_model=MovieOut)
def update_movie(movie_id:int,updated:MovieIn,db:Session=Depends(get_db)):
    movie=db.get(Movie,movie_id)
    if not movie:
        raise HTTPException(status_code=404,detail="id not found")
    movie.title=updated.title
    movie.director=updated.director
    movie.rating=updated.rating
    movie.admin_note=updated.admin_note
    db.commit()
    db.refresh(movie)
    return movie
@app.delete("/movies/{movie_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_movie(movie_id:int,db:Session=Depends(get_db)):
    movie=db.get(Movie,movie_id)
    if not movie:
        raise HTTPException(status_code=404,detail="id not found")
    db.delete(movie)
    db.commit()
    return


#problem 8 Author & Books Catalog 
class Author(Base):
    __tablename__="Author"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(50))
    country:Mapped[str]=mapped_column(String(50))
    books:Mapped[list["AuthorBook"]]=relationship(back_populates="author")
class AuthorBook(Base):
    __tablename__="author_book"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(50))
    pages:Mapped[int]=mapped_column()
    author_id:Mapped[int]=mapped_column(ForeignKey("Author.id"))
    author:Mapped["Author"]=relationship(back_populates="books")
Base.metadata.create_all(bind=engine)
class AuthorIn(BaseModel):
    name:str=Field(min_length=2)
    country:str=Field(min_length=2)
class AuthorBookIn(BaseModel):
    title:str=Field(min_length=2)
    pages:int=Field(ge=0)
class AuthorBookOut(BaseModel):
    id:int
    title:str
    pages:int
    author_id:int 
    model_config={"from_attributes":True}
class AuthorWithBookOut(BaseModel):
    id:int
    name:str
    country:str
    books:list[AuthorBookOut]=[]
    model_config={"from_attributes":True}
@app.post("/authors",response_model=AuthorWithBookOut,status_code=status.HTTP_201_CREATED)
def add_author(author:AuthorIn,db:Session=Depends(get_db)):
    new_author=Author(**author.model_dump())
    db.add(new_author)
    db.commit()
    db.refresh(new_author)
    return new_author
@app.post("/author/{author_id}",response_model=AuthorBookOut,status_code=status.HTTP_201_CREATED)
def add_book(author_id:int,Book:AuthorBookIn,db:Session=Depends(get_db)):
    author=db.get(Author,author_id)
    if not author:
        raise HTTPException(status_code=404,detail="id not found")
    new_book=AuthorBook(**Book.model_dump(),author_id=author_id)
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return new_book
@app.get("/author/{author_id}",response_model=AuthorWithBookOut)
def get_book(author_id:int,db:Session=Depends(get_db)):
    author=db.get(Author,author_id)
    if not author:
        raise HTTPException(status_code=404,detail="id not found")
    return author


#problem 9 department & employees directory
class Department(Base):
    __tablename__="department"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100))
    floor:Mapped[int]=mapped_column()
    employees:Mapped[list["Employees"]]=relationship(back_populates="department")
class Employees(Base):
    __tablename__="employee"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100))
    role:Mapped[str]=mapped_column(String(100))
    salary:Mapped[float]=mapped_column()
    department_id:Mapped[int]=mapped_column(ForeignKey("department.id"))
    department:Mapped["Department"]=relationship(back_populates="employees")
Base.metadata.create_all(bind=engine)
class DepartmentIn(BaseModel):
    name:str=Field(min_length=2)
    floor:int=Field(ge=0) 
class EmployeeIn(BaseModel):
    name:str=Field(min_length=2)
    role:str=Field(min_length=2)
    salary:float=Field(ge=0)
class EmployeeOut(BaseModel):
    id:int
    name:str
    role:str
    salary:float
    department_id:int
    model_config={"from_attributes":True}
class EmployeeWithDepartmentOut(BaseModel):
    id:int
    name:str
    floor:int
    employees:list[EmployeeOut]=[]
    model_config={"from_attributes":True}
@app.post("/department",response_model=EmployeeWithDepartmentOut,status_code=status.HTTP_201_CREATED)
def create_department(department:DepartmentIn,db:Session=Depends(get_db)):
    new_department=Department(**department.model_dump())
    db.add(new_department)
    db.commit()
    db.refresh(new_department)
    return new_department
@app.post("/employee/{department_id}",response_model=EmployeeOut,status_code=status.HTTP_201_CREATED)
def add_employee(department_id:int,employee:EmployeeIn,db:Session=Depends(get_db)):
    department=db.get(Department,department_id)
    if not department:
        raise HTTPException(status_code=404,detail="id not found")
    new_employee=Employees(**employee.model_dump(),department_id=department_id)
    db.add(new_employee)
    db.commit()
    db.refresh(new_employee)
    return new_employee
@app.get("/department/{department_id}",response_model=EmployeeWithDepartmentOut)
def get_department(department_id:int,db:Session=Depends(get_db)):
    depart=db.get(Department,department_id)
    if not depart:
        raise HTTPException(status_code=404,detail="id not found")
    return depart


#problem 10 course & lessons platform
class Course(Base):
    __tablename__="course"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(100))
    instructor:Mapped[str]=mapped_column(String(100))
    lessons:Mapped[list["Lesson"]]=relationship(back_populates="course")
class Lesson(Base):
    __tablename__="lesson"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(100))
    duration_min:Mapped[float]=mapped_column()
    course_id:Mapped[int]=mapped_column(ForeignKey("course.id"))
    course:Mapped["Course"]=relationship(back_populates="lessons")
Base.metadata.create_all(bind=engine)
class CourseIn(BaseModel):
    title:str=Field(min_length=2)
    instructor:str=Field(min_length=2)
class LessonIn(BaseModel):
    title:str=Field(min_length=2)
    duration_min:float=Field(ge=0)
class CourseOut(BaseModel):
    id:int
    title:str
    instructor:str
    model_config={"from_attributes":True}
class LessonOut(BaseModel):
    id:int
    title:str
    duration_min:float
    course_id:int
    model_config={"from_attributes":True}
class LessonWithCourseOut(BaseModel):
    id:int
    title:str
    instructor:str
    lessons:list[LessonOut]=[]
    model_config={"from_attributes":True}
@app.post("/courses",response_model=CourseOut,status_code=status.HTTP_201_CREATED)
def create_courses(course:CourseIn,db:Session=Depends(get_db)):
    new_course=Course(**course.model_dump())
    db.add(new_course)
    db.commit()
    db.refresh(new_course)
    return new_course
@app.post("/lesson/{course_id}",response_model=LessonOut,status_code=status.HTTP_201_CREATED)
def add_lesson(course_id:int,lesson:LessonIn,db:Session=Depends(get_db)):
    course=db.get(Course,course_id)
    if not course:
        raise HTTPException(status_code=404,detail="id not found")
    new_lesson=Lesson(**lesson.model_dump(),course_id=course_id)
    db.add(new_lesson)
    db.commit()
    db.refresh(new_lesson)
    return new_lesson
@app.get("/courses/{course_id}",response_model=LessonWithCourseOut)
def get_course(course_id:int,db:Session=Depends(get_db)):
    lesson=db.get(Course,course_id)
    if not lesson:
        raise HTTPException(status_code=404,detail="id not found")
    return lesson
@app.get("/courses/{course_id}/stats")
def stats_course(course_id:int,db:Session=Depends(get_db)):
    course=db.get(Course,course_id)
    if not course:
        raise HTTPException(status_code=404,detail="id not found")
    lesson_count=len(course.lessons)
    total_minutes=sum(l.duration_min for l in course.lessons)
    longest_lesson_minutes=max((l.duration_min for l in course.lessons) ,default=0)
    return {
        "course title":course.title,
        "lesson_count":lesson_count,
        "total minutes":total_minutes,
        "longest lesson minutes":longest_lesson_minutes
    }


#problem 11 (final boss) playlists & songs streaming API
class Playlist(Base):
    __tablename__="playlist"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100))
    creator:Mapped[str]=mapped_column(String(100))
    songs:Mapped[list["Songs"]]=relationship(back_populates="playlist")
class Songs(Base):
    __tablename__="songs"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(100))
    artist:Mapped[str]=mapped_column(String(100))
    duration_sec:Mapped[int]=mapped_column()
    playlist_id:Mapped[int]=mapped_column(ForeignKey("playlist.id"))
    playlist:Mapped[list["Playlist"]]=relationship(back_populates="songs")
Base.metadata.create_all(bind=engine)
class PlaylistIn(BaseModel):
    name:str=Field(min_length=2)
    creator:str=Field(min_length=2)
class SongsIn(BaseModel):
    title:str=Field(min_length=2)
    artist:str=Field(min_length=2)
    duration_sec:int=Field(ge=0)
class PlaylistOut(BaseModel):
    id:int
    name:str
    creator:str
    model_config={"from_attributes":True}
class SongsOut(BaseModel):
    id:int
    title:str
    artist:str
    duration_sec:int
    playlist_id:int
    model_config={"from_attributes":True}
class PlaylistWithSongsOut(BaseModel):
    id:int
    name:str
    creator:str
    songs:list["SongsOut"]=[]
    model_config={"from_attributes":True}
@app.post("/playlist",response_model=PlaylistOut,status_code=status.HTTP_201_CREATED)
def create_playlist(play:PlaylistIn,db:Session=Depends(get_db)):
    new_playlist=Playlist(**play.model_dump())
    db.add(new_playlist)
    db.commit()
    db.refresh(new_playlist)
    return new_playlist
@app.post("/songs/{playlist_id}",response_model=SongsOut,status_code=status.HTTP_201_CREATED)
def add_songs(playlist_id:int,song:SongsIn,db:Session=Depends(get_db)):
    play=db.get(Playlist,playlist_id)
    if not play:
        raise HTTPException(status_code=404,detail="id not found")
    new_song=Songs(**song.model_dump(),playlist_id=playlist_id)
    db.add(new_song)
    db.commit()
    db.refresh(new_song)
    return new_song
@app.get("/playlist",response_model=list[PlaylistWithSongsOut])
def get_all_playlist(db:Session=Depends(get_db)):
    playlist=db.scalars(select(Playlist)).all()
    return playlist
@app.get("/playlist/{playlist_id}",response_model=PlaylistWithSongsOut)
def get_playlist(playlist_id:int,db:Session=Depends(get_db)):
    playlist=db.get(Playlist,playlist_id)
    if not playlist:
        raise HTTPException(status_code=404,detail="id not found")
    return playlist
@app.put("/songs/{song_id}",response_model=SongsOut)
def update_song(song_id:int,updated:SongsIn,db:Session=Depends(get_db)):
    song=db.get(Songs,song_id)
    if not song:
        raise HTTPException(status_code=404,detail="id not found")
    song.title=updated.title
    song.artist=updated.artist
    song.duration_sec=updated.duration_sec
    db.commit()
    db.refresh(song)
    return song
@app.delete("/songs/{song_id}",status_code=status.HTTP_204_NO_CONTENT)
def del_songs(song_id:int,db:Session=Depends(get_db)):
    song=db.get(Songs,song_id)
    if not song:
        raise HTTPException(status_code=404,detail="id not found")
    db.delete(song)
    db.commit()
    return
@app.get("/playlist/{playlist_id}/stats")
def stats_playlist(playlist_id:int,db:Session=Depends(get_db)):
    play=db.get(Playlist,playlist_id)
    if not play:
        raise HTTPException(status_code=404,detail="id not found")
    playlist_name=play.name
    song_count=len(play.songs)
    total_duration_seconds=sum(p.duration_sec for p in play.songs)
    average_duration_seconds=total_duration_seconds/song_count
    return {
        "playlist name":playlist_name,
        "total songs":song_count,
        "total duration":total_duration_seconds,
        "average duration":average_duration_seconds
    }


#problem 12 searchable & sortable employees directory
#continued from table Employees and EmployeeOut
@app.get("/employees/search",response_model=list[EmployeeOut])
def get_employees(q:str|None=None,role:str|None=None,min_salary:float|None=None,
department_id:int|None=None,sort_by_salary_desc:bool=False,
skip:int=Query(default=0,ge=0),limit:int=Query(default=10,ge=1,le=50),db:Session=Depends(get_db)):
    stmt=select(Employees)
    if q:
        stmt=stmt.where(Employees.name.ilike(f"%{q}%"))
    if role:
        stmt=stmt.where(Employees.role==role)
    if min_salary is not None:
        stmt=stmt.where(Employees.salary>=min_salary)
    if department_id is not None:
        stmt=stmt.where(Employees.department_id==department_id)
    if sort_by_salary_desc:
        stmt=stmt.order_by(Employees.salary.desc())
    stmt=stmt.offset(skip).limit(limit)
    return db.scalars(stmt).all()
@app.get("/employees/top",response_model=list[EmployeeOut])
def get_employees_top(limit:int=Query(default=3,ge=1,le=20),db:Session=Depends(get_db)):
    stmt=select(Employees).order_by(Employees.salary.desc()).limit(limit)
    return db.scalars(stmt).all()


#problem 13 job board search & filter API
class Jobs(Base):
    __tablename__="jobs"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(100))
    company:Mapped[str]=mapped_column(String(100))
    location:Mapped[str]=mapped_column(String(100))
    salary_lpa:Mapped[float]=mapped_column()
    is_remote:Mapped[bool]=mapped_column(default=False)
Base.metadata.create_all(bind=engine)
class JobsIn(BaseModel):
    title:str
    company:str
    location:str
    salary_lpa:float
    is_remote:bool
class JobsOut(BaseModel):
    id:int
    title:str
    company:str
    location:str
    salary_lpa:float
    is_remote:bool
    model_config={"from_attributes":True}
@app.post("/jobs",response_model=JobsOut,status_code=status.HTTP_201_CREATED)
def add_jobs(job:JobsIn,db:Session=Depends(get_db)):
    new_job=Jobs(**job.model_dump())
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return new_job
@app.get("/jobs/search",response_model=list[JobsOut])
def get_jobs_filter(title:str|None=None,location:str|None=None,is_remote:bool|None=None,
    min_salary:float|None=None,sort_by_salary_desc:bool=Query(default=False),
    skip:int=Query(default=0,ge=0,le=50),limit:int=Query(default=10,ge=1,le=50),db:Session=Depends(get_db)):
    stmt=select(Jobs)
    if title:
        stmt=stmt.where(Jobs.title.ilike(f"%{title}%"))
    if location:
        stmt=stmt.where(Jobs.location.ilike(f"%{location}%"))
    if is_remote is not None:
        stmt=stmt.where(Jobs.is_remote==True)
    if min_salary is not None:
        stmt=stmt.where(Jobs.salary_lpa>=min_salary)
    if sort_by_salary_desc:
        stmt=stmt.order_by(Jobs.salary_lpa.desc())
    stmt=stmt.offset(skip).limit(limit)
    return db.scalars(stmt).all()


#problem 14 online store sales & category analytics
class Category(Base):
    __tablename__="category"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(unique=True)
    products:Mapped[list["Product"]]=relationship(back_populates="category")
class Product(Base):
    __tablename__="product"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(100))
    price:Mapped[float]=mapped_column()
    units_sold:Mapped[int]=mapped_column()
    category_id:Mapped[int]=mapped_column(ForeignKey("category.id"))
    category:Mapped[list["Category"]]=relationship(back_populates="products")
Base.metadata.create_all(bind=engine)
class CategoryIn(BaseModel):
    name:str=Field(min_length=2)
class ProductIn(BaseModel):
    name:str=Field(min_length=2)
    price:float=Field(ge=0)
    units_sold:int=Field(ge=0)
class CategoryOut(BaseModel):
    id:int
    name:str
    model_config={"from_attributes":True}
class ProductOut(BaseModel):
    id:int
    name:str
    price:float
    units_sold:int
    category_id:int
    model_config={"from_attributes":True}
class CategoryWithProductOut(BaseModel):
    id:int
    name:str
    products:list[ProductOut]=[]
    model_config={"from_attributes":True}
@app.post("/store/categories",response_model=CategoryOut,status_code=status.HTTP_201_CREATED)
def add_category(cat:CategoryIn,db:Session=Depends(get_db)):
    new_category=Category(**cat.model_dump())
    db.add(new_category)
    db.commit()
    db.refresh(new_category)
    return new_category
@app.post("/store/category/{category_id}",response_model=ProductOut,status_code=status.HTTP_201_CREATED)
def add_product(category_id:int,prod:ProductIn,db:Session=Depends(get_db)):
    cat=db.get(Category,category_id)
    if not cat:
        raise HTTPException (status_code=404,detail="id not found")
    new_product=Product(**prod.model_dump(),category_id=category_id)
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product
@app.get("/store/products/search",response_model=list[ProductOut])
def get_product_filter(name:str|None=None,min_price:int|None=None,category_id:int|None=None,
    sort_by_units_desc:bool=Query(default=False),skip:int=Query(default=0,ge=0),limit:int=Query(default=10,ge=1),db:Session=Depends(get_db)):
    stmt=select(Product)
    if name:
        stmt=stmt.where(Product.name.ilike(f"%{name}%"))
    if min_price is not None:
        stmt=stmt.where(Product.price>=min_price)
    if category_id:
        stmt=stmt.where(Product.category_id==category_id)
    if sort_by_units_desc:
        stmt=stmt.order_by(Product.units_sold.desc())
    stmt=stmt.offset(skip).limit(limit)
    return db.scalars(stmt).all()
@app.get("/store/summary/by-category")
def get_category_summary(db:Session=Depends(get_db)):
    stmt=(
        select(
            Category.name.label("category_name"),
            func.count(Product.id).label("total_products"),
            func.sum(Product.units_sold).label("total_units_sold"),
            func.sum(Product.price*Product.units_sold).label("total_revenue")
        )
        .join(Product)
        .group_by(Category.name)
        .order_by(func.sum(Product.price*Product.units_sold).desc())
    )
    rows=db.execute(stmt).all()
    return [
        {
            "category name":r.category_name,
            "product count":r.total_products,
            "total units sold":r.total_units_sold,
            "total revenue":r.total_revenue
        }
        for r in rows
    ]
