"""POST /query route: invokes the compiled LangGraph with the session's running state."""

from fastapi import APIRouter

from finsight.api.schemas import QueryRequest, QueryResponse

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    raise NotImplementedError
