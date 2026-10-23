"""JWTs must be issued by a trusted identity service, never by API clients."""
from uuid import UUID
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.config import settings

bearer = HTTPBearer(auto_error=False)

def current_buyer(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> UUID:
    if not settings.JWT_SECRET:
        raise HTTPException(503, 'Authentication is not configured')
    if credentials is None:
        raise HTTPException(401, 'Bearer token required', headers={'WWW-Authenticate': 'Bearer'})
    try:
        claims = jwt.decode(credentials.credentials, settings.JWT_SECRET.get_secret_value(),
            algorithms=['HS256'], issuer=settings.JWT_ISSUER, audience=settings.JWT_AUDIENCE,
            options={'require': ['sub', 'exp', 'iss', 'aud']})
        return UUID(claims['sub'])
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError):
        raise HTTPException(401, 'Invalid or expired token', headers={'WWW-Authenticate': 'Bearer'}) from None
