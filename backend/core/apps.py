from django.apps import AppConfig
from django.db.models.signals import post_migrate


def create_sector_groups(sender, **kwargs):
    from django.contrib.auth.models import Group

    for name in (
        "General Service Administrator",
        "General Service Inspector",
        "Sector Supervisor",
    ):
        Group.objects.get_or_create(name=name)


class CoreConfig(AppConfig):
    name = "core"

    def ready(self):
        post_migrate.connect(
            create_sector_groups, sender=self, dispatch_uid="core.create_sector_groups"
        )
