from sqlalchemy import Column, DateTime, Integer, Text, func

from .base import Base


class SearchAnalytics(Base):
    __tablename__ = "search_analytics"

    id = Column(Integer, primary_key=True, index=True)
    query = Column(Text, nullable=False)
    result_count = Column(Integer, nullable=False, default=0)
    latency_ms = Column(Integer, nullable=False, default=0)
    event_time = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
