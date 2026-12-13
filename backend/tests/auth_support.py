"""Identity setup only for migrated disposable tests; never used by application code."""
from contextlib import asynccontextmanager
from datetime import timedelta
from uuid import uuid4
import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import select
from app.database.session import build_engine
from app.models.auth import User,AuthSession
from app.services.auth import passwords,digest,now
from sqlalchemy.orm import sessionmaker

TEST_PASSWORD="VisitFlow isolated test password 42!"
TEST_HASH=passwords.hash(TEST_PASSWORD)

def token_values(identifier):
    return {"actor_id":identifier,"web_token":"fixture-web-"+identifier.hex+"-isolated",
        "mcp_token":"fixture-mcp-"+identifier.hex+"-isolated"}

def seed_account(factory):
    with factory() as db:
        user=User(id=uuid4(),email="verification@example.com",name="Verification account",password_hash=TEST_HASH)
        db.add(user);db.flush()
        info=token_values(user.id)
        for kind,key in [("web","web_token"),("mcp","mcp_token")]:
            db.add(AuthSession(token_hash=digest(info[key]),user_id=user.id,kind=kind,expires_at=now()+timedelta(days=1)))
        db.commit()
    factory.configure(info=info)
    return info

def fixture_tokens(url):
    engine=build_engine(url)
    try:
        with sessionmaker(bind=engine)() as db:
            user=db.scalar(select(User).where(User.email=="verification@example.com"))
            assert user is not None,"Seed the isolated test account before starting servers"
            return token_values(user.id)
    finally:engine.dispose()

@asynccontextmanager
async def network_client(url,database_url):
    token=fixture_tokens(database_url)["mcp_token"]
    async with httpx2.AsyncClient(headers={"Authorization":"Bearer "+token}) as http:
        async with Client(streamable_http_client(url,http_client=http),raise_exceptions=True) as client:
            yield client
