from django.apps import AppConfig
from django.contrib.auth.signals import user_logged_in


class SellersConfig(AppConfig):
    name = "sellers"

    def ready(self):
        from sellers.sessions import store_session_version

        user_logged_in.connect(store_session_version, dispatch_uid="sellers.store_session_version")
