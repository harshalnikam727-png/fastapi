from fastapi import FastAPI,Depends,HTTPException,status
from pwdlib import PasswordHash
from pydantic import BaseModel,Field
from sqlalchemy import String,create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,Session,mapped_column,sessionmaker
app=FastAPI()
password_hash=PasswordHash.recommended()
engine=create_engine("sqlite:///./auth.db",connect_args={"check_same_thread":False})
SessionLocal=sessionmaker(bind=engine,autoflush=False,autocommit=False)
def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()

#problem 1 school library sign-up & password check
class Base(DeclarativeBase):
    pass
class User(Base):
    __tablename__="users"
    id:Mapped[int]=mapped_column(primary_key=True)
    username:Mapped[str]=mapped_column(String(100))
    email:Mapped[str]=mapped_column(String(50),unique=True)
    hashed_password:Mapped[str]=mapped_column(String(200))
Base.metadata.create_all(bind=engine)
class UserIn(BaseModel):
    username:str=Field(min_length=2)
    email:str=Field(min_length=8)
    password:str=Field(min_length=8)
class UserOut(BaseModel):
    id:int
    username:str
    email:str
    model_config={"from_attributes":True}
class LoginIn(BaseModel):
    username:str
    password:str
@app.post("/auth/register",response_model=UserOut,status_code=status.HTTP_201_CREATED)
def register_user(user:UserIn,db:Session=Depends(get_db)):
    existing_user=db.scalar(select(User).where(User.username==user.username))
    if existing_user:
        raise HTTPException(status_code=400,detail="username already taken")
    scrambled=password_hash.hash(user.password)
    new_user=User(
        username=user.username,
        email=user.email,
        hashed_password=scrambled,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user
@app.post("/auth/login_check")
def login_check(data:LoginIn,db:Session=Depends(get_db)):
    db_user=db.scalar(select(User).where(User.username==data.username))
    if not db_user or not password_hash.verify(data.password,db_user.hashed_password):
       raise HTTPException(status_code=401,detail="wrong username or password")
    return {"message":f"welcome back, {db_user.username}!"}


#problem 2 protecting a digital locker with a hashed pin
class Locker(Base):
    __tablename__="locker"
    id:Mapped[int]=mapped_column(primary_key=True)
    locker_number:Mapped[int]=mapped_column()
    secret_item:Mapped[str]=mapped_column(String(100))
    pin:Mapped[str]=mapped_column(String(200))
Base.metadata.create_all(bind=engine)
class LockerIn(BaseModel):
    locker_number:int=Field(ge=0)
    secret_item:str=Field(min_length=2)
    pin:str=Field(min_length=8)
class LockerOut(BaseModel):
    id:int
    locker_number:int
    model_config={"from_attributes":True}
class OpenLockerIn(BaseModel):
    locker_number:int
    pin:str
@app.post("/lockers/add_locker",response_model=LockerOut,status_code=status.HTTP_201_CREATED)
def create_locker(locker:LockerIn,db:Session=Depends(get_db)):
    exesting_locker=db.scalar(select(Locker).where(Locker.locker_number==locker.locker_number))
    if exesting_locker:
        raise HTTPException(status_code=403,detail="locker is already taken")
    scrambled=password_hash.hash(locker.pin)
    new_locker=Locker(
        locker_number=locker.locker_number,
        secret_item=locker.secret_item,
        pin=scrambled,
    )
    db.add(new_locker)
    db.commit()
    db.refresh(new_locker)
    return new_locker
@app.post("/locker/{locker_number}/open")
def open_locker(locker_number:int,open:OpenLockerIn,db:Session=Depends(get_db)):
    locker=db.scalar(select(Locker).where(Locker.locker_number==locker_number))
    if not locker:
        raise HTTPException(status_code=404,detail="locker not found")
    if not password_hash.verify(open.pin,locker.pin):
        raise HTTPException(status_code=401,detail="wrong password")
    return {
        "locker number":locker_number,
        "secret item":locker.secret_item,
    }

#problem 3 secret Wi-fi voucher system 
class Voucher(Base):
    __tablename__="vouchers"
    id:Mapped[int]=mapped_column(primary_key=True)
    voucher_code:Mapped[str]=mapped_column(String(50))
    hashed_key:Mapped[str]=mapped_column(String(100))
    data_allowance_gb:Mapped[float]=mapped_column()
Base.metadata.create_all(bind=engine)
class VoucherIn(BaseModel):
    voucher_code:str=Field(min_length=2)
    hashed_key:str=Field(min_length=8)
    data_allowance_gb:float=Field(ge=0)
class VoucherOut(BaseModel):
    id:int
    voucher_code:str
    data_allowance_gb:float
    model_config={"from_attributes":True}
class RedeemVoucherIn(BaseModel):
    voucher_code:str
    hashed_key:str
@app.post("/voucher/create",response_model=VoucherOut,status_code=status.HTTP_201_CREATED)
def create_voucher(voucher:VoucherIn,db:Session=Depends(get_db)):
    exesting_voucher=db.scalar(select(Voucher).where(Voucher.voucher_code==voucher.voucher_code))
    if exesting_voucher:
        raise HTTPException(status_code=403,detail="voucher code is already created")
    scrambled=password_hash.hash(voucher.hashed_key)
    new_voucher=Voucher(
        voucher_code=voucher.voucher_code,
        hashed_key=scrambled,
        data_allowance_gb=voucher.data_allowance_gb
    )
    db.add(new_voucher)
    db.commit()
    db.refresh(new_voucher)
    return new_voucher
@app.post("/voucher/redeem")
def redeem_voucher(redeem:RedeemVoucherIn,db:Session=Depends(get_db)):
    db_voucher=db.scalar(select(Voucher).where(Voucher.voucher_code==redeem.voucher_code))
    if not db_voucher or not password_hash.verify(redeem.hashed_key,db_voucher.hashed_key):
        raise HTTPException(status_code=401,detail="wrong voucher code or key")
    return {"message":f"voucher redeemed with data allowance {db_voucher.data_allowance_gb}"}