import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, init_db, Property, Testimonial, Package, User
from app.password_utils import hash_password as get_password_hash
import json

def seed_data():
    # Initialize database
    init_db()
    
    # Create session
    db = SessionLocal()
    
    # Check if data already exists
    if db.query(Property).count() > 0:
        print("Database already has data, skipping seed")
        return
    
    # Add properties
    properties = [
        Property(
            title="Modern 4-Bedroom Villa",
            price="KES 12.5M",
            price_value=12500000,
            location="Karen, Nairobi",
            bedrooms=4,
            bathrooms=3,
            size="250 sqm",
            size_value=250,
            property_type="Villa",
            image="https://images.unsplash.com/photo-1600585154340-be6161a56a0c?w=600",
            description="Beautiful modern villa with garden view",
            featured=True
        ),
        Property(
            title="Contemporary 3-Bedroom",
            price="KES 8.2M",
            price_value=8200000,
            location="Kilimani, Nairobi",
            bedrooms=3,
            bathrooms=2,
            size="180 sqm",
            size_value=180,
            property_type="Apartment",
            image="https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?w=600",
            description="Stylish apartment in secure compound",
            featured=True
        ),
        Property(
            title="Luxury 5-Bedroom Mansion",
            price="KES 25.0M",
            price_value=25000000,
            location="Runda, Nairobi",
            bedrooms=5,
            bathrooms=4,
            size="400 sqm",
            size_value=400,
            property_type="Mansion",
            image="https://images.unsplash.com/photo-1600585154526-990dced4db0d?w=600",
            description="Executive home with swimming pool",
            featured=True
        )
    ]
    
    for prop in properties:
        db.add(prop)
    
    # Add testimonials
    testimonials = [
        Testimonial(
            name="John Mwangi",
            location="Karen",
            text="Dream Homes built our family home exactly as promised. Quality workmanship and on time!",
            rating=5
        ),
        Testimonial(
            name="Sarah Wanjiku",
            location="Kilimani",
            text="The team was professional throughout. Transparent pricing and excellent communication.",
            rating=5
        ),
        Testimonial(
            name="David Omondi",
            location="Runda",
            text="From design to completion, they exceeded our expectations. Highly recommended!",
            rating=5
        )
    ]
    
    for test in testimonials:
        db.add(test)
    
    # Add packages
    packages = [
        Package(
            name="Basic",
            price="KES 3.5M",
            price_value=3500000,
            features=json.dumps([
                "3 Bedrooms",
                "2 Bathrooms",
                "Standard finishes",
                "150 sqm",
                "6 months build time"
            ]),
            popular=False
        ),
        Package(
            name="Standard",
            price="KES 5.2M",
            price_value=5200000,
            features=json.dumps([
                "4 Bedrooms",
                "3 Bathrooms",
                "Modern finishes",
                "200 sqm",
                "Ceramic tiles",
                "8 months build time"
            ]),
            popular=True
        ),
        Package(
            name="Premium",
            price="KES 8.5M",
            price_value=8500000,
            features=json.dumps([
                "5 Bedrooms",
                "4 Bathrooms",
                "Luxury finishes",
                "300 sqm",
                "Smart home features",
                "Landscaped garden",
                "12 months build time"
            ]),
            popular=False
        )
    ]
    
    for pkg in packages:
        db.add(pkg)
    
    # Add a test user with a shorter password to avoid bcrypt issues
    print("Creating test user...")
    try:
        test_user = User(
            username="testuser",
            email="test@example.com",
            full_name="Test User",
            hashed_password=get_password_hash("pass123"),  # Shorter password
            is_active=True,
            is_admin=False
        )
        db.add(test_user)
        print("Test user created successfully")
    except Exception as e:
        print(f"Error creating user: {e}")
    
    # Commit all
    db.commit()
    print("✅ Database seeded successfully!")
    print("Test user created: username='testuser', password='pass123'")
    
if __name__ == "__main__":
    seed_data()

