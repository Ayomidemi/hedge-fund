from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import AuthenticatedUser, require_authenticated_user
from app.db.session import get_session
from app.services.fx import Desk, Entry, Execution, Mode, execute, overview, set_mode

router = APIRouter(prefix="/fx")
User = Annotated[AuthenticatedUser, Depends(require_authenticated_user)]
Session = Annotated[AsyncSession, Depends(get_session)]


@router.get("")
async def desk(session: Session, user: User) -> Desk:
    return await overview(session, user.id)


@router.post("/mode")
async def change_mode(request: Mode, session: Session, user: User) -> Desk:
    return await set_mode(session, user.id, request.mode)


@router.post("/positions")
async def open_position(request: Entry, session: Session, user: User) -> Desk:
    return await execute(session, user.id, request)


@router.post("/positions/{trade_id}/close")
async def close_position(trade_id: UUID, request: Execution, session: Session, user: User) -> Desk:
    return await execute(session, user.id, request, trade_id)


@router.get("/practice")
async def practice(session: Session, user: User):
    from app.services.fx_practice import overview as practice_overview

    return await practice_overview(session, user.id)
