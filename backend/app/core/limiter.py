# backend/app/core/limiter.py
from slowapi import Limiter
from slowapi.util import get_remote_address

# Single shared instance — imported by main.py and every router
limiter = Limiter(key_func=get_remote_address)