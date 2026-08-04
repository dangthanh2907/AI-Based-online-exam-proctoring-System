from django.apps import AppConfig
class CoreConfig(AppConfig):
    default_auto_field="django.db.models.BigAutoField"; name="core"
    def ready(self):
        from django.db.backends.signals import connection_created
        def configure_sqlite(sender,connection,**kwargs):
            if connection.vendor=="sqlite":
                cursor=connection.cursor();cursor.execute("PRAGMA journal_mode=WAL");cursor.execute("PRAGMA busy_timeout=10000");cursor.execute("PRAGMA synchronous=NORMAL")
        connection_created.connect(configure_sqlite,dispatch_uid="core.configure_sqlite")
