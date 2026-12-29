from fastapi import FastAPI, Request, status
from pydantic import BaseModel, ConfigDict, Field
import logging
from typing import Any
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse




logger = logging.getLogger("product_inventory")
app = FastAPI(title="Product Inventory API", version="0.3.0")





# Temporary in-memory "database" (just a Python list)
products: list[dict] = [
    {"id": 1, "name": "Mechanical Keyboard", "price": 75.0, "cost_price":60.0, "stock": 10},
    {"id": 2, "name": "Wireless Mouse", "price": 35.0, "cost_price":30.0, "stock": 25},
]




# SCHEMAS
class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(..., min_length=2, max_length=100, example="Mechanical Keyboard")
    price: float = Field(...,gt=0,description="Price of the product", example=75.0)
    cost_price: float = Field(...,gt=0,description="internal whosale Cost price of the product(hidden from public)", example=50.0)
    stock: int = Field(default=0, ge=0,description="Stock quantity of the product", example=10)

class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str | None = Field(default=None, min_length=2, max_length=100)
    price: float | None = Field(default=None, gt=0)
    cost_price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)

class ProductResponse(BaseModel):
    id: int
    name: str
    price: float
    stock: int

class ProductListResponse(BaseModel):
    total: int
    products: list[ProductResponse]





# STANDARD ERROR CONTRACT & CUSTOM EXCEPTIONS

class AppError(Exception):
    def __init__(
            self,
            message:str,
            error_code:str,
            status_code:int = status.HTTP_400_BAD_REQUEST,
            details:Any = None
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details
        super().__init__(message)

class ProductNotFoundError(AppError):
    def __init__(self, product_id:int):
        super().__init__(
            message=f"Product with ID {product_id} not found",
            error_code="PRODUCT_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"product_id": product_id}
        )

class DuplicateProductError(AppError):
    def __init__(self, name: str):
        super().__init__(
            message=f"A product named '{name}' already exists.",
            error_code="DUPLICATE_PRODUCT",
            status_code=status.HTTP_409_CONFLICT,
            details={"name": name},
        )


class EmptyUpdateError(AppError):
    def __init__(self):
        super().__init__(
            message="No fields provided for update",
            error_code="EMPTY_UPDATE",
            status_code=status.HTTP_400_BAD_REQUEST
        )

def build_error_response(
        status_code:int,
        error_code:str,
        message:str,
        details: Any= None,
) -> JSONResponse:
    """Guarentee every error accross api has exact same JSON format"""
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code":error_code,
                "message":message,
                "details":details,
            }
        },
    )



# GLOBAL EXCEPTION HANDLERS
@app.exception_handler(AppError)
async def app_error_handler(request:Request, exc:AppError) -> JSONResponse:
    return build_error_response(
        status_code=exc.status_code,
        error_code=exc.error_code,
        message=exc.message,
        details=exc.details,
    )

@app.exception_handler(RequestValidationError)
async def validation_error_handler(
        request: Request, exc:RequestValidationError
) -> JSONResponse:
    field_errors = [
        {
            "field":".".join(str(part) for part in err["loc"] if part != "body"),
            "issue":err["msg"],
        }
        for err in exc.errors()
    ]
    return build_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error_code="VALIDATION_ERROR",
        message="Iput validation failed.",
        details=field_errors,
    )

@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request:Request, exc: Exception
) -> JSONResponse:
    # Log full traceback privately on server for engineers
    logger.exception("Unhandled error on %s %s", request.method,request.url.path)

    # return safer responser back to user (never leak internals)
    return build_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code="INTERNAL_SERVER_ERROR",
        message="An unexpected error accured at server. Try again later.",
    )


# 1. Get all products
@app.get("/products", response_model=ProductListResponse, status_code=status.HTTP_200_OK)
def get_products():
    return {"total": len(products), "products": products}

# 2. Get a product by ID
@app.get("/products/{product_id}", response_model=ProductResponse, status_code=status.HTTP_200_OK)
def get_product(product_id: int):
    for product in products:
        if product["id"] == product_id:
            return product
    raise ProductNotFoundError(product_id)


# 3. Create a new product
@app.post("/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate):
    # Prevent duplicate Product names
    if any(p["name"].lower()== payload.name.lower() for p in products):
        raise DuplicateProductError(payload.name)
    
    # Server generates the ID — never trust an ID sent by the client
    next_id = max([product["id"] for product in products], default=0) + 1

    # Converts validated pydantic model into cleasn py dict
    new_product = {"id": next_id, **payload.model_dump()}

    products.append(new_product)
    return new_product

@app.patch("/products/{product_id}", response_model=ProductResponse, status_code=status.HTTP_200_OK)
def update_product(product_id:int, payload:ProductUpdate):
    product = next((p for p in products if p["id"] == product_id), None)
    if not product:
        raise ProductNotFoundError(product_id)

    updates = payload.model_dump(exclude_none=True)  # exclude_none=True drops every key whose value is None
    if not updates:
        raise EmptyUpdateError()

    if "name" in updates:
        duplicate = any(
            p["id"] != product_id and p["name"].lower() == updates["name"].strip().lower()
            for p in products
        )
        if duplicate:
            raise DuplicateProductError(updates["name"])

    product.update(updates)
    return product

@app.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id:int):
    for index, product in enumerate(products):
        if product["id"] ==product_id:
            products.pop(index)
            return None
    raise ProductNotFoundError(product_id)