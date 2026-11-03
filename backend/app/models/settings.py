from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Float, Integer
from app.database import Base

class PlatformSettings(Base):
    __tablename__ = "platform_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    commission_percentage: Mapped[float] = mapped_column(Float, default=10.0)
    min_withdrawal_amount: Mapped[float] = mapped_column(Float, default=2000.0)
    base_delivery_fee: Mapped[float] = mapped_column(Float, default=500.0)
    surge_multiplier: Mapped[float] = mapped_column(Float, default=1.0)