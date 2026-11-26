from pydantic import BaseModel
from typing import List

class AdminAnalyticsResponse(BaseModel):
    total_revenue: float
    trips_today: int
    total_users: int
    online_riders: int

class AdminUserResponse(BaseModel):
    id: str
    full_name: str
    phone: str = ""
    role: str
    is_active: bool
    created_at: str