# HomeFind API Contract

## Common rules

- Base path: `/api`
- Auth: JWT in the `Authorization` header as `Bearer <token>`.
- Error format:
  - `HTTPException` responses: `{ "detail": "..." }`
  - 422 validation responses: a list of validation objects from FastAPI
- CORS: configured for the Vite frontend on `localhost` and `127.0.0.1` on local development ports.
- Health check: `GET /api/health` does not require auth or a seeded database.

## Endpoint catalog

| Method | Path | Auth | Request | Response | Errors |
|---|---|---:|---|---|---|
| GET | `/api/health` | No | None | `{ "detail": "ok" }` | none |
| POST | `/api/subscribe` | No | `email`, `topic` | `{ "detail": "..." }` | 422 |
| POST | `/api/auth/register` | No | `full_name`, `email`, `password` | `TokenOut` | 409, 422 |
| POST | `/api/auth/login` | No | `email`, `password` | `TokenOut` | 401, 422 |
| GET | `/api/auth/me` | Yes | None | `UserOut` | 401 |
| GET | `/api/properties` | No | `q`, `listing_type`, `category`, `min_price`, `max_price`, `beds`, `baths`, `home_type`, `sort`, `page`, `page_size` | `PropertyPage` | 422 |
| GET | `/api/properties/{property_id}` | No | path param `property_id` | `PropertyOut` | 404 |
| GET | `/api/properties/trending` | Optional | `limit` | `PropertyOut[]` | 422 |
| GET | `/api/properties/recommended` | Optional | `limit` | `PropertyOut[]` | 422 |
| GET | `/api/properties/categories` | No | None | `CategoryOut[]` | none |
| GET | `/api/properties/suggestions` | No | `q` | `SuggestionOut[]` | 422 |
| GET | `/api/favorites` | Yes | None | `PropertyOut[]` | 401 |
| GET | `/api/favorites/ids` | Yes | None | `int[]` | 401 |
| PUT | `/api/favorites/{property_id}` | Yes | path param `property_id` | 204 No Content | 401, 404 |
| DELETE | `/api/favorites/{property_id}` | Yes | path param `property_id` | 204 No Content | 401 |
| GET | `/api/agents` | No | `limit` | `AgentOut[]` | 422 |
| GET | `/api/agents/{agent_id}` | No | path param `agent_id` | `AgentOut` | 404 |
| POST | `/api/agents/{agent_id}/contact` | Optional | `name`, `email`, `phone`, `message`, `property_id` | `LeadOut` | 404, 422 |
| GET | `/api/neighborhoods` | No | `q`, `limit` | `NeighborhoodOut[]` | 422 |
| GET | `/api/neighborhoods/{zip_code}` | No | path param `zip_code` | `NeighborhoodOut` | 404 |
| GET | `/api/mortgage/rates` | No | None | `RatesOut` | none |
| POST | `/api/mortgage/calculate` | No | `MortgageCalcIn` | `MortgageCalcOut` | 422 |
| POST | `/api/mortgage/affordability` | No | `AffordabilityIn` | `AffordabilityOut` | 422 |
| POST | `/api/mortgage/pre-approval` | Optional | `PreApprovalIn` | `PreApprovalOut` | 422 |

## Query contract for GET /api/properties

Supported query parameters:

- `q`: free-text search (address, city, state or ZIP)
- `listing_type`: `buy | rent | sold`
- `category`: values such as `new-listings`, `open-houses`, `price-reduced`, `recently-sold`, `new-construction`, `foreclosures`
- `min_price`: integer, >= 0
- `max_price`: integer, >= 0
- `beds`: integer, >= 0
- `baths`: float, >= 0
- `home_type`: comma-separated string like `house,condo`
- `sort`: `newest | price_asc | price_desc | sqft_desc`
- `page`: integer, >= 1
- `page_size`: integer, 1..50

## Response shapes

### Auth

`TokenOut`:

```json
{
  "access_token": "...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "full_name": "Jane Doe"
  }
}
```

### Property listing page

`PropertyPage`:

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 12,
  "pages": 1
}
```

### Mortgage calculation

`MortgageCalcOut` includes an optional `schedule` array when `include_schedule` is requested.

## Notes

- The fixed property routes (`/api/properties/trending`, `/api/properties/recommended`, `/api/properties/categories`, `/api/properties/suggestions`) are registered before `/api/properties/{property_id}` to avoid path shadowing.
- `GET /api/health` is intentionally independent from auth and DB seeding.
- `LeadOut`, `PreApprovalOut`, and `Message` are backend contracts that are not yet represented in the frontend `types.ts` file.
