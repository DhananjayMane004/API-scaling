from fastapi import FastAPI

app = FastAPI()

# Temporary in-memory "database" (just a Python list)
products = [
    {"id": 1, "name": "Mechanical Keyboard", "price": 75.0, "stock": 10},
    {"id": 2, "name": "Wireless Mouse", "price": 35.0, "stock": 25},
]

# 1. Get all products
@app.get("/products")
def get_products():
    return {"products": products}

# 2. Get a product by ID
@app.get("/products/{product_id}")
def get_product(product_id: int):
    for product in products:
        if product["id"] == product_id:
            return {"product": product}
    return {"error": "Product not found"}

# 3. Create a new product
@app.post("/products")
def create_product(product: dict):
    products.append(product)
    return {"message": "Product created successfully", "product": product}