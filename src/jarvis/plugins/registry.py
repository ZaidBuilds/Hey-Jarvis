"""
==========================================================================
  JARVIS PLUGIN REGISTRY
  ───────────────────────
  This module manages all plugins in a centralized registry.
  
  HOW IT WORKS:
  ─────────────
  1. Plugins register themselves on import
  2. Command router checks plugins before AI
  3. Plugins can handle specific commands
  4. Easy to add new capabilities without touching core code
  
  PLUGIN ARCHITECTURE:
  ───────────────────
  - Base class: JarvisPlugin (in plugins/base.py)
  - Each plugin: Inherits from JarvisPlugin
  - Registry: Auto-discovers and manages plugins
  - Priority: Plugins checked before AI (faster response)
  
  CREATING A PLUGIN:
  ──────────────────
  1. Create a new file in engine/plugins/
  2. Inherit from JarvisPlugin
  3. Implement execute() method
  4. Register with: register_plugin(YourPlugin())
  
  EXAMPLE:
  ────────
  class WeatherPlugin(JarvisPlugin):
      def __init__(self):
          super().__init__("Weather", ["weather", "temperature"], "Get weather info")
      
      def execute(self, query):
          return "It's 72°F and sunny, Sir."
  
  register_plugin(WeatherPlugin())
==========================================================================
"""

from dataclasses import dataclass

from jarvis.plugins.base import JarvisPlugin
from jarvis.core.logger import logger
from jarvis.core.tool_policy import evaluate_plugin_access

# ─────────────────────────────────────────────
#  PLUGIN REGISTRY
# ─────────────────────────────────────────────
_registered_plugins = []
_initialized = False


@dataclass
class PluginExecutionResult:
    handled: bool
    success: bool
    plugin_name: str | None = None
    response: str | None = None
    error: str | None = None
    denied: bool = False


def _plugin_identity(plugin):
    return (
        plugin.__class__.__module__,
        plugin.__class__.__name__,
        getattr(plugin, "name", ""),
    )


def register_plugin(plugin):
    """
    Register a plugin with the system.
    
    Args:
        plugin (JarvisPlugin): Plugin instance to register
    
    USAGE:
    ──────
    from jarvis.plugins.builtin.news import NewsPlugin
    register_plugin(NewsPlugin())
    """
    if not isinstance(plugin, JarvisPlugin):
        logger.error(f"Invalid plugin: {plugin} (must inherit from JarvisPlugin)")
        return False

    identity = _plugin_identity(plugin)
    for existing in _registered_plugins:
        if _plugin_identity(existing) == identity:
            logger.debug(f"Skipping duplicate plugin registration: {plugin.name}")
            return False

    _registered_plugins.append(plugin)
    logger.info(f"✅ Plugin registered: {plugin.name} - {plugin.description}")
    return True


def get_plugin_for_query(query):
    """
    Find a plugin that can handle the given query.
    
    Args:
        query (str): User's query
    
    Returns:
        JarvisPlugin or None: Plugin that can handle the query
    """
    query_lower = query.lower()
    
    for plugin in _registered_plugins:
        if plugin.can_handle(query_lower):
            logger.debug(f"Plugin '{plugin.name}' matched query: {query}")
            return plugin
    
    return None


def execute_plugin(query, source="unknown", client_context=None):
    """
    Execute a plugin for the given query.
    
    Args:
        query (str): User's query
    
    Returns:
        PluginExecutionResult: Structured plugin execution result
    """
    plugin = get_plugin_for_query(query)
    
    if not plugin:
        return PluginExecutionResult(handled=False, success=False)

    decision = evaluate_plugin_access(plugin, source=source, client_context=client_context)
    if not decision.allowed:
        logger.info(f"Plugin '{plugin.name}' blocked: {decision.reason}")
        return PluginExecutionResult(
            handled=True,
            success=False,
            plugin_name=plugin.name,
            response=decision.reason,
            denied=True,
        )

    try:
        response = plugin.execute(query)
        logger.info(f"Plugin '{plugin.name}' executed successfully")
        return PluginExecutionResult(
            handled=bool(response),
            success=bool(response),
            plugin_name=plugin.name,
            response=response,
        )
    except Exception as e:
        logger.error(f"Plugin '{plugin.name}' error: {e}", exception=e)
        return PluginExecutionResult(
            handled=True,
            success=False,
            plugin_name=plugin.name,
            response=f"I'm sorry Sir, the {plugin.name} plugin encountered an error.",
            error=str(e),
        )


