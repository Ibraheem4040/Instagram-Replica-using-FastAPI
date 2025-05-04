from fastapi import FastAPI, Request, Depends, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import UploadFile, File
from google.cloud import storage
import google.oauth2.id_token
from google.auth.transport import requests
from google.cloud import firestore
from datetime import datetime, timedelta
from typing import Optional, List
import os
import uuid
from local_constants import STORAGE_BUCKET
from google.cloud.firestore_v1 import DocumentSnapshot
from fastapi import HTTPException


# Note: This application requires a Firestore composite index on Post collection:
# - Fields indexed: Username (ascending) and Date (descending)
# This index must be created in the Firestore console to support timeline queries

# Initialize FastAPI
app = FastAPI()

# Firebase adapter
firebase_request_adapter = requests.Request()

# Initialize Firestore client
db = firestore.Client()

# Initialize Cloud Storage client
storage_client = storage.Client()
bucket = storage_client.bucket(STORAGE_BUCKET)

# Static files and templates
app.mount("/static", StaticFiles(directory="static", html=True), name="static")
templates = Jinja2Templates(directory="templates")


async def create_post(user_id: str, username: str, caption: str, image_url: str):
    """
    Create a new post in Firestore
    This fulfills the Group 1 requirement for Post collection with Username and Date fields
    """
    # Creatingnew post document
    post_ref = db.collection("Post").document()
    
    
    post_ref.set({
        "user_id": user_id,
        "Username": username,  
        "caption": caption,
        
        "image_url": image_url,
        "Date": datetime.now(),  
        "created_at": datetime.now(),
        "comments": []
    })
    
    return post_ref.id


def validate_firebase_token(id_token):
    """Validate Firebase ID token and return user info if valid"""
    if not id_token:
        return None
    try:
        return google.oauth2.id_token.verify_firebase_token(
            id_token, firebase_request_adapter)
    except ValueError:
        return None

async def get_user_data(user_id: str):
    """Get user data from Firestore"""
    user_ref = db.collection("User").document(user_id)
    user_data = user_ref.get()
    if user_data.exists:
        data_dict = user_data.to_dict()
        
        data_dict['user_id'] = user_id
        return data_dict
    return None

async def get_users_data(user_ids: List[str]):
    """Get data for multiple users from Firestore"""
    users_data = []
    for user_id in user_ids:
        user_data = await get_user_data(user_id)
        if user_data:
            users_data.append(user_data)
    # Sort by username 
    return sorted(users_data, key=lambda x: x.get('username', ''))



@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Main route that shows home page with authentication status"""
    token = request.cookies.get("token")
    user = validate_firebase_token(token)
    
    if user:
        await initialize_user_data(user['user_id'], user['email'])
        user_data = await get_user_data(user['user_id'])
        return templates.TemplateResponse(
            "main.html",
            {
                "request": request,
                "user_token": user,
                "user_data": user_data
            }
        )
    
    return templates.TemplateResponse(
        "main.html",
        {
            "request": request,
            "user_token": None
        }
    )

@app.get("/profile", response_class=RedirectResponse)
async def redirect_to_own_profile(request: Request):
    """Redirect to the user's own profile"""
    token = request.cookies.get("token")
    user = validate_firebase_token(token)
    
    if user:
        return RedirectResponse(url=f"/profile/{user['user_id']}")
    
    return RedirectResponse(url="/")

@app.get("/profile/{user_id}", response_class=HTMLResponse)
async def view_profile(request: Request, user_id: str):
    """View a user's profile"""
    token = request.cookies.get("token")
    current_user = validate_firebase_token(token)
    profile_user = await get_user_data(user_id)
    
    if not profile_user:
        return RedirectResponse(url="/")
    
    
    is_current_user = current_user and current_user['user_id'] == user_id
    
    is_following = False
    if current_user:
        current_user_data = await get_user_data(current_user['user_id'])
        if current_user_data:
            is_following = user_id in current_user_data.get('following', [])
    
    # Get user's posts
    posts = await get_user_posts(profile_user['username'])
    
    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "current_user": current_user,
            "profile_user": profile_user,
            "is_current_user": is_current_user,
            "is_following": is_following,
            "posts": posts
        }
    )
    

