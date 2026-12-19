import os
from fastapi import APIRouter, HTTPException
from src.llm.schema import TicketInput, TicketOutput
from src.llm.service import classify, OutputRejected
from src.llm.client import ProviderFailure

router = APIRouter()

@router.post('/triage', response_model=TicketOutput)
def triage(ticket: TicketInput):
    if os.getenv('LLM_ENABLED', 'true').lower() == 'false':
        raise HTTPException(status_code=503, detail='AI classification is disabled.')
    if os.getenv('LLM_STUB', '0') == '1':
        return TicketOutput(category='other', urgency='normal', confidence=0.0, reason='Stub mode: no model call made.')
    try:
        return classify(ticket.text)
    except OutputRejected as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except ProviderFailure as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from None
