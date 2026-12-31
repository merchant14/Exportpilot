from fastapi import APIRouter

from exportpilot.api.v1.endpoints import companies, contacts


api_router = APIRouter()

api_router.include_router(companies.router)
api_router.include_router(contacts.router)