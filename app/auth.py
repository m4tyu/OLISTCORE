"""JWTs must be issued by a trusted identity service, never by API clients."""
from uuid import UUID
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.config import settings

bearer = HTTPBearer(auto_error=False)

def verified_claims(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if not settings.JWT_SECRET:
        raise HTTPException(503, 'Authentication is not configured')
    if credentials is None:
        raise HTTPException(401, 'Bearer token required', headers={'WWW-Authenticate': 'Bearer'})
    try:
        claims = jwt.decode(credentials.credentials, settings.JWT_SECRET.get_secret_value(),
            algorithms=['HS256'], issuer=settings.JWT_ISSUER, audience=settings.JWT_AUDIENCE,
            options={'require': ['sub', 'exp', 'iss', 'aud']})
        UUID(claims['sub'])
        return claims
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError):
        raise HTTPException(401, 'Invalid or expired token', headers={'WWW-Authenticate': 'Bearer'}) from None


def current_buyer(claims: dict = Depends(verified_claims)) -> UUID:
    # Legacy buyer tokens have no role. Analyst tokens must not inherit buyer access.
    if claims.get('role', 'buyer') != 'buyer':
        raise HTTPException(403, 'Buyer access required')
    return UUID(claims['sub'])


def current_analyst(claims: dict = Depends(verified_claims)) -> UUID:
    if claims.get('role') != 'analyst':
        raise HTTPException(403, 'Analyst access required')
    return UUID(claims['sub'])
