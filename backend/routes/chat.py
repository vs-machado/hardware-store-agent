"""Serve grounded counter chat for authenticated store staff."""

from fastapi import APIRouter, Depends, HTTPException, Response

from backend.routes.auth import require_user
from backend.schemas.chat import ChatRequest, ChatResponse
from backend.services.chat import ChatUnavailable, answer

router = APIRouter(prefix="/api", tags=["chat"], dependencies=[Depends(require_user)])


@router.post("/chat")
def counter_chat(request: ChatRequest, response: Response) -> ChatResponse:
    """Look up available products or request the details needed to recommend one."""
    response.headers["Cache-Control"] = "no-store"
    try:
        return answer(request)
    except ChatUnavailable as exc:
        raise HTTPException(
            503, "A busca no estoque está indisponível no momento."
        ) from exc
