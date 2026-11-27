from fastapi import APIRouter, Depends, HTTPException
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from typing import List, Dict

from database import get_session
from models import Store, Product, ProductStatus
from schemas import ProductCreate, ProductResponse, StoreResponse
from auth import get_current_user_id
import re
import uuid

# Logic extracted from server.py for POST /stores/{id}/products
# We import the router from stores.py to append routes? No, circular import.
# Best strategy: Add this logic TO `routers/stores.py` via edit.
# I will use this tool to append to stores.py 
