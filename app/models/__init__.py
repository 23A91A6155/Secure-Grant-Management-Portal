"""Public API for the models package.

Importing ``app.models`` makes every ORM class and the association table
available in a single namespace::

    from app.models import User, Role, Grant, Application, user_roles
"""

from app.models.application import Application
from app.models.grant import Grant
from app.models.role import Role
from app.models.user import User
from app.models.user_role import user_roles

__all__ = ["User", "Role", "Grant", "Application", "user_roles"]
