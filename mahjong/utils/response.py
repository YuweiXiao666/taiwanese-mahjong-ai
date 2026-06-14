from starlette.responses import JSONResponse

def success_response(msg, data=None, status_code=200):
    response = {
        "status": "success",
        "message": msg,
    }
    if data: response["data"] = data
    return JSONResponse(response, status_code=status_code)

def error_response(msg, status_code=400, errors=None):
    response = {
        "status": "error",
        "message": msg,
    }
    if errors: response["errors"] = errors
    return JSONResponse(response, status_code=status_code)
