from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

router = APIRouter(prefix="/api/v1/simulator", tags=["simulator"])


@router.get("/status")
def simulator_status(request: Request):
    svc = request.app.state.simulator_service
    return svc.get_full_status()


@router.post("/check-update")
def simulator_check_update(request: Request):
    svc = request.app.state.simulator_service
    return svc.check_update()


@router.post("/upgrade")
def simulator_upgrade(
    request: Request,
    target_slot: str = Query("A", pattern="^[ABab]$"),
    simulate_fail: bool = Query(False),
):
    svc = request.app.state.simulator_service
    result = svc.upgrade(target_slot=target_slot, simulate_fail=simulate_fail)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("message", "upgrade failed"))
    return result


@router.post("/reset")
def simulator_reset(request: Request):
    svc = request.app.state.simulator_service
    return svc.reset()


@router.get("/logs")
def simulator_logs(request: Request, n: int = Query(50, ge=1, le=500)):
    svc = request.app.state.simulator_service
    entries = svc.recent_logs(n=n)
    return entries
