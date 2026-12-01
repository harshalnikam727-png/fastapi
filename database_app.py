from fastapi import Depends,FastAPI,status,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import String,create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,Session,mapped_column,sessionmaker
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
Base.metadata.create_all(bind=engine)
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
Base.metadata.create_all(bind=engine)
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
Base.metadata.create_all(bind=engine)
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
