from app.db.base import Base
from app.db.session import engine
from app.models import ProjectReport

print("Creating tables...")
Base.metadata.create_all(bind=engine)
print("Done.")
