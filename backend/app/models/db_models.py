from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from app.db import Base


class ComplaintRecord(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)

    complaint_source = Column(String, nullable=True)
    customer_name = Column(String, nullable=True)

    product_name = Column(String, nullable=True)
    product_strength_grade = Column(String, nullable=True)
    batch_lot_number = Column(String, nullable=True)
    manufacturing_date = Column(String, nullable=True)
    expiry_date = Column(String, nullable=True)
    quantity_affected = Column(String, nullable=True)

    complaint_type = Column(String, nullable=True)
    complaint_date = Column(String, nullable=True)
    complaint_description = Column(Text, nullable=True)

    initial_severity = Column(String, nullable=True)
    priority = Column(String, nullable=True)

    ai_severity = Column(String, nullable=True)
    next_action = Column(Text, nullable=True)
    reasoning = Column(Text, nullable=True)
    suggested_root_cause = Column(Text, nullable=True)
    capa_recommendation = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
