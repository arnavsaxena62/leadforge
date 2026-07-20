from logging_setup import setup_logging

setup_logging()

from db import Base, engine
from tables import Leads
import discoverer.googlescraper as gs

Base.metadata.create_all(engine)

tags = ["dentist clinic london", "hair salon london", "clinic london"]
places = gs.places_from_tags(tags, 1)
gs.save_to_db(places)