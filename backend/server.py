from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
import jwt
from emergentintegrations.llm.chat import LlmChat, UserMessage
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'default_secret_key')
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours

# Security
security = HTTPBearer()

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# ===== MODELS =====

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    business_name: str
    password: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserRegister(BaseModel):
    email: EmailStr
    name: str
    business_name: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    business_name: str

class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    sku: str
    category: str
    quantity: int
    reorder_level: int
    price: float
    user_id: str
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ProductCreate(BaseModel):
    name: str
    sku: str
    category: str
    quantity: int
    reorder_level: int = 10
    price: float

class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    product_name: str
    type: str  # 'sale' or 'purchase'
    quantity: int
    amount: float
    user_id: str
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TransactionCreate(BaseModel):
    product_id: str
    type: str
    quantity: int

class Review(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    product_name: str
    rating: int  # 1-5
    comment: str
    user_id: str
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ReviewCreate(BaseModel):
    product_id: str
    rating: int
    comment: str

class RiskAssessment(BaseModel):
    product_id: str
    product_name: str
    risk_score: float  # 0-10
    analysis: str
    factors: List[str]

class SalesForecast(BaseModel):
    product_id: str
    product_name: str
    current_sales: int
    predicted_sales: int
    forecast_period: str
    insights: str

# ===== HELPER FUNCTIONS =====

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {"id": user_id, "email": payload.get("email")}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def prepare_for_mongo(data):
    if isinstance(data.get('created_at'), datetime):
        data['created_at'] = data['created_at'].isoformat()
    if isinstance(data.get('last_updated'), datetime):
        data['last_updated'] = data['last_updated'].isoformat()
    if isinstance(data.get('date'), datetime):
        data['date'] = data['date'].isoformat()
    return data

def parse_from_mongo(item):
    if isinstance(item.get('created_at'), str):
        item['created_at'] = datetime.fromisoformat(item['created_at'])
    if isinstance(item.get('last_updated'), str):
        item['last_updated'] = datetime.fromisoformat(item['last_updated'])
    if isinstance(item.get('date'), str):
        item['date'] = datetime.fromisoformat(item['date'])
    return item

# ===== AUTH ENDPOINTS =====

@api_router.post("/auth/register", response_model=UserResponse)
async def register(user_data: UserRegister):
    # Check if user exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = User(
        email=user_data.email,
        name=user_data.name,
        business_name=user_data.business_name,
        password=hash_password(user_data.password)
    )
    
    doc = prepare_for_mongo(user.model_dump())
    await db.users.insert_one(doc)
    
    return UserResponse(id=user.id, email=user.email, name=user.name, business_name=user.business_name)

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user['password']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_access_token({"sub": user['id'], "email": user['email']})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user['id'],
            "email": user['email'],
            "name": user['name'],
            "business_name": user['business_name']
        }
    }

@api_router.get("/auth/profile", response_model=UserResponse)
async def get_profile(current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user['id']})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(id=user['id'], email=user['email'], name=user['name'], business_name=user['business_name'])

# ===== INVENTORY ENDPOINTS =====

@api_router.get("/inventory", response_model=List[Product])
async def get_inventory(current_user: dict = Depends(get_current_user)):
    products = await db.products.find({"user_id": current_user['id']}, {"_id": 0}).to_list(1000)
    return [parse_from_mongo(p) for p in products]

@api_router.post("/inventory", response_model=Product)
async def create_product(product_data: ProductCreate, current_user: dict = Depends(get_current_user)):
    product = Product(
        **product_data.model_dump(),
        user_id=current_user['id']
    )
    doc = prepare_for_mongo(product.model_dump())
    await db.products.insert_one(doc)
    return product

@api_router.put("/inventory/{product_id}", response_model=Product)
async def update_product(product_id: str, product_data: ProductCreate, current_user: dict = Depends(get_current_user)):
    product = await db.products.find_one({"id": product_id, "user_id": current_user['id']})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    updated_product = Product(
        id=product_id,
        **product_data.model_dump(),
        user_id=current_user['id']
    )
    doc = prepare_for_mongo(updated_product.model_dump())
    await db.products.update_one({"id": product_id}, {"$set": doc})
    return updated_product

