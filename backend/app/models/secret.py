from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, LargeBinary, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class Secret(Base):
    __tablename__ = "secrets"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False)        # ключ секрета
    encrypted_value = Column(LargeBinary, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"))
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="secrets")
    creator = relationship("User")

    __table_args__ = (
        Index("ix_secrets_project_name", "project_id", "name", unique=True),
    )