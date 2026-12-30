from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select

from app.api.dependencies import get_current_student, require_csrf
from app.api.schemas import CurrentStudentResponse, DemoSwitchRequest, LoginRequest
from app.config import get_settings
from app.database import SessionLocal
from app.models import Student
from app.rate_limit import ACCOUNT_LOGIN_LIMITER
from app.security import create_session_token, hash_password, verify_password


router = APIRouter(prefix="/api/auth", tags=["authentication"])
_DUMMY_PASSWORD_HASH = hash_password("not-a-real-password")


@router.post("/login", response_model=CurrentStudentResponse)
def login(payload: LoginRequest, response: Response) -> CurrentStudentResponse:
    settings = get_settings()
    if settings.auth_mode != "session" or not settings.auth_session_secret:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="session_auth_disabled"
        )
    raw_login = payload.login_name.strip()
    normalized_login = raw_login.lower()
    retry_after = ACCOUNT_LOGIN_LIMITER.check(
        normalized_login,
        max_attempts=settings.auth_login_max_attempts,
        window_seconds=settings.auth_login_window_seconds,
    )
    if retry_after > 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="login_rate_limited",
            headers={"Retry-After": str(retry_after)},
        )
    with SessionLocal() as db:
        student = db.scalar(
            select(Student).where(Student.login_name == raw_login)
        )
        student_snapshot = (
            (
                student.id,
                student.login_name,
                student.password_hash,
                student.is_active,
                student.session_version,
                getattr(student, "role", "student"),
                getattr(student, "full_name", ""),
            )
            if student is not None
            else None
        )

    # Giải phóng kết nối PostgreSQL TRƯỚC khi chạy scrypt (CPU/RAM nặng) để bão đăng nhập 50 SV không khóa DB pool.
    encoded = (
        student_snapshot[2]
        if student_snapshot is not None and student_snapshot[2]
        else _DUMMY_PASSWORD_HASH
    )
    password_ok = verify_password(payload.password, encoded)
    if student_snapshot is None or not student_snapshot[3] or not password_ok:
        ACCOUNT_LOGIN_LIMITER.record_failure(
            normalized_login,
            window_seconds=settings.auth_login_window_seconds,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid_credentials",
        )
    student_id, login_name, _hash, _active, session_version, _role, _full_name = student_snapshot
    token, csrf_token = create_session_token(
        student_id=student_id,
        secret=settings.auth_session_secret,
        ttl_seconds=settings.auth_session_ttl_seconds,
        session_version=session_version,
    )
    result = CurrentStudentResponse(
        id=student_id,
        login_name=login_name,
        role=student_snapshot[5],
        full_name=student_snapshot[6],
    )

    cookie_options = {
        "secure": settings.auth_cookie_secure,
        "samesite": "lax",
        "max_age": settings.auth_session_ttl_seconds,
        "path": "/",
    }
    response.set_cookie(
        settings.auth_cookie_name, token, httponly=True, **cookie_options
    )
    response.set_cookie(
        settings.auth_csrf_cookie_name, csrf_token, httponly=False, **cookie_options
    )
    return result


@router.get("/me", response_model=CurrentStudentResponse)
def me(student: Student = Depends(get_current_student)) -> CurrentStudentResponse:
    return CurrentStudentResponse(
        id=student.id,
        login_name=student.login_name,
        role=getattr(student, "role", "student"),
        full_name=getattr(student, "full_name", ""),
    )


@router.post("/demo-switch", response_model=CurrentStudentResponse)
def demo_switch(
    payload: DemoSwitchRequest,
    response: Response,
) -> CurrentStudentResponse:
    """Chuyển nhanh tài khoản demo (SV <-> GV) chỉ khi AUTH_MODE=demo."""
    settings = get_settings()
    if settings.auth_mode != "demo":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="demo_switch_disabled"
        )
    target_login = payload.login_name.strip()
    with SessionLocal() as db:
        student = db.scalar(
            select(Student).where(
                Student.login_name == target_login,
                Student.is_active.is_(True),
            )
        )
        if student is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="student_not_registered",
            )
        result = CurrentStudentResponse(
            id=student.id,
            login_name=student.login_name,
            role=getattr(student, "role", "student"),
            full_name=getattr(student, "full_name", ""),
        )
    response.set_cookie(
        "student_login",
        result.login_name,
        httponly=False,
        samesite="lax",
        path="/",
    )
    return result


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    student: Student = Depends(get_current_student),
    _csrf: None = Depends(require_csrf),
) -> Response:
    settings = get_settings()
    if settings.auth_mode != "session":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="session_auth_disabled"
        )
    with SessionLocal.begin() as db:
        persisted = db.get(Student, student.id, with_for_update=True)
        if persisted is not None:
            persisted.session_version += 1
    response.delete_cookie(
        settings.auth_cookie_name,
        path="/",
        secure=settings.auth_cookie_secure,
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(
        settings.auth_csrf_cookie_name,
        path="/",
        secure=settings.auth_cookie_secure,
        httponly=False,
        samesite="lax",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
