"# API-scaling" 

# Step 1: Data Validation & Schemas
- Create an Input Schema (ProductCreate): Defines only the fields the client is allowed to send, along with exact types and constraints (Field(gt=0)). Notice id is not here—the server generates id, never the client.

- Forbid Extra Fields (extra="forbid"): Rejects unknown keys immediately so attackers cannot smuggle hidden fields into your data.

- Create a Response Schema (ProductResponse): Passed into @app.get(..., response_model=...) to guarantee the exact shape returned to the client and automatically strip out internal fields like cost_price.

