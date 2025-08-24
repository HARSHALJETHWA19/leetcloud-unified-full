
from sqlalchemy import Column, String, DateTime, Integer
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()

class Attempt(Base):
    __tablename__ = "attempts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    lab_id = Column(String, nullable=False)
    status = Column(String, default="created")
    container_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
