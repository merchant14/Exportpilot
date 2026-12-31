
from typing import Generic, TypeVar, Type
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from exportpilot.core.database import Base


ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):

    def __init__(self, model: Type[ModelType]):
        self.model = model

    def get_by_id(
        self,
        db: Session,
        record_id: UUID,
    ) -> ModelType | None:
        return db.get(self.model, record_id)

    def get_all(
        self,
        db: Session,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ModelType]:
        statement = (
            select(self.model)
            .offset(offset)
            .limit(limit)
        )

        return list(db.scalars(statement).all())

    def create(
        self,
        db: Session,
        data: dict,
    ) -> ModelType:
        instance = self.model(**data)

        db.add(instance)
        db.flush()
        db.refresh(instance)

        return instance

    def update(
        self,
        db: Session,
        instance: ModelType,
        data: dict,
    ) -> ModelType:
        for key, value in data.items():
            if hasattr(instance, key):
                setattr(instance, key, value)

        db.flush()
        db.refresh(instance)

        return instance

    def delete(
        self,
        db: Session,
        instance: ModelType,
    ) -> None:
        db.delete(instance)
        db.flush()
