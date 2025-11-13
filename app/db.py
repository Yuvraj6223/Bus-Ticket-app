from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# ------------------ MySQL ------------------
DATABASE_URL = "mysql+pymysql://root:yuvrajmysql@localhost:3306/bus_app"

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ------------------ Redis ------------------
from redis.asyncio import Redis

async def get_redis():
    # ✅ No password, default local Redis config
    r = Redis(host="localhost", port=6379, decode_responses=True)
    return r