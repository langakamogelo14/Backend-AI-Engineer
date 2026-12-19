from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from src.routes.triage import router

app = FastAPI(title='AI Customer Support Classifier')
app.include_router(router)

@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    errors = [{'field': '.'.join(map(str, e['loc'])), 'message': e['msg']} for e in exc.errors()]
    return JSONResponse(status_code=400, content={'detail': errors})

@app.get('/')
def home():
    return {'status': 'ok', 'docs': '/docs'}