async def initialize_user_data(user_id: str, email: str):
    """
    Initialize user data in Firestore if user doesn't exist
    This fulfills Group 1 requirement for user initialization with following/followers
    """
    user_ref = db.collection("User").document(user_id)
    user_data = user_ref.get()
    
    if not user_data.exists:
        # Create new user with empty following/followers lists
        username = email.split("@")[0]
        user_ref.set({
            "email": email,
            "following": [],  
            "followers": [],  
            "created_at": datetime.now(),
            "username": username,  
            "profile_name": username,  
            "post_count": 0  
        })
        
        return True  
    return False  


async def get_user_posts(username: str, limit: int = 10):
    """
    Get posts for a specific user in reverse chronological order
    Uses the required Username and Date fields from Group 1 requirements
    """
    posts_ref = db.collection("Post")
    # Query using the required field names with capitals
    query = posts_ref.where("Username", "==", username).order_by("Date", direction=firestore.Query.DESCENDING).limit(limit)
    
    posts = []
    docs = query.stream()
    
    for doc in docs:
        post_data = doc.to_dict()
        post_data["id"] = doc.id
        # Convert all datetime fields to ISO strings
        for key, value in post_data.items():
            if isinstance(value, datetime):
                post_data[key] = value.isoformat()
        posts.append(post_data)
    
    return posts


@app.get("/profile/{user_id}/following", response_class=HTMLResponse)
async def view_following(request: Request, user_id: str):
    """View users that this user is following"""
    token = request.cookies.get("token")
    current_user = validate_firebase_token(token)
    profile_user = await get_user_data(user_id)
    
    if not profile_user:
        return RedirectResponse(url="/")
    
    # Get data all users is being followed
    following_list = profile_user.get('following', [])
    following_users = await get_users_data(following_list)
    
    return templates.TemplateResponse(
        "user_list.html",
        {
            "request": request,
            "current_user": current_user,
            "profile_user": profile_user,
            "users": following_users,
            "list_type": "following"
        }
    )

@app.get("/profile/{user_id}/followers", response_class=HTMLResponse)
async def view_followers(request: Request, user_id: str):
    """View users who follow this user"""
    token = request.cookies.get("token")
    current_user = validate_firebase_token(token)
    profile_user = await get_user_data(user_id)
    
    if not profile_user:
        return RedirectResponse(url="/")
    
    # Get for all followers data
    followers_list = profile_user.get('followers', [])
    follower_users = await get_users_data(followers_list)
    
    return templates.TemplateResponse(
        "user_list.html",
        {
            "request": request,
            "current_user": current_user,
            "profile_user": profile_user,
            "users": follower_users,
            "list_type": "followers"
        }
    )

@app.post("/follow/{user_id}")
async def follow_user(request: Request, user_id: str):
    token = request.cookies.get("token")
    current_user = validate_firebase_token(token)
    if not current_user:
        return RedirectResponse(url=f"/profile/{user_id}?msg=not_authenticated", status_code=303)

    current_user_id = current_user['user_id']
    current_user_ref = db.collection("User").document(current_user_id)
    target_user_ref = db.collection("User").document(user_id)
    current_user_data = current_user_ref.get()
    target_user_data = target_user_ref.get()
    if not current_user_data.exists or not target_user_data.exists:
        return RedirectResponse(url=f"/profile/{user_id}?msg=user_not_found", status_code=303)

    current_user_dict = current_user_data.to_dict()
    if user_id in current_user_dict.get('following', []):
        # Unfollow
        current_user_ref.update({
            "following": firestore.ArrayRemove([user_id])
        })
        target_user_ref.update({
            "followers": firestore.ArrayRemove([current_user_id])
        })
        return RedirectResponse(url=f"/profile/{user_id}?msg=unfollowed", status_code=303)
    else:
        # Follow
        current_user_ref.update({
            "following": firestore.ArrayUnion([user_id])
        })
        target_user_ref.update({
            "followers": firestore.ArrayUnion([current_user_id])
        })
        return RedirectResponse(url=f"/profile/{user_id}?msg=followed", status_code=303)

