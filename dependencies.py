from fastapi import FastAPI,Query,Depends,HTTPException
app=FastAPI()

#problem 1 shared pagination dependency
courses = [
    "Python Fundamentals",
    "FastAPI Backend",
    "Database Design",
    "SQL & PostgreSQL",
    "Docker & Deployment",
    "System Design",
    "Authentication & Security",
]

books = [
    "Clean Code",
    "Designing Data-Intensive Applications",
    "The Pragmatic Programmer",
    "Fluent Python",
    "Architecture Patterns with Python",
    "Database Internals",
    "Building Microservices",
]
def pagination(
        skip:int=Query(default=0,ge=0),
        limit:int=Query(default=3,ge=1,le=50)
):
    return {"skip":skip,"limit":limit}
@app.get("/courses")
def paginate_courses(paginate:dict=Depends(pagination)):
    skip=paginate["skip"]
    limit=paginate["limit"]
    return{
        "skip":skip,
        "limit":limit,
        "total":len(courses),
        "courses":courses[skip:skip+limit]
    }
@app.get("/books")
def paginate_books(paginate:dict=Depends(pagination)):
    skip=paginate["skip"]
    limit=paginate["limit"]
    return{
            "skip":skip,
            "limit":limit,
            "total":len(books),
            "books":books[skip:skip+limit]
        }

#problem 2 class based search & sort dependency
movies_db={
    1:{"name":"fight club","category":"thriller","price":150},
    2:{"name":"the prestige","category":"action","price":200},
    3:{"name":"shawshank redemption","category":"thriller","price":175},
    4:{"name":"shutter island","category":"action","price":250},
}
class theatre:
    def __init__(
        self,
        q:str|None=None,
        category:str|None=None,
        sort_by_price:bool=False,
    ):
        self.q=q
        self.category=category
        self.sort_by_price=sort_by_price

@app.get("/products")
def product(params:theatre=Depends()):
    return {
        "search":params.q,
        "category":params.category,
        "sort_by_price":params.sort_by_price
    }


#problem 3 admin access guard
def admin(role:str):
    if role.lower()!="admin":
        raise HTTPException(status_code=403,detail="admin access required")
@app.get("/admin/stats",dependencies=[Depends(admin)])
def stats():
    return {"stats":"admin is retiring"}
@app.get("/admin/users",dependencies=[Depends(admin)])
def user():
    return {"user":"2 user works under admin"}


#problem 4 chained user lookup & role guard
users_db = {
    "token_101": {"username": "harshal", "role": "admin"},
    "token_102": {"username": "diya", "role": "member"},
}
def get_current_user(token:str):
    if token not in users_db:
        raise HTTPException(status_code=401,detail="unauthorized")
    return users_db[token]
def require_admin(user:dict=Depends(get_current_user)):
    if user["role"].lower()!="admin":
        raise HTTPException(status_code=403,detail="forbidden")
    return user
@app.get("/me")
def show_user(user: dict = Depends(get_current_user)):
    return {"user": user}

@app.delete("/system/reset")
def delete_user(admin: dict = Depends(require_admin)):
    users_db.clear()
    return {"message": f"System reset by {admin['username']}"}