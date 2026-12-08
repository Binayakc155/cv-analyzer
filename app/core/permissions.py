from fastapi import HTTPException, status


def require_roles(*roles: str):
    def dependency(user):
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return dependency
