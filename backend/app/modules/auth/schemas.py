from pydantic import BaseModel


class AuthStatusOut(BaseModel):
    connected: bool
    configured: bool
    email: str | None = None
    message: str | None = None
