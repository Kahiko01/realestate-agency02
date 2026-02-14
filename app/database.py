from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os
from datetime import datetime

# Force SQLite for development
DATABASE_URL = "sqlite:///./dreamhomes.db"

# Create engine specifically for SQLite
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # SQLite needs this
)

# Create session local
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

# Property Model
class Property(Base):
    __tablename__ = "properties"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    price = Column(String)
    price_value = Column(Float)  # For sorting/filtering
    location = Column(String, index=True)
    bedrooms = Column(Integer)
    bathrooms = Column(Integer)
    size = Column(String)
    size_value = Column(Float)  # For sorting
    property_type = Column(String)
    image = Column(String)
    description = Column(Text)
    featured = Column(Boolean, default=False)

# Testimonial Model
class Testimonial(Base):
    __tablename__ = "testimonials"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    location = Column(String)
    text = Column(Text)
    rating = Column(Integer)

# Package Model
class Package(Base):
    __tablename__ = "packages"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    price = Column(String)
    price_value = Column(Float)
    features = Column(Text)  # Store as JSON string
    popular = Column(Boolean, default=False)

# User Model
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    full_name = Column(String)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(String, default=datetime.utcnow().isoformat())

# Saved Properties Model
class SavedProperty(Base):
    __tablename__ = "saved_properties"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    property_id = Column(Integer, ForeignKey("properties.id"))
    saved_at = Column(String, default=datetime.utcnow().isoformat())
    
    user = relationship("User")
    property = relationship("Property")

# Create tables
def init_db():
    Base.metadata.create_all(bind=engine)
    
# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
