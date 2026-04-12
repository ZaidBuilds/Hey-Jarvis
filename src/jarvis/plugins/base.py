class JarvisPlugin:
    """
    Base class for all Jarvis plugins.
    Inherit from this and implement the 'execute' method.
    """
    permissions = ()
    capabilities = ()
    risk_level = "low"
    approval_policy = "auto"
    allowed_sources = ()
    offline_supported = True

    def __init__(
        self,
        name,
        keywords,
        description,
        permissions=None,
        capabilities=None,
        risk_level=None,
        approval_policy=None,
        allowed_sources=None,
        offline_supported=None,
        kind="dialog_skill",
    ):
        self.name = name
        self.keywords = keywords
        self.description = description
        self.kind = str(kind or getattr(type(self), "kind", "dialog_skill") or "dialog_skill")
        # Permissions this plugin needs, e.g. ["network", "filesystem", "process_control"]
        default_permissions = permissions if permissions is not None else getattr(type(self), "permissions", ())
        self.permissions = list(default_permissions or [])
        default_capabilities = capabilities if capabilities is not None else getattr(type(self), "capabilities", ())
        self.capabilities = list(default_capabilities or [])
        self.risk_level = str(risk_level or getattr(type(self), "risk_level", "low") or "low")
        self.approval_policy = str(approval_policy or getattr(type(self), "approval_policy", "auto") or "auto")
        self.allowed_sources = tuple(allowed_sources or getattr(type(self), "allowed_sources", ()) or ())
        self.offline_supported = bool(
            getattr(type(self), "offline_supported", True) if offline_supported is None else offline_supported
        )

    def execute(self, query):
        """Override this method in your plugin"""
        pass

    def can_handle(self, query):
        """Check if this plugin should handle the query"""
        query = query.lower()
        return any(key in query for key in self.keywords)
