ROLE_PERMISSIONS = {
    "admin": {
        "computers.view",
        "computers.change_status",
        "sessions.manage",
        "clients.view",
        "balance.top_up",
        "payments.view",
        "tariffs.view",
    },

    "manager": {
        "computers.view",
        "computers.change_status",
        "sessions.manage",
        "clients.view",
        "balance.top_up",
        "payments.view",
        "tariffs.view",
        "tariffs.manage",
        "reports.view",
        "employees.manage",
    }
}

def has_permission(employee, permission):
    if not employee:
        return False
    permissions = ROLE_PERMISSIONS.get(employee["role"], set())
    return permission in permissions

def require_permission(employee, permission):
    if not has_permission(employee, permission):
        raise PermissionError("Недостаточно прав для выполнения действия")