from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="Product Inventory API", version="0.2.0")



# SCHEMAS
class ProductCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True) # Rejects any unexpected extra keys (blocks Mass assignment attacks)
    name: str = Field(..., min_length=2, max_length=100, example="Mechanical Keyboard")
    price: float = Field(...,gt=0,description="Price of the product", example=75.0)
    cost_price: float = Field(...,gt=0,description="internal whosale Cost price of the product(hidden from public)", example=50.0)
    stock: int = Field(default=0, gt=0,description="Stock quantity of the product", example=10)

class ProductResponse(ProductCreate):
    id: int
    name: str
    price: float
    stock: int

class ProductListResponse(BaseModel):
    total: int
    products: list[ProductResponse]



# Temporary in-memory "database" (just a Python list)
products = [
    {"id": 1, "name": "Mechanical Keyboard", "price": 75.0, "stock": 10},
    {"id": 2, "name": "Wireless Mouse", "price": 35.0, "stock": 25},
]



# 1. Get all products
@app.get("/products", response_model=ProductListResponse)
def get_products():
    return {"total": len(products), "products": products}

# 2. Get a product by ID
@app.get("/products/{product_id}", response_model=ProductResponse | dict)
def get_product(product_id: int):
    for product in products:
        if product["id"] == product_id:
            return product
    return {"error": "Product not found"}

# 3. Create a new product
@app.post("/products", response_model=ProductResponse)
def create_product(payload: ProductCreate):
    # Server generates the ID — never trust an ID sent by the client
    next_id = max([product["id"] for product in products], default=0) + 1

    # Converts validated pydantic model into cleasn py dict
    new_product = {"id": next_id, **payload.model_dump()}

    products.append(new_product)
    return new_product