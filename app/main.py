from fastapi import FastAPI, Request, Form, Depends, HTTPException, status, File, UploadFile
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
import json
import os
from datetime import timedelta

# Import from our modules
from app.database import get_db, Property, Testimonial, Package, User, SavedProperty, init_db
from app.auth import get_password_hash, verify_password, create_access_token, get_current_user

app = FastAPI(title="Dream Homes Kenya")

# Initialize database on startup
init_db()

# Get the absolute path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Setup templates and static files
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# Home page
@app.get("/", response_class=HTMLResponse)
async def home(request: Request, db: Session = Depends(get_db)):
    # Get data from database
    featured_homes = db.query(Property).filter(Property.featured == True).limit(6).all()
    packages = db.query(Package).all()
    testimonials = db.query(Testimonial).limit(3).all()
    
    # Parse JSON features for packages
    for package in packages:
        if package.features:
            try:
                package.features = json.loads(package.features)
            except:
                package.features = []
    
    return templates.TemplateResponse(
        "index.html", 
        {
            "request": request,
            "featured_homes": featured_homes,
            "packages": packages,
            "testimonials": testimonials
        }
    )

# Properties page
@app.get("/properties", response_class=HTMLResponse)
async def properties(
    request: Request, 
    location: str = None,
    min_price: float = None,
    max_price: float = None,
    bedrooms: int = None,
    db: Session = Depends(get_db)
):
    # Start query
    query = db.query(Property)
    
    # Apply filters
    if location and location != "Any Location":
        query = query.filter(Property.location.contains(location))
    if min_price:
        query = query.filter(Property.price_value >= min_price)
    if max_price:
        query = query.filter(Property.price_value <= max_price)
    if bedrooms:
        query = query.filter(Property.bedrooms >= bedrooms)
    
    homes = query.all()
    
    return templates.TemplateResponse(
        "properties.html",
        {
            "request": request,
            "homes": homes
        }
    )

# Search
@app.post("/search", response_class=HTMLResponse)
async def search(
    request: Request,
    location: str = Form(""),
    min_price: str = Form(""),
    max_price: str = Form(""),
    bedrooms: str = Form(""),
    db: Session = Depends(get_db)
):
    # Convert price strings to numbers
    def parse_price(price_str):
        if not price_str:
            return None
        price_str = price_str.replace('KES', '').replace('M', '').strip()
        try:
            return float(price_str) * 1000000
        except:
            return None
    
    min_price_val = parse_price(min_price)
    max_price_val = parse_price(max_price)
    
    # Parse bedrooms
    bedrooms_val = None
    if bedrooms and bedrooms != "Any Bedrooms":
        try:
            bedrooms_val = int(bedrooms.split()[0])
        except:
            pass
    
    # Build query
    query = db.query(Property)
    
    if location and location != "Any Location":
        query = query.filter(Property.location.contains(location))
    if min_price_val:
        query = query.filter(Property.price_value >= min_price_val)
    if max_price_val:
        query = query.filter(Property.price_value <= max_price_val)
    if bedrooms_val:
        query = query.filter(Property.bedrooms >= bedrooms_val)
    
    homes = query.all()
    
    return templates.TemplateResponse(
        "properties.html",
        {
            "request": request,
            "homes": homes
        }
    )

# Property detail
@app.get("/property/{property_id}", response_class=HTMLResponse)
async def property_detail(request: Request, property_id: int, db: Session = Depends(get_db)):
    property = db.query(Property).filter(Property.id == property_id).first()
    return templates.TemplateResponse(
        "property_detail.html",
        {
            "request": request,
            "property": property
        }
    )

# Login page
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

# Signup page
@app.get("/signup", response_class=HTMLResponse)
async def signup_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

# Handle login
@app.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    # Find user
    user = db.query(User).filter(
        (User.username == username) | (User.email == username)
    ).first()
    
    if not user or not verify_password(password, user.hashed_password):
        return RedirectResponse(url="/login?error=Invalid%20username%20or%20password", status_code=303)
    
    # Create access token
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=30)
    )
    
    # Redirect to dashboard
    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie(key="access_token", value=access_token, httponly=True)
    return response

