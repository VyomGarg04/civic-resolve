from fastapi import APIRouter

from app.api.v1 import admin_config, analytics, auth, complaints, duplicates, notifications, officer, staff, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(complaints.router)
api_router.include_router(duplicates.router)
api_router.include_router(officer.router)
api_router.include_router(staff.router)
api_router.include_router(admin_config.router)
api_router.include_router(analytics.router)
api_router.include_router(notifications.router)
