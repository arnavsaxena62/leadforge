from sqlalchemy import Column, Integer, String, Float
from db import Base

class Leads(Base):
    __tablename__ = "Leads"

    id = Column(Integer, primary_key = True)
    
    name = Column(String)
    email = Column(String)
    website = Column(String)
    phone_number = Column(String)
    address = Column(String)
    
    reviews_count = Column(Integer)
    reviews_average = Column(Float)
    
    store_shopping = Column(String)
    in_store_pickup = Column(String)
    store_delivery = Column(String)
    place_type = Column(String)
    opens_at = Column(String)
    introduction = Column(String)