@app.get("/logout", response_class=RedirectResponse)
async def logout():
    """Logout route that clears auth cookie"""
    response = RedirectResponse(url="/")
    response.delete_cookie("token")
    return response

@app.post("/create_post")
async def create_post_endpoint(request: Request, caption: str = Form(...), image: UploadFile = File(...)):
    """Create a new post with image upload"""
    token = request.cookies.get("token")
    user = validate_firebase_token(token)
    if not user:
        return RedirectResponse(url="/profile", status_code=303)
    
    # Check for recent post (debounce)
    posts_ref = db.collection("Post")
    recent_time = datetime.now() - timedelta(seconds=5)
    recent_posts = list(posts_ref.where("user_id", "==", user['user_id'])
                        .where("Date", ">", recent_time)  # Using exact field name with capital
                        .stream())
    if recent_posts:
        return RedirectResponse(url=f"/profile/{user['user_id']}?msg=error", status_code=303)
    
    # Validate file type
    if image.content_type not in ["image/jpeg", "image/png"]:
        return RedirectResponse(url=f"/profile/{user['user_id']}?msg=error", status_code=303)
    
    try:
        # Generate unique filename
        file_extension = os.path.splitext(image.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        
        # Upload image to Cloud Storage
        blob = bucket.blob(f"posts/{unique_filename}")
        blob.upload_from_string(
            await image.read(),
            content_type=image.content_type
        )
        
        # Make the blob publicly accessible
        blob.make_public()
        
        # Get user data
        user_data = await get_user_data(user['user_id'])
        if not user_data:
            return RedirectResponse(url=f"/profile/{user['user_id']}?msg=error", status_code=303)
        
        # Create post in Firestore
        post_id = await create_post(
            user_id=user['user_id'],
            username=user_data['username'],
            caption=caption,
            image_url=blob.public_url
        )
        
        # Update user's post count
        user_ref = db.collection("User").document(user['user_id'])
        user_ref.update({
            "post_count": firestore.Increment(1)
        })
        
        return RedirectResponse(url=f"/profile/{user['user_id']}?msg=created", status_code=303)
        
    except Exception as e:
        return RedirectResponse(url=f"/profile/{user['user_id']}?msg=error", status_code=303)

@app.get("/get_user_posts/{user_id}", response_class=JSONResponse)
async def get_user_posts_endpoint(request: Request, user_id: str):
    """Get posts for a specific user"""
    try:
        user_data = await get_user_data(user_id)
        if not user_data:
            return JSONResponse({"status": "error", "message": "User not found"})
        
        posts = await get_user_posts(user_data['username'])  # Pass username instead of user_id
        return JSONResponse(posts)
    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)})

async def get_timeline_posts(user_id: str, limit: int = 50):
    """
    Get posts from users that the current user follows and the current user
    """
    user_data = await get_user_data(user_id)
    if not user_data:
        return []
    following = user_data.get('following', [])
    user_ids = following + [user_id]  # Include current user
    posts_ref = db.collection("Post")
    posts = []
    for uid in user_ids:
        user = await get_user_data(uid)
        if not user:
            continue
        query = posts_ref.where("Username", "==", user['username'])\
                        .order_by("Date", direction=firestore.Query.DESCENDING)\
                        .limit(limit)
        docs = query.stream()
        for doc in docs:
            post_data = doc.to_dict()
            post_data["id"] = doc.id
            post_data["author_username"] = user['username']
            post_data["author_profile_name"] = user['profile_name']
            post_data["author_profile_pic_url"] = user.get('profile_pic_url')
            for key, value in post_data.items():
                if isinstance(value, datetime):
                    post_data[key] = value.isoformat()
            # Convert comment timestamps to ISO strings
            if "comments" in post_data and isinstance(post_data["comments"], list):
                for comment in post_data["comments"]:
                    if "timestamp" in comment and isinstance(comment["timestamp"], datetime):
                        comment["timestamp"] = comment["timestamp"].isoformat()
            posts.append(post_data)
    posts.sort(key=lambda x: x.get('Date', ''), reverse=True)
    return posts[:limit]

async def get_all_users():
    users_ref = db.collection("User")
    docs = users_ref.stream()
    users = []
    for doc in docs:
        data = doc.to_dict()
        data['user_id'] = doc.id
        users.append(data)
    # Sort by username for consistent display
    return sorted(users, key=lambda x: x.get('username', ''))