# Handle signup
@app.post("/signup")
async def signup(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    # Check if passwords match
    if password != confirm_password:
        return RedirectResponse(url="/login?error=Passwords%20do%20not%20match", status_code=303)
    
    # Check if user exists
    existing_user = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()
    
    if existing_user:
        return RedirectResponse(url="/login?error=Username%20or%20email%20already%20exists", status_code=303)
    
    # Create new user
    hashed_password = get_password_hash(password)
    new_user = User(
        username=username,
        email=email,
        full_name=full_name,
        hashed_password=hashed_password,
        is_active=True,
        is_admin=False
    )
    
    db.add(new_user)
    db.commit()
    
    return RedirectResponse(url="/login?success=Account%20created%20successfully", status_code=303)

# Dashboard
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    # Get token from cookie
    token = request.cookies.get("access_token")
    if not token:
        return RedirectResponse(url="/login")
    
    try:
        from jose import JWTError, jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return RedirectResponse(url="/login")
        
        # Get user from database
        user = db.query(User).filter(User.username == username).first()
        if not user:
            return RedirectResponse(url="/login")
        
        # Get saved properties
        saved_properties = []
        saved_count = 0
        inquiries_count = 0
        views_count = 0
        
        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "username": user.full_name or user.username,
                "saved_properties": saved_properties,
                "saved_count": saved_count,
                "inquiries_count": inquiries_count,
                "views_count": views_count
            }
        )
    except Exception as e:
        print(f"Dashboard error: {e}")
        return RedirectResponse(url="/login")

# Logout
@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/")
    response.delete_cookie("access_token")
    return response

# Save a property
@app.post("/save-property/{property_id}")
async def save_property(
    request: Request,
    property_id: int,
    db: Session = Depends(get_db)
):
    # Get token from cookie
    token = request.cookies.get("access_token")
    if not token:
        return {"success": False, "error": "Not logged in"}
    
    try:
        from jose import JWTError, jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return {"success": False, "error": "Invalid token"}
        
        # Get user from database
        user = db.query(User).filter(User.username == username).first()
        if not user:
            return {"success": False, "error": "User not found"}
        
        # Check if already saved
        existing = db.query(SavedProperty).filter(
            SavedProperty.user_id == user.id,
            SavedProperty.property_id == property_id
        ).first()
        
        if existing:
            # Unsaved (remove)
            db.delete(existing)
            db.commit()
            return {"success": True, "action": "unsaved"}
        else:
            # Save
            saved = SavedProperty(
                user_id=user.id,
                property_id=property_id
            )
            db.add(saved)
            db.commit()
            return {"success": True, "action": "saved"}
            
    except Exception as e:
        return {"success": False, "error": str(e)}

# Get user's saved properties
@app.get("/api/saved-properties")
async def get_saved_properties(
    request: Request,
    db: Session = Depends(get_db)
):
    token = request.cookies.get("access_token")
    if not token:
        return {"saved": []}
    
    try:
        from jose import JWTError, jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return {"saved": []}
        
        user = db.query(User).filter(User.username == username).first()
        if not user:
            return {"saved": []}
        
        saved = db.query(SavedProperty).filter(
            SavedProperty.user_id == user.id
        ).all()
        
        property_ids = [s.property_id for s in saved]
        return {"saved": property_ids}
        
    except:
        return {"saved": []}

# Get full saved properties with details
@app.get("/api/saved-properties/full")
async def get_saved_properties_full(
    request: Request,
    db: Session = Depends(get_db)
):
    token = request.cookies.get("access_token")
    if not token:
        return []
    
    try:
        from jose import JWTError, jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return []
        
        user = db.query(User).filter(User.username == username).first()
        if not user:
            return []
        
        saved = db.query(SavedProperty).filter(
            SavedProperty.user_id == user.id
        ).all()
        
        properties = []
        for s in saved:
            prop = db.query(Property).filter(Property.id == s.property_id).first()
            if prop:
                properties.append({
                    "id": prop.id,
                    "title": prop.title,
                    "price": prop.price,
                    "location": prop.location,
                    "image": prop.image,
                    "bedrooms": prop.bedrooms,
                    "bathrooms": prop.bathrooms
                })
        
        return properties
        
    except Exception as e:
        print(f"Error: {e}")
        return []

# Forgot password page
@app.get("/forgot-password", response_class=HTMLResponse)
async def forgot_password_page(request: Request):
    return templates.TemplateResponse("forgot_password.html", {"request": request})

