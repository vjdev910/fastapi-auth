
from src.config import settings as Config
from redis.asyncio import Redis
JTI_EXPIRY = 3600

# token_blocklist = Redis(host="localhost", port=6379, db=0)
token_blocklist = Redis(host="localhost", port=6379, db=0)


async def add_jti_to_blocklist(jti: str) -> None:
    await token_blocklist.set(name=jti, value="", ex=JTI_EXPIRY)


async def token_in_blocklist(jti: str) -> bool:
    jti = await token_blocklist.get(jti)

    return jti is not None