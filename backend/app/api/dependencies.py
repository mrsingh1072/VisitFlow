from typing import Annotated
from fastapi import Depends, Query
from sqlalchemy.orm import Session
from app.api.auth import authenticated_db

DbSession = Annotated[Session, Depends(authenticated_db)]

class Pagination:
    def __init__(self, page: int = Query(1, ge=1, le=100000),
                 page_size: int = Query(20, ge=1, le=100)):
        self.page, self.page_size = page, page_size

Page = Annotated[Pagination, Depends()]