@app.get("/timeline", response_class=HTMLResponse)
async def view_timeline(request: Request):
    """View timeline of posts from followed users"""
    token = request.cookies.get("token")
    current_user = validate_firebase_token(token)
    
    if not current_user:
        return RedirectResponse(url="/")
    
    # Get all users
    all_users = await get_all_users()
    # Get timeline posts for current user
    timeline_posts = await get_timeline_posts(current_user['user_id'])
    
    return templates.TemplateResponse(
        "timeline.html",
        {
            "request": request,
            "current_user": current_user,
            "all_users": all_users,
            "timeline_posts": timeline_posts
        }
    )

@app.get("/search", response_class=HTMLResponse)
async def search_users(request: Request, q: str = Query(None)):
    results = []
    if q:
        # Firestore does not support case-insensitive or contains queries, but we can do prefix match (case-sensitive)
        users_ref = db.collection("User")
        query_ref = users_ref.order_by("profile_name").start_at({"profile_name": q}).end_at({"profile_name": q + "\uf8ff"})
        docs = query_ref.stream()
        for doc in docs:
            data = doc.to_dict()
            data['user_id'] = doc.id
            results.append(data)
    return templates.TemplateResponse(
        "search.html",
        {"request": request, "results": results, "query": q}
    )

@app.post("/add_comment/{post_id}")
async def add_comment(request: Request, post_id: str, comment: str = Form(...)):
    token = request.cookies.get("token")
    user = validate_firebase_token(token)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    if len(comment) > 200:
        return RedirectResponse(url=f"/timeline?msg=comment_too_long", status_code=303)
    user_data = await get_user_data(user['user_id'])
    if not user_data:
        return RedirectResponse(url="/", status_code=303)
    post_ref = db.collection("Post").document(post_id)
    post_doc = post_ref.get()
    if not post_doc.exists:
        return RedirectResponse(url=f"/timeline?msg=post_not_found", status_code=303)
    comment_data = {
        "username": user_data['username'],
        "text": comment,
        "timestamp": datetime.now()
    }
    post_ref.update({
        "comments": firestore.ArrayUnion([comment_data])
    })
    return RedirectResponse(url=f"/timeline?msg=comment_added", status_code=303)

@app.post("/upload_profile_pic")
async def upload_profile_pic(request: Request, image: UploadFile = File(...)):
    token = request.cookies.get("token")
    user = validate_firebase_token(token)
    if not user:
        return RedirectResponse(url="/profile", status_code=303)
    if image.content_type not in ["image/jpeg", "image/png"]:
        return RedirectResponse(url=f"/profile/{user['user_id']}?msg=invalid_file", status_code=303)
    try:
        file_extension = os.path.splitext(image.filename)[1]
        unique_filename = f"{user['user_id']}{file_extension}"
        blob = bucket.blob(f"profile_pics/{unique_filename}")
        blob.upload_from_string(await image.read(), content_type=image.content_type)
        blob.make_public()
        # Update user doc
        user_ref = db.collection("User").document(user['user_id'])
        user_ref.update({"profile_pic_url": blob.public_url})
        return RedirectResponse(url=f"/profile/{user['user_id']}?msg=profile_pic_uploaded", status_code=303)
    except Exception as e:
        return RedirectResponse(url=f"/profile/{user['user_id']}?msg=profile_pic_error", status_code=303)

@app.post("/edit_profile")
async def edit_profile(request: Request, profile_name: str = Form(...), bio: str = Form("")):
    token = request.cookies.get("token")
    user = validate_firebase_token(token)
    if not user:
        return RedirectResponse(url="/profile", status_code=303)
    try:
        user_ref = db.collection("User").document(user['user_id'])
        update_data = {"profile_name": profile_name}
        if bio is not None:
            update_data["bio"] = bio
        user_ref.update(update_data)
        return RedirectResponse(url=f"/profile/{user['user_id']}?msg=profile_updated", status_code=303)
    except Exception as e:
        return RedirectResponse(url=f"/profile/{user['user_id']}?msg=profile_update_error", status_code=303)