# Request password reset
@app.post("/forgot-password")
async def forgot_password(
    request: Request,
    email: str = Form(...),
    db: Session = Depends(get_db)
):
    # Check if user exists
    user = db.query(User).filter(User.email == email).first()
    
    if user:
        # In production, you would send an email here
        # For now, just show success message
        print(f"Password reset requested for: {email}")
    
    # Always show success (don't reveal if email exists)
    return RedirectResponse(
        url="/login?success=If%20an%20account%20exists%2C%20you%20will%20receive%20a%20password%20reset%20link",
        status_code=303
    )

# Reset password page
@app.get("/reset-password/{token}", response_class=HTMLResponse)
async def reset_password_page(request: Request, token: str):
    return templates.TemplateResponse(
        "reset_password.html",
        {"request": request, "token": token}
    )

# Process password reset
@app.post("/reset-password/{token}")
async def reset_password(
    request: Request,
    token: str,
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    if password != confirm_password:
        return RedirectResponse(
            url=f"/reset-password/{token}?error=Passwords%20do%20not%20match",
            status_code=303
        )
    
    # In production, you would verify token and update password
    # For now, just redirect to login
    return RedirectResponse(
        url="/login?success=Password%20reset%20successfully",
        status_code=303
    )

# Admin routes
from fastapi import HTTPException

# Admin middleware to check if user is admin
async def check_admin(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if not token:
        return False
    
    try:
        from jose import JWTError, jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return False
        
        user = db.query(User).filter(User.username == username).first()
        return user and user.is_admin
    except:
        return False

# Admin dashboard
@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    # Check if user is admin
    is_admin = await check_admin(request, db)
    if not is_admin:
        return RedirectResponse(url="/login?error=Admin%20access%20required")
    
    return templates.TemplateResponse("admin/dashboard.html", {"request": request})

# API: Get all properties for admin
@app.get("/api/admin/properties")
async def admin_get_properties(
    request: Request,
    db: Session = Depends(get_db)
):
    # Check if user is admin
    is_admin = await check_admin(request, db)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    properties = db.query(Property).all()
    return [
        {
            "id": p.id,
            "title": p.title,
            "price": p.price,
            "price_value": p.price_value,
            "location": p.location,
            "bedrooms": p.bedrooms,
            "bathrooms": p.bathrooms,
            "featured": p.featured,
            "image": p.image
        }
        for p in properties
    ]

# API: Get users count
@app.get("/api/admin/users/count")
async def admin_users_count(
    request: Request,
    db: Session = Depends(get_db)
):
    is_admin = await check_admin(request, db)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    count = db.query(User).count()
    return {"count": count}

# API: Add new property
@app.post("/api/admin/properties")
async def admin_add_property(
    request: Request,
    property_data: dict,
    db: Session = Depends(get_db)
):
    is_admin = await check_admin(request, db)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    new_property = Property(
        title=property_data.get("title"),
        price=property_data.get("price"),
        price_value=property_data.get("price_value", 0),
        location=property_data.get("location"),
        bedrooms=property_data.get("bedrooms", 0),
        bathrooms=property_data.get("bathrooms", 0),
        size=property_data.get("size", ""),
        size_value=property_data.get("size_value", 0),
        property_type=property_data.get("property_type", "House"),
        image=property_data.get("image", ""),
        description=property_data.get("description", ""),
        featured=property_data.get("featured", False)
    )
    
    db.add(new_property)
    db.commit()
    db.refresh(new_property)
    
    return {"success": True, "id": new_property.id}

# API: Delete property
@app.delete("/api/admin/properties/{property_id}")
async def admin_delete_property(
    request: Request,
    property_id: int,
    db: Session = Depends(get_db)
):
    is_admin = await check_admin(request, db)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    property = db.query(Property).filter(Property.id == property_id).first()
    if property:
        db.delete(property)
        db.commit()
        return {"success": True}
    
    return {"success": False, "error": "Property not found"}

# Create admin user (run this once)
@app.get("/admin/setup")
async def admin_setup(db: Session = Depends(get_db)):
    # Check if admin already exists
    admin = db.query(User).filter(User.is_admin == True).first()
    if admin:
        return {"message": "Admin already exists"}
    
    # Create admin user
    from app.auth import get_password_hash
    admin_user = User(
        username="admin",
        email="admin@dreamhomes.co.ke",
        full_name="Site Administrator",
        hashed_password=get_password_hash("Admin123!"),
        is_active=True,
        is_admin=True
    )
    
    db.add(admin_user)
    db.commit()
    
    return {"message": "Admin user created successfully", "username": "admin", "password": "Admin123!"}
# Admin setup page
@app.get("/admin/setup", response_class=HTMLResponse)
async def admin_setup_page(request: Request):
    return templates.TemplateResponse("admin_setup.html", {"request": request})

# Create admin user (POST version)
@app.post("/admin/setup")
async def admin_setup(db: Session = Depends(get_db)):
    try:
        # Check if admin already exists
        admin = db.query(User).filter(User.is_admin == True).first()
        if admin:
            return {"message": "Admin already exists", "username": admin.username}
        
        # Create admin user
        from app.auth import get_password_hash
        hashed = get_password_hash("Admin123!")
        
        admin_user = User(
            username="admin",
            email="admin@dreamhomes.co.ke",
            full_name="Site Administrator",
            hashed_password=hashed,
            is_active=True,
            is_admin=True
        )
        
        db.add(admin_user)
        db.commit()
        
        return {
            "message": "Admin user created successfully",
            "username": "admin",
            "password": "Admin123!"
        }
    except Exception as e:
        print(f"Admin setup error: {e}")
        return {"error": str(e)}
from app.email_utils import email_service
from app.google_auth import oauth, get_google_user_info
from authlib.integrations.starlette_client import OAuthError
import secrets
from datetime import timedelta

# Google Login Routes
@app.get('/login/google')
async def google_login(request: Request):
    """Redirect to Google login"""
    redirect_uri = request.url_for('google_callback')
    return await oauth.google.authorize_redirect(request, redirect_uri)

@app.get('/auth/google/callback')
async def google_callback(request: Request, db: Session = Depends(get_db)):
    """Handle Google OAuth callback"""
    try:
        user_info = await get_google_user_info(request)
        
        if not user_info['verified']:
            return RedirectResponse(url='/login?error=Email%20not%20verified%20with%20Google')
        
        # Check if user exists
        user = db.query(User).filter(User.email == user_info['email']).first()
        
        if not user:
            # Create new user
            random_password = secrets.token_urlsafe(16)
            from app.password_utils import hash_password
            
            user = User(
                username=user_info['email'].split('@')[0],
                email=user_info['email'],
                full_name=user_info['name'],
                hashed_password=hash_password(random_password),
                is_active=True,
                is_admin=False
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            
            # Send welcome email
            await email_service.send_welcome_email(user.email, user.full_name)
        
        # Create access token
        access_token = create_access_token(
            data={"sub": user.username},
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        # Set cookie and redirect
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(
            key="access_token", 
            value=access_token, 
            httponly=True,
            max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            secure=False,  # Set to True in production with HTTPS
            samesite='lax'
        )
        return response
        
    except Exception as e:
        print(f"Google callback error: {e}")
        return RedirectResponse(url='/login?error=Google%20login%20failed')

# Email verification
@app.get('/verify-email/{token}')
async def verify_email(token: str, db: Session = Depends(get_db)):
    """Verify user email with token"""
    try:
        from jose import JWTError, jwt
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("email")
        
        if not email:
            return RedirectResponse(url='/login?error=Invalid%20verification%20link')
        
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.is_active = True
            db.commit()
            return RedirectResponse(url='/login?success=Email%20verified%20successfully')
        
    except JWTError:
        return RedirectResponse(url='/login?error=Invalid%20or%20expired%20verification%20link')

# Resend verification email
@app.post('/resend-verification')
async def resend_verification(email: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if user and not user.is_active:
        # Create verification token
        verification_token = create_access_token(
            data={"email": user.email},
            expires_delta=timedelta(hours=24)
        )
        
        # Send verification email
        verification_link = f"{os.getenv('SITE_URL', 'http://localhost:8000')}/verify-email/{verification_token}"
        
        # You would send email here
        # await email_service.send_verification_email(user.email, verification_token, user.full_name)
        
        return {"message": "Verification email sent"}
    
    return {"message": "If account exists, verification email sent"}

# Request password reset
@app.post('/forgot-password')
async def forgot_password(
    request: Request,
    email: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == email).first()
    
    if user:
        # Create reset token
        reset_token = create_access_token(
            data={"email": user.email, "type": "password_reset"},
            expires_delta=timedelta(hours=1)
        )
        
        # Send reset email
        await email_service.send_password_reset(user.email, reset_token, user.full_name)
        print(f"Password reset email sent to {email}")
    
    # Always return success (don't reveal if email exists)
    return RedirectResponse(
        url="/login?success=If%20an%20account%20exists%2C%20you%20will%20receive%20a%20password%20reset%20link",
        status_code=303
    )

# Reset password form
@app.get('/reset-password/{token}', response_class=HTMLResponse)
async def reset_password_form(request: Request, token: str):
    try:
        from jose import JWTError, jwt
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("email")
        
        if not email or payload.get("type") != "password_reset":
            return RedirectResponse(url='/login?error=Invalid%20reset%20link')
        
        return templates.TemplateResponse(
            "reset_password.html",
            {"request": request, "token": token, "email": email}
        )
    except JWTError:
        return RedirectResponse(url='/login?error=Invalid%20or%20expired%20reset%20link')

# Process password reset
@app.post('/reset-password/{token}')
async def reset_password(
    token: str,
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    if password != confirm_password:
        return RedirectResponse(
            url=f"/reset-password/{token}?error=Passwords%20do%20not%20match",
            status_code=303
        )
    
    try:
        from jose import JWTError, jwt
        from app.password_utils import hash_password
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("email")
        
        if not email or payload.get("type") != "password_reset":
            return RedirectResponse(url='/login?error=Invalid%20reset%20link')
        
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.hashed_password = hash_password(password)
            db.commit()
            return RedirectResponse(
                url="/login?success=Password%20reset%20successfully",
                status_code=303
            )
        
    except JWTError:
        return RedirectResponse(url='/login?error=Invalid%20or%20expired%20reset%20link')
# Admin Properties Page
@app.get("/admin/properties", response_class=HTMLResponse)
async def admin_properties_page(request: Request, db: Session = Depends(get_db)):
    # Check if user is admin
    is_admin = await check_admin(request, db)
    if not is_admin:
        return RedirectResponse(url="/login?error=Admin%20access%20required")
    
    return templates.TemplateResponse("admin/properties.html", {"request": request})

# Get all properties for admin
@app.get("/api/admin/properties")
async def admin_get_properties(
    request: Request,
    db: Session = Depends(get_db)
):
    # Check if user is admin
    is_admin = await check_admin(request, db)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    properties = db.query(Property).all()
    return [
        {
            "id": p.id,
            "title": p.title,
            "price": p.price,
            "price_value": p.price_value,
            "location": p.location,
            "bedrooms": p.bedrooms,
            "bathrooms": p.bathrooms,
            "size": p.size,
            "property_type": p.property_type,
            "image": p.image,
            "description": p.description,
            "featured": p.featured
        }
        for p in properties
    ]

# Get single property for editing
@app.get("/api/admin/properties/{property_id}")
async def admin_get_property(
    property_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    is_admin = await check_admin(request, db)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    property = db.query(Property).filter(Property.id == property_id).first()
    if not property:
        raise HTTPException(status_code=404, detail="Property not found")
    
    return {
        "id": property.id,
        "title": property.title,
        "price": property.price,
        "price_value": property.price_value,
        "location": property.location,
        "bedrooms": property.bedrooms,
        "bathrooms": property.bathrooms,
        "size": property.size,
        "size_value": property.size_value,
        "property_type": property.property_type,
        "image": property.image,
        "description": property.description,
        "featured": property.featured
    }

# Save property (create or update)
@app.post("/api/admin/properties/save")
async def admin_save_property(
    request: Request,
    id: str = Form(""),
    title: str = Form(...),
    price: str = Form(...),
    price_value: float = Form(...),
    location: str = Form(...),
    bedrooms: int = Form(...),
    bathrooms: int = Form(...),
    size: str = Form(""),
    property_type: str = Form("Villa"),
    featured: bool = Form(False),
    description: str = Form(""),
    image_url: str = Form(""),
    image: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    # Check if user is admin
    is_admin = await check_admin(request, db)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Handle image upload
    final_image_url = image_url
    if image and image.filename:
        from app.image_utils import save_upload_image
        result = await save_upload_image(image)
        if result['success']:
            final_image_url = result['original_url']
    
    if id and id.isdigit():
        # Update existing property
        property = db.query(Property).filter(Property.id == int(id)).first()
        if property:
            property.title = title
            property.price = price
            property.price_value = price_value
            property.location = location
            property.bedrooms = bedrooms
            property.bathrooms = bathrooms
            property.size = size
            property.property_type = property_type
            property.description = description
            property.featured = featured
            if final_image_url:
                property.image = final_image_url
    else:
        # Create new property
        property = Property(
            title=title,
            price=price,
            price_value=price_value,
            location=location,
            bedrooms=bedrooms,
            bathrooms=bathrooms,
            size=size,
            property_type=property_type,
            image=final_image_url,
            description=description,
            featured=featured
        )
        db.add(property)
    
    db.commit()
    return {"success": True}

# Delete property
@app.delete("/api/admin/properties/{property_id}")
async def admin_delete_property(
    property_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    is_admin = await check_admin(request, db)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    property = db.query(Property).filter(Property.id == property_id).first()
    if property:
        db.delete(property)
        db.commit()
        return {"success": True}
    
    return {"success": False, "error": "Property not found"}
# Admin dashboard
@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    # Check if user is admin
    token = request.cookies.get("access_token")
    if not token:
        return RedirectResponse(url="/login?error=Admin%20access%20required")
    
    try:
        from jose import jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return RedirectResponse(url="/login?error=Admin%20access%20required")
        
        user = db.query(User).filter(User.username == username).first()
        if not user or not user.is_admin:
            return RedirectResponse(url="/login?error=Admin%20access%20required")
        
        return templates.TemplateResponse("admin/dashboard.html", {"request": request})
    except:
        return RedirectResponse(url="/login?error=Admin%20access%20required")

# Admin add property page
@app.get("/admin/add-property", response_class=HTMLResponse)
async def admin_add_property_page(request: Request, db: Session = Depends(get_db)):
    # Check if user is admin
    token = request.cookies.get("access_token")
    if not token:
        return RedirectResponse(url="/login?error=Admin%20access%20required")
    
    try:
        from jose import jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return RedirectResponse(url="/login?error=Admin%20access%20required")
        
        user = db.query(User).filter(User.username == username).first()
        if not user or not user.is_admin:
            return RedirectResponse(url="/login?error=Admin%20access%20required")
        
        return templates.TemplateResponse("admin/add-property.html", {"request": request})
    except:
        return RedirectResponse(url="/login?error=Admin%20access%20required")

# API: Get users count
@app.get("/api/admin/users/count")
async def admin_users_count(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if not token:
        return {"count": 0}
    
    try:
        from jose import jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return {"count": 0}
        
        user = db.query(User).filter(User.username == username).first()
        if not user or not user.is_admin:
            return {"count": 0}
        
        count = db.query(User).count()
        return {"count": count}
    except:
        return {"count": 0}
# Simple admin check route
@app.get("/test-admin")
async def test_admin(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if not token:
        return {"status": "no token"}
    
    try:
        from jose import jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        
        user = db.query(User).filter(User.username == username).first()
        
        return {
            "status": "ok",
            "username": username,
            "is_admin": user.is_admin if user else False,
            "user_exists": user is not None
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}
# Admin users page
@app.get("/admin/users", response_class=HTMLResponse)
async def admin_users_page(request: Request, db: Session = Depends(get_db)):
    # Check if user is admin
    token = request.cookies.get("access_token")
    if not token:
        return RedirectResponse(url="/login?error=Admin%20access%20required")
    
    try:
        from jose import jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return RedirectResponse(url="/login?error=Admin%20access%20required")
        
        user = db.query(User).filter(User.username == username).first()
        if not user or not user.is_admin:
            return RedirectResponse(url="/login?error=Admin%20access%20required")
        
        return templates.TemplateResponse("admin/users.html", {"request": request})
    except:
        return RedirectResponse(url="/login?error=Admin%20access%20required")

# API: Get all users for admin
@app.get("/api/admin/users")
async def admin_get_users(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if not token:
        return {"users": [], "total": 0, "active": 0, "admins": 0}
    
    try:
        from jose import jwt
        from app.auth import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return {"users": [], "total": 0, "active": 0, "admins": 0}
        
        admin_user = db.query(User).filter(User.username == username).first()
        if not admin_user or not admin_user.is_admin:
            return {"users": [], "total": 0, "active": 0, "admins": 0}
        
        users = db.query(User).all()
        
        return {
            "users": [
                {
                    "id": u.id,
                    "username": u.username,
                    "email": u.email,
                    "full_name": u.full_name,
                    "is_admin": u.is_admin,
                    "is_active": u.is_active
                }
                for u in users
            ],
            "total": len(users),
            "active": len([u for u in users if u.is_active]),
            "admins": len([u for u in users if u.is_admin])
        }
    except Exception as e:
        print(f"Error loading users: {e}")
        return {"users": [], "total": 0, "active": 0, "admins": 0}

