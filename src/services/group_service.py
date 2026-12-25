"""Grup ve üye işlemleri."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.errors import ConflictError, NotFoundError
from src.models import Group, Member
from src.schemas import GroupCreate, MemberCreate


def create_group(db: Session, data: GroupCreate) -> Group:
    group = Group(name=data.name, description=data.description)
    db.add(group)
    db.commit()
    return group


def list_groups(db: Session) -> list[Group]:
    return list(db.scalars(select(Group).order_by(Group.id)))


def get_group(db: Session, group_id: int) -> Group:
    group = db.get(Group, group_id)
    if group is None:
        raise NotFoundError(f"Grup {group_id} bulunamadı.")
    return group


def lock_group(db: Session, group_id: int) -> Group:
    """Grup satırını işlem bitene kadar kilitler; aynı gruptaki kayıtlar sırayla işlenir."""
    group = db.scalar(select(Group).where(Group.id == group_id).with_for_update())
    if group is None:
        raise NotFoundError(f"Grup {group_id} bulunamadı.")
    return group


def add_member(db: Session, group_id: int, data: MemberCreate) -> Member:
    group = get_group(db, group_id)
    existing = {member.name.casefold() for member in group.members}
    if data.name.casefold() in existing:
        raise ConflictError(f"'{data.name}' adlı üye bu grupta zaten var.")
    member = Member(group_id=group.id, name=data.name)
    db.add(member)
    db.commit()
    return member


def list_members(db: Session, group_id: int) -> list[Member]:
    return list(get_group(db, group_id).members)