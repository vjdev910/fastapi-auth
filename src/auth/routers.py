from fastapi import APIRouter, Depends, status, HTTPException
# from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.ext.asyncio import AsyncSession     # <-- FIX
from src.auth.schemas import UserCreateModel, UserModel, UserLoginModel
from src.db.connect import SessionDep
from src.auth.service import UserService
from src.db.redis import add_jti_to_blocklist

from .dependencies import AccessTokenBearer, RefreshTokenBearer
from src.auth.utils import (
    verify_password,
    create_access_token,
)
from datetime import timedelta, datetime
from fastapi.responses import JSONResponse
from src.errors import UserAlreadyExists, UserNotFound, InvalidCredentials, InvalidToken


auth_router = APIRouter()
user_service = UserService()
access_token_bearer = AccessTokenBearer()

REFRESH_TOKEN_EXPIRY = 2



@auth_router.get("/auth", 
                 status_code=status.HTTP_200_OK)
async def check_route(user_details=Depends(access_token_bearer)):
    return {"status": "ok"}

@auth_router.post("/signup", response_model=UserModel, status_code=status.HTTP_201_CREATED)
async def create_user_account(session:SessionDep, user_data: UserCreateModel):
    email_exists = await user_service.user_exists(user_data.email, session)

    if email_exists:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "message": "User with this email already exists",
                "error_code": "user_exists",
            })
    
    new_user = await user_service.create_user(user_data, session)
    return new_user


@auth_router.post("/login")
async def login_users(
    session:SessionDep, login_data: UserLoginModel
):
    email = login_data.email
    password = login_data.password    

    user = await user_service.get_user_by_email(email, session)

    if user is not None:
        password_valid = verify_password(password, user.password_hash)

        if password_valid:
            access_token = create_access_token(
                user_data={
                    "email": user.email,
                    "user_uid": str(user.uid),
                    "role": user.role,
                }
            )

            refresh_token = create_access_token(
                user_data={"email": user.email, "user_uid": str(user.uid)},
                refresh=True,
                expiry=timedelta(days=REFRESH_TOKEN_EXPIRY),
            )

            return JSONResponse(
                content={
                    "message": "Login successful",
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "token_type": "Bearer",
                    "user": {"email": user.email, "uid": str(user.uid)},
                }
            )
        
    raise HTTPException(status_code=401, detail="Invalid Credentials")
    # raise InvalidCredentials()


@auth_router.get("/refresh_token")
async def get_new_access_token(token_details: dict = Depends(RefreshTokenBearer())):
    expiry_timestamp = token_details["exp"]

    if datetime.fromtimestamp(expiry_timestamp) > datetime.now():
        new_access_token = create_access_token(user_data=token_details["user"])

        return JSONResponse(content={"access_token": new_access_token})

    raise InvalidToken



@auth_router.get("/logout")
async def revoke_token(token_details: dict = Depends(AccessTokenBearer())):
    jti = token_details["jti"]

    await add_jti_to_blocklist(jti)

    return JSONResponse(
        content={"message": "Logged Out Successfully"}, status_code=status.HTTP_200_OK
    )