@api_router.delete("/inventory/{product_id}")
async def delete_product(product_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.products.delete_one({"id": product_id, "user_id": current_user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted successfully"}

@api_router.get("/inventory/alerts")
async def get_low_stock_alerts(current_user: dict = Depends(get_current_user)):
    products = await db.products.find({"user_id": current_user['id']}, {"_id": 0}).to_list(1000)
    alerts = [p for p in products if p['quantity'] <= p['reorder_level']]
    return {"alerts": alerts, "count": len(alerts)}

# ===== TRANSACTION ENDPOINTS =====

@api_router.post("/transactions", response_model=Transaction)
async def create_transaction(trans_data: TransactionCreate, current_user: dict = Depends(get_current_user)):
    # Get product
    product = await db.products.find_one({"id": trans_data.product_id, "user_id": current_user['id']})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Update inventory
    if trans_data.type == "sale":
        new_quantity = product['quantity'] - trans_data.quantity
        if new_quantity < 0:
            raise HTTPException(status_code=400, detail="Insufficient stock")
    else:  # purchase
        new_quantity = product['quantity'] + trans_data.quantity
    
    await db.products.update_one(
        {"id": trans_data.product_id},
        {"$set": {"quantity": new_quantity, "last_updated": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Create transaction
    transaction = Transaction(
        product_id=trans_data.product_id,
        product_name=product['name'],
        type=trans_data.type,
        quantity=trans_data.quantity,
        amount=product['price'] * trans_data.quantity,
        user_id=current_user['id']
    )
    doc = prepare_for_mongo(transaction.model_dump())
    await db.transactions.insert_one(doc)
    return transaction

@api_router.get("/transactions", response_model=List[Transaction])
async def get_transactions(current_user: dict = Depends(get_current_user)):
    transactions = await db.transactions.find({"user_id": current_user['id']}, {"_id": 0}).to_list(1000)
    return [parse_from_mongo(t) for t in transactions]

# ===== SALES FORECAST ENDPOINT =====

@api_router.post("/sales/forecast")
async def forecast_sales(product_id: str, current_user: dict = Depends(get_current_user)):
    # Get product and transactions
    product = await db.products.find_one({"id": product_id, "user_id": current_user['id']})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    transactions = await db.transactions.find({
        "product_id": product_id,
        "type": "sale",
        "user_id": current_user['id']
    }).to_list(1000)
    
    total_sales = sum(t['quantity'] for t in transactions)
    
    # Use AI to generate forecast
    try:
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        chat = LlmChat(
            api_key=api_key,
            session_id=f"forecast_{product_id}",
            system_message="You are a business analytics AI that helps predict sales trends for MSME businesses."
        ).with_model("openai", "gpt-4o-mini")
        
        message = UserMessage(
            text=f"""Analyze this product and predict next month's sales:
            Product: {product['name']}
            Category: {product['category']}
            Current Stock: {product['quantity']}
            Total Historical Sales: {total_sales} units
            Number of Transactions: {len(transactions)}
            
            Provide:
            1. Predicted sales for next month (just the number)
            2. Brief insights (2-3 sentences)
            
            Format: PREDICTED_SALES: [number]\nINSIGHTS: [your insights]"""
        )
        
        response = await chat.send_message(message)
        
        # Parse response
        lines = response.split('\n')
        predicted_sales = total_sales // max(len(transactions), 1) * 2  # Default fallback
        insights = "Based on historical data"
        
        for line in lines:
            if 'PREDICTED_SALES:' in line:
                try:
                    predicted_sales = int(line.split(':')[1].strip())
                except:
                    pass
            elif 'INSIGHTS:' in line:
                insights = line.split(':', 1)[1].strip()
        
        return SalesForecast(
            product_id=product_id,
            product_name=product['name'],
            current_sales=total_sales,
            predicted_sales=predicted_sales,
            forecast_period="Next 30 days",
            insights=insights
        )
    except Exception as e:
        logger.error(f"AI forecast error: {e}")
        # Fallback to simple calculation
        avg_sales = total_sales // max(len(transactions), 1)
        return SalesForecast(
            product_id=product_id,
            product_name=product['name'],
            current_sales=total_sales,
            predicted_sales=avg_sales * 2,
            forecast_period="Next 30 days",
            insights="Based on historical average sales data"
        )

# ===== RISK ASSESSMENT ENDPOINT =====

@api_router.post("/risk/assess", response_model=RiskAssessment)
async def assess_risk(product_id: str, current_user: dict = Depends(get_current_user)):
    # Get product and reviews
    product = await db.products.find_one({"id": product_id, "user_id": current_user['id']})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    reviews = await db.reviews.find({"product_id": product_id}).to_list(1000)
    
    if not reviews:
        return RiskAssessment(
            product_id=product_id,
            product_name=product['name'],
            risk_score=5.0,
            analysis="No reviews available for risk assessment",
            factors=["Insufficient data"]
        )
    
    # Calculate risk based on reviews
    avg_rating = sum(r['rating'] for r in reviews) / len(reviews)
    low_ratings_count = len([r for r in reviews if r['rating'] <= 2])
    
    # Risk score: inverse of rating (5 stars = low risk, 1 star = high risk)
    risk_score = round(10 - (avg_rating * 2), 1)
    
    factors = []
    if avg_rating < 3:
        factors.append("Low average rating")
    if low_ratings_count > len(reviews) * 0.3:
        factors.append("High percentage of negative reviews")
    if product['quantity'] < product['reorder_level']:
        factors.append("Low stock levels")
    if avg_rating >= 4:
        factors.append("Strong customer satisfaction")
    
    analysis = f"Risk score based on {len(reviews)} reviews with average rating {avg_rating:.1f}/5. "
    if risk_score > 6:
        analysis += "High risk - requires immediate attention."
    elif risk_score > 4:
        analysis += "Moderate risk - monitor closely."
    else:
        analysis += "Low risk - product performing well."
    
    return RiskAssessment(
        product_id=product_id,
        product_name=product['name'],
        risk_score=risk_score,
        analysis=analysis,
        factors=factors if factors else ["Standard risk profile"]
    )

# ===== REVIEWS ENDPOINTS =====

@api_router.post("/reviews", response_model=Review)
async def create_review(review_data: ReviewCreate, current_user: dict = Depends(get_current_user)):
    product = await db.products.find_one({"id": review_data.product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    review = Review(
        product_id=review_data.product_id,
        product_name=product['name'],
        rating=review_data.rating,
        comment=review_data.comment,
        user_id=current_user['id']
    )
    doc = prepare_for_mongo(review.model_dump())
    await db.reviews.insert_one(doc)
    return review

@api_router.get("/reviews/{product_id}", response_model=List[Review])
async def get_reviews(product_id: str):
    reviews = await db.reviews.find({"product_id": product_id}, {"_id": 0}).to_list(1000)
    return [parse_from_mongo(r) for r in reviews]

# ===== RECOMMENDATIONS ENDPOINT =====

@api_router.get("/recommendations")
async def get_recommendations(current_user: dict = Depends(get_current_user)):
    # Get user's products and transactions
    products = await db.products.find({"user_id": current_user['id']}).to_list(1000)
    transactions = await db.transactions.find({"user_id": current_user['id']}).to_list(100)
    
    if not products:
        return {"recommendations": ["Add products to your inventory to get personalized recommendations"]}
    
    # Use AI to generate recommendations
    try:
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        chat = LlmChat(
            api_key=api_key,
            session_id=f"recommendations_{current_user['id']}",
            system_message="You are a business advisor for MSME companies, providing actionable inventory and sales recommendations."
        ).with_model("openai", "gpt-4o-mini")
        
        low_stock = [p for p in products if p['quantity'] <= p['reorder_level']]
        high_stock = [p for p in products if p['quantity'] > p['reorder_level'] * 3]
        
        message = UserMessage(
            text=f"""Provide 5 specific business recommendations for this MSME:
            Total Products: {len(products)}
            Low Stock Items: {len(low_stock)}
            High Stock Items: {len(high_stock)}
            Recent Transactions: {len(transactions)}
            
            Format each recommendation as a bullet point. Focus on: inventory optimization, sales strategies, and risk mitigation."""
        )
        
        response = await chat.send_message(message)
        
        # Parse recommendations
        recommendations = [line.strip().lstrip('•-*').strip() for line in response.split('\n') if line.strip() and len(line.strip()) > 10]
        
        return {"recommendations": recommendations[:5] if recommendations else ["Continue monitoring your inventory levels"]}
    except Exception as e:
        logger.error(f"AI recommendations error: {e}")
        # Fallback recommendations
        recommendations = []
        if len([p for p in products if p['quantity'] <= p['reorder_level']]) > 0:
            recommendations.append("Restock low inventory items to avoid stockouts")
        if len(transactions) < 5:
            recommendations.append("Increase transaction recording for better insights")
        recommendations.append("Review product pricing strategy quarterly")
        recommendations.append("Monitor customer reviews for quality improvements")
        return {"recommendations": recommendations}

# ===== DASHBOARD STATS =====

@api_router.get("/dashboard/stats")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    products = await db.products.find({"user_id": current_user['id']}).to_list(1000)
    transactions = await db.transactions.find({"user_id": current_user['id']}).to_list(1000)
    
    total_products = len(products)
    total_value = sum(p['price'] * p['quantity'] for p in products)
    low_stock_count = len([p for p in products if p['quantity'] <= p['reorder_level']])
    total_sales = sum(t['amount'] for t in transactions if t['type'] == 'sale')
    
    return {
        "total_products": total_products,
        "inventory_value": round(total_value, 2),
        "low_stock_alerts": low_stock_count,
        "total_sales": round(total_sales, 2)
    }

# Include router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()