def list_plugins():
    """
    Get a list of all registered plugins.
    
    Returns:
        list: List of plugin names and descriptions
    """
    return [
        {
            "name": p.name,
            "keywords": p.keywords,
            "description": p.description,
            "kind": getattr(p, "kind", "dialog_skill"),
            "permissions": getattr(p, "permissions", []),
            "capabilities": getattr(p, "capabilities", []),
            "risk_level": getattr(p, "risk_level", "low"),
            "approval_policy": getattr(p, "approval_policy", "auto"),
            "allowed_sources": list(getattr(p, "allowed_sources", ()) or ()),
            "offline_supported": bool(getattr(p, "offline_supported", True)),
        }
        for p in _registered_plugins
    ]


# ─────────────────────────────────────────────
#  AUTO-LOAD PLUGINS
# ─────────────────────────────────────────────
def _auto_load_plugins():
    """
    Automatically discover and load plugins from jarvis/plugins/builtin/.
    
    This scans the plugins directory and imports all Python files
    (except base.py) to register their plugins.
    """
    import os
    import importlib
    
    plugins_dir = os.path.join(os.path.dirname(__file__), "builtin")
    enable_soundboard = os.getenv("JARVIS_ENABLE_SOUNDBOARD", "0").strip().lower() in {"1", "true", "yes", "on"}
    
    if not os.path.exists(plugins_dir):
        logger.warning(f"Plugins directory not found: {plugins_dir}")
        return
    
    # Get all Python files in plugins directory
    plugin_files = sorted([
        f for f in os.listdir(plugins_dir)
        if f.endswith('.py') and f != '__init__.py' and f != 'base.py'
    ])

    if not enable_soundboard:
        plugin_files = [f for f in plugin_files if f != "soundboard.py"]
    
    for plugin_file in plugin_files:
        try:
            module_name = f"jarvis.plugins.builtin.{plugin_file[:-3]}"
            module = importlib.import_module(module_name)
            
            # Look for plugin classes in the module
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (isinstance(attr, type) and
                    issubclass(attr, JarvisPlugin) and
                    attr != JarvisPlugin):
                    # Instantiate and register
                    try:
                        plugin_instance = attr()
                        register_plugin(plugin_instance)
                    except Exception as e:
                        logger.warning(f"Could not instantiate plugin {attr_name}: {e}")
        
        except Exception as e:
            logger.warning(f"Could not load plugin from {plugin_file}: {e}")


# ─────────────────────────────────────────────
#  INITIALIZE
# ─────────────────────────────────────────────
def initialize_plugins(force_reload=False):
    """Initialize the plugin system (called at startup)."""
    global _initialized

    if _initialized and not force_reload:
        logger.debug(f"🔌 Plugin system already initialized ({len(_registered_plugins)} plugin(s))")
        return list_plugins()

    if force_reload:
        _registered_plugins.clear()

    logger.info("🔌 Initializing plugin system...")
    _auto_load_plugins()
    _initialized = True
    logger.info(f"✅ {len(_registered_plugins)} plugin(s) loaded")
    return list_plugins()


# ─────────────────────────────────────────────
#  TEST
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("🧪 Testing Plugin Registry...\n")
    
    # Manually register a test plugin
    class TestPlugin(JarvisPlugin):
        def __init__(self):
            super().__init__("Test", ["test", "testing"], "Test plugin")
        
        def execute(self, query):
            return "Test plugin executed successfully!"
    
    register_plugin(TestPlugin())
    
    # Test query matching
    result = execute_plugin("run a test")
    print(f"Result: {result}")
    
    # List plugins
    plugins = list_plugins()
    print(f"\nRegistered plugins: {plugins}")
    
    print("\n✅ Plugin registry test complete!")
