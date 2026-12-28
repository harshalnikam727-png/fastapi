from fastapi import FastAPI,Depends,HTTPException,status
from pwdlib import PasswordHash
from pydantic import BaseModel,Field
from sqlalchemy import String,create_engine,select,ForeignKey
from sqlalchemy.orm import DeclarativeBase,Mapped,Session,mapped_column,sessionmaker
from datetime import datetime,timedelta,timezone
import jwt
from fastapi.security import OAuth2PasswordBearer,OAuth2PasswordRequestForm
SECRET_KEY="i_am_the_goat"
ALGORITHM="HS256"
oauth2_scheme=OAuth2PasswordBearer(tokenUrl="/auth/token")
def create_access_token(username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    payload = {"sub": username, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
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


#problem 4 Time-Capsule message vault
class Capsule(Base):
    __tablename__="capsule"
    capsule_id:Mapped[int]=mapped_column(primary_key=True)
    capsule_name:Mapped[str]=mapped_column(String(100))
    message:Mapped[str]=mapped_column(String(100))
    passphrase:Mapped[str]=mapped_column(String(100))
Base.metadata.create_all(bind=engine)
class CapsuleIn(BaseModel):
    capsule_name:str=Field(min_length=2)
    message:str=Field(min_length=2)
    passphrase:str=Field(min_length=8)
class CapsuleOut(BaseModel):
    capsule_name:str
    message:str
    model_config={"from_attributes":True}
class OpenCapsuleIn(BaseModel):
    capsule_name:str
    passphrase:str
@app.post("/capsule/create",response_model=CapsuleOut,status_code=status.HTTP_201_CREATED)
def create_capsule(caps:CapsuleIn,db:Session=Depends(get_db)):
    existed_capsule=db.scalar(select(Capsule).where(Capsule.capsule_name==caps.capsule_name))
    if existed_capsule:
        raise HTTPException(status_code=404,detail="capsule name already exists")
    scrambled=password_hash.hash(caps.passphrase)
    new_capsule=Capsule(
        capsule_name=caps.capsule_name,
        message=caps.message,
        passphrase=scrambled
    )
    db.add(new_capsule)
    db.commit()
    db.refresh(new_capsule)
    return new_capsule
@app.post("/capsule/open")
def open_capsule(capsule:OpenCapsuleIn,db:Session=Depends(get_db)):
    db_capsule=db.scalar(select(Capsule).where(Capsule.capsule_name==capsule.capsule_name))
    if not db_capsule or not password_hash.verify(capsule.passphrase,db_capsule.passphrase):
        raise HTTPException(status_code=404,detail="wrong password or username")
    return {"message":f"capsule unlock with message: {db_capsule.message}"}


#problem 5 school library card & book borrowing
class LibraryMember(Base):
    __tablename__="library_members"
    id:Mapped[int]=mapped_column(primary_key=True)
    member_name:Mapped[str]=mapped_column(String(100),unique=True)
    hashed_pin:Mapped[str]=mapped_column()
Base.metadata.create_all(bind=engine)
class MemberIn(BaseModel):
    member_name:str=Field(min_length=2)
    hashed_pin:str=Field(min_length=4)
class MemberOut(BaseModel):
    id:int
    member_name:str
    model_config={"from_attributes":True}
library_oauth2 = OAuth2PasswordBearer(tokenUrl="/library/token")
def get_current_library_member(
    token: str = Depends(library_oauth2),
    db: Session = Depends(get_db),
) -> LibraryMember:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        member_name: str | None = payload.get("sub")
        if not member_name:
            raise HTTPException(status_code=401, detail="Invalid token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    member = db.scalar(
        select(LibraryMember).where(LibraryMember.member_name == member_name)
    )
    if not member:
        raise HTTPException(status_code=401, detail="Member not found")
    return member
@app.post("/library/register",response_model=MemberOut,status_code=status.HTTP_201_CREATED)
def register_member(member:MemberIn,db:Session=Depends(get_db)):
    library_member=db.scalar(select(LibraryMember).where(LibraryMember.member_name==member.member_name))
    if library_member:
        raise HTTPException(status_code=409,detail="member already exists")
    hashed_pin=password_hash.hash(member.hashed_pin)
    new_member=LibraryMember(
        member_name=member.member_name,
        hashed_pin=hashed_pin,
    )
    db.add(new_member)
    db.commit()
    db.refresh(new_member)
    return new_member
@app.post("/library/token/")
def library_token(form_data:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
    member=db.scalar(select(LibraryMember).where(LibraryMember.member_name==form_data.username))
    if not member or not password_hash.verify(form_data.password,member.hashed_pin):
        raise HTTPException(status_code=401,detail="wrong member name or pin")
    token=create_access_token(member.member_name)
    return {"access_token":token,"token_type":"bearer"}
@app.get("/library/my_card",response_model=MemberOut)
def card(current_member:LibraryMember=Depends(get_current_library_member)):
    return current_member


#problem 6 gym member pass 
class GymMembers(Base):
    __tablename__="Gym_members"
    id:Mapped[int]=mapped_column(primary_key=True)
    member_name:Mapped[str]=mapped_column(String(50))
    hashed_pin:Mapped[str]=mapped_column(String(50))
Base.metadata.create_all(bind=engine)
class GymMemberIn(BaseModel):
    member_name:str=Field(min_length=2)
    hashed_pin:str=Field(min_length=4)
class GymMemberOut(BaseModel):
    id:int
    member_name:str
    model_config={"from_attributes":True}
gym_auth=OAuth2PasswordBearer(tokenUrl="/gym/token")
def get_current_Gym_member(
        token:str=Depends(gym_auth),
        db:Session=Depends(get_db)
) ->GymMembers:
    try:
        payload=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        member_name:str|None=payload.get("sub")
        if not member_name:
            raise HTTPException(status_code=401,detail="invalid token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401,detail="invlid or expired token")
    member=db.scalar(select(GymMembers).where(GymMembers.member_name==member_name))
    if not member:
        raise HTTPException(status_code=401,detail="member not found")
    return member
@app.post("/gym/register",response_model=GymMemberOut,status_code=status.HTTP_201_CREATED)
def register_gym(gym:GymMemberIn,db:Session=Depends(get_db)):
    member=db.scalar(select(GymMembers).where(GymMembers.member_name==gym.member_name))
    if member:
        raise HTTPException(status_code=409,detail="member already exists")
    scrambled=password_hash.hash(gym.hashed_pin)
    new_member=GymMembers(
        member_name=gym.member_name,
        hashed_pin=scrambled
    )
    db.add(new_member)
    db.commit()
    db.refresh(new_member)
    return new_member
@app.post("/gym/token")
def gym_token(form_data:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
    member=db.scalar(select(GymMembers).where(GymMembers.member_name==form_data.username))
    if not member or not password_hash.verify(form_data.password,member.hashed_pin):
        raise HTTPException(status_code=401,detail="wrong member name or pin")
    token=create_access_token(member.member_name)
    return {"access_token":token,"token_type":"bearer"}
@app.get("/gym/me",response_model=GymMemberOut)
def get_gym(current_member:GymMembers=Depends(get_current_Gym_member)):
    return current_member


#problem 7 locker room pass
class LockerUser(Base):
    __tablename__="locker_users"
    id:Mapped[int]=mapped_column(primary_key=True)
    username:Mapped[str]=mapped_column(String(50))
    hash_passcode:Mapped[str]=mapped_column(String(50))
Base.metadata.create_all(bind=engine)
class LockerIn(BaseModel):
    username:str=Field(min_length=2)
    passcode:str=Field(min_length=4)
class LockerOut(BaseModel):
    id:int
    username:str
    model_config={"from_attributes":True}
locker_auth=OAuth2PasswordBearer(tokenUrl="/locker/token")
def get_current_locker_user(
        token:str=Depends(locker_auth),
        db:Session=Depends(get_db)
)-> LockerUser:
    try:
        payload=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        username:str|None=payload.get("sub")
        if not username:
            raise HTTPException(status_code=401,detail="username not found")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401,detail="invalid or expired token")
    user=db.scalar(select(LockerUser).where(LockerUser.username==username))
    if not user:
        raise HTTPException(status_code=401,detail="invalid token")
    return user
@app.post("/locker/register",response_model=LockerOut,status_code=status.HTTP_201_CREATED)
def register_user(lock:LockerIn,db:Session=Depends(get_db)):
    existed_user=db.scalar(select(LockerUser).where(LockerUser.username==lock.username))
    if existed_user:
        raise HTTPException(status_code=409,detail="user already exists")
    scrambled=password_hash.hash(lock.passcode)
    new_user=LockerUser(
        username=lock.username,
        hash_passcode=scrambled
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user
@app.post("/locker/token")
def locker_token(form_data:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
    user=db.scalar(select(LockerUser).where(LockerUser.username==form_data.username))
    if not user or not password_hash.verify(form_data.password,user.hash_passcode):
        raise HTTPException(status_code=401,detail="invalid username or passcode")
    token=create_access_token(user.username)
    return {"access_token":token,"token_type":"bearer"}
@app.get("/locker/me",response_model=LockerOut)
def get_me(current_user:LockerUser=Depends(get_current_locker_user)):
    return current_user


#problem 8 personal bookmark vault
class VaultUser(Base):
    __tablename__="vault_user"
    id:Mapped[int]=mapped_column(primary_key=True)
    username:Mapped[str]=mapped_column(String(50),unique=True)
    hashed_password:Mapped[str]=mapped_column(String(50))
class VaultBookmark(Base):
    __tablename__="vault_bookmark"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String(50))
    url:Mapped[str]=mapped_column(String(50))
    owner_id:Mapped[int]=mapped_column(ForeignKey(VaultUser.id))
Base.metadata.create_all(bind=engine)
vault_auth=OAuth2PasswordBearer(tokenUrl="/vault/token")
def get_current_vault_user(
        token:str=Depends(vault_auth),
        db:Session=Depends(get_db)
) ->VaultUser:
    try:
        payload=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        username:str|None=payload.get("sub")
        if not username:
            raise HTTPException(status_code=401,detail="invalid token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401,detail="invalid or expired token")
    user=db.scalar(select(VaultUser).where(VaultUser.username==username))
    if not user:
        raise HTTPException(status_code=401,detail="invalid token")
    return user
class VaultIn(BaseModel):
    username:str=Field(min_length=2)
    password:str=Field(min_length=4)
class VaultBookIn(BaseModel):
    title:str=Field(min_length=2)
    url:str=Field(min_length=2)
class VaultOut(BaseModel):
    id:int
    username:str
    url:str
    model_config={"from_attributes":True}
class VaultBookOut(BaseModel):
    id:int
    title:str
    owner_id:int
    model_config={"from_attributes":True}
@app.post("/vault/register",response_model=VaultOut,status_code=status.HTTP_201_CREATED)
def register_vault(vault:VaultIn,db:Session=Depends(get_db)):
    existed_vault=db.scalar(select(VaultUser).where(VaultUser.username==vault.username))
    if existed_vault:
        raise HTTPException(status_code=409,detail="user already existed")
    scrambled=password_hash.hash(vault.password)
    new_vault=VaultUser(
        username=vault.username,
        hashed_password=scrambled
    )
    db.add(new_vault)
    db.commit()
    db.refresh(new_vault)
    return new_vault
@app.post("/vault/token")
def get_token(form_data:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
    user=db.scalar(select(VaultUser).where(VaultUser.username==form_data.username))
    if not user or not password_hash.verify(form_data.password,user.hashed_password):
        raise HTTPException(status_code=401,detail="wrong username or password")
    token=create_access_token(user.username)
    return {"access_token":token,"token_type":"bearer"}
@app.get("/vault/me",response_model=VaultOut)
def get_me(current_user:VaultUser=Depends(get_current_vault_user),db:Session=Depends(get_db)):
    return current_user
@app.post("/vault/bookmarks",response_model=VaultBookOut,status_code=status.HTTP_201_CREATED)
def add_bookmark(bookmark:VaultBookIn,current_user:VaultUser=Depends(get_current_vault_user),db:Session=Depends(get_db)):
    new_bookmark=VaultBookmark(
        title=bookmark.title,
        url=bookmark.url,
        owner_id=current_user.id
    )
    db.add(new_bookmark)
    db.commit()
    db.refresh(new_bookmark)
    return new_bookmark
@app.get("/vault/bookmarks",response_model=list[VaultBookOut])
def get_bookmark(current_user:VaultUser=Depends(get_current_vault_user),db:Session=Depends(get_db)):
    book=db.scalars(select(VaultBookmark).all().where(VaultBookmark.owner_id==current_user.id))
    if not book:
        raise HTTPException(status_code=401,detail="invalid owner id")
    return book
@app.delete("/vault/bookmarks/{bookmark_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_bookmark(bookmark_id:int,current_user:VaultUser=Depends(get_current_vault_user),db:Session=Depends(get_db)):
    bookmark=db.get(VaultBookmark,bookmark_id)
    if not bookmark:
        raise HTTPException(status_code=404,detail="bookmark id doesnt exist")
    if bookmark.owner_id != current_user.id:
        raise HTTPException(status_code=403)
    db.delete(bookmark)
    db.commit()
    return


#problem 9 private habit tracker
class HabitUser(Base):
    __tablename__="habit_user"
    id:Mapped[int]=mapped_column(primary_key=True)
    username:Mapped[str]=mapped_column(String(50),unique=True)
    hashed_password:Mapped[str]=mapped_column(String(50))
class Habits(Base):
    __tablename__="habits"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(50))
    frequency:Mapped[int]=mapped_column()
    owner_id:Mapped[int]=mapped_column(ForeignKey(HabitUser.id))
Base.metadata.create_all(bind=engine)
habit_auth=OAuth2PasswordBearer(tokenUrl="/habit/token")
def get_current_habit_user(
        token:str=Depends(habit_auth),
        db:Session=Depends(get_db)
) -> HabitUser:
    try:
        payload=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        username:str|None=payload.get("sub")
        if not username:
            raise HTTPException(status_code=401,detail="invalid token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401,detail="invalid token or username")
    user=db.scalar(select(HabitUser).where(HabitUser.username==username))
    return user
class HabitUserIn(BaseModel):
    username:str=Field(min_length=2)
    password:str=Field(min_length=4)
class HabitIn(BaseModel):
    name:str=Field(min_length=2)
    frequency:int=Field(ge=1)
class HabitOut(BaseModel):
    id:int
    name:str
    frequency:int
    owner_id:int
    model_config={"from_attributes":True}
class HabitUserOut(BaseModel):
    id:int
    username:str
    model_config={"from_attributes":True}
@app.post("/habits/register",response_model=HabitUserOut,status_code=status.HTTP_201_CREATED)
def register_user(habit:HabitUserIn,db:Session=Depends(get_db)):
    user=db.scalar(select(HabitUser).where(HabitUser.username==habit.username))
    if user:
        raise HTTPException(status_code=401,detail="user already exists")
    scrambled=password_hash.hash(habit.password)
    new_user=HabitUser(
        username=habit.username,
        hashed_password=scrambled
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user
@app.post("/habit/token")
def habit_token(form_data:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
    user=db.scalar(select(HabitUser).where(HabitUser.username==form_data.username))
    if not user or not password_hash.verify(form_data.password,user.hashed_password):
        raise HTTPException(status_code=401,detail="invalid username or password")
    token=create_access_token(user.username)
    return {"access_token":token,"token_type":"bearer"}
@app.get("/habits/me",response_model=HabitUserOut)
def get_me(current_user:HabitUser=Depends(get_current_habit_user),db:Session=Depends(get_db)):
    return current_user
@app.post("/habits",response_model=HabitOut,status_code=status.HTTP_201_CREATED)
def create_habit(habit:HabitIn,current_user:HabitUser=Depends(get_current_habit_user),db:Session=Depends(get_db)):
    user=db.scalar(select(Habits).where(Habits.name==habit.name))
    if user:
        raise HTTPException(status_code=409,detail="habit already exists")
    new_habit=Habits(
        name=habit.name,
        frequency=habit.frequency,
        owner_id=current_user.id
    )
    db.add(new_habit)
    db.commit()
    db.refresh(new_habit)
    return new_habit
@app.get("/habits",response_model=list[HabitOut])
def get_habits(current_user:HabitUser=Depends(get_current_habit_user),db:Session=Depends(get_db)):
    habit=db.scalars(select(Habits).where(Habits.owner_id==current_user.id)).all()
    if not habit:
        raise HTTPException(status_code=401,detail="invalid id")
    return habit
@app.delete("/habits/{habit_id}",status_code=status.HTTP_204_NO_CONTENT)
def del_habit(habit_id:int,current_user:HabitUser=Depends(get_current_habit_user),db:Session=Depends(get_db)):
    habit=db.get(Habits,habit_id)
    if not habit:
        raise HTTPException(status_code=401,detail="invalid id")
    if habit.owner_id != current_user.id:
        raise HTTPException(status_code=403)
    db.delete(habit)
    db.commit()
    return