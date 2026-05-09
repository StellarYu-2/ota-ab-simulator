from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

router = APIRouter(prefix="/api/v1/simulator", tags=["simulator"])


def _service(request: Request):
    svc = request.app.state.simulator_service
    svc.use_request_base_url(str(request.base_url))
    return svc


@router.get("/status")
def simulator_status(request: Request):
    return _service(request).get_full_status()


@router.post("/connect")
def simulator_connect(request: Request):
    return _service(request).connect()


@router.post("/disconnect")
def simulator_disconnect(request: Request):
    return _service(request).disconnect()


@router.post("/check-update")
def simulator_check_update(request: Request):
    result = _service(request).check_update()
    if not result.get("ok", True):
        raise HTTPException(status_code=409, detail=result.get("message", "device is not connected"))
    return result


@router.post("/upgrade")
def simulator_upgrade(
    request: Request,
    target_slot: str = Query("A", pattern="^[ABab]$"),
    simulate_fail: bool = Query(False),
):
    result = _service(request).upgrade(target_slot=target_slot, simulate_fail=simulate_fail)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("message", "upgrade failed"))
    return result


@router.post("/reset")
def simulator_reset(request: Request):
    result = _service(request).reset()
    if not result.get("ok"):
        raise HTTPException(status_code=409, detail=result.get("message", "device is not connected"))
    return result


@router.get("/logs")
def simulator_logs(request: Request, n: int = Query(50, ge=1, le=500)):
    return _service(request).recent_logs(n=n)
