"""Grup ve üye uç noktaları."""

from fastapi import APIRouter

from src.routers.deps import DbSession
from src.schemas import GroupCreate, GroupOut, MemberCreate, MemberOut
from src.services import group_service

router = APIRouter(prefix="/groups", tags=["Gruplar"])


@router.post("", response_model=GroupOut, status_code=201)
def create_group(data: GroupCreate, db: DbSession):
    return group_service.create_group(db, data)


@router.get("", response_model=list[GroupOut])
def list_groups(db: DbSession):
    return group_service.list_groups(db)


@router.get("/{group_id}", response_model=GroupOut)
def get_group(group_id: int, db: DbSession):
    return group_service.get_group(db, group_id)


@router.post("/{group_id}/members", response_model=MemberOut, status_code=201)
def add_member(group_id: int, data: MemberCreate, db: DbSession):
    return group_service.add_member(db, group_id, data)


@router.get("/{group_id}/members", response_model=list[MemberOut])
def list_members(group_id: int, db: DbSession):
    return group_service.list_members(db, group_id)
