
import os

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = "Promote an existing user to Django superuser"

    def handle(self, *args, **options):
        User = get_user_model()

        email = "admin@gmail.com"
        password = os.environ.get("DJANGO_ADMIN_PASSWORD")

        if not password:
            self.stdout.write(
                self.style.ERROR(
                    "DJANGO_ADMIN_PASSWORD environment variable is missing."
                )
            )
            return

        user = User.objects.filter(email__iexact=email).first()

        if user:
            user.is_staff = True
            user.is_superuser = True
            user.set_password(password)
            user.save()

            self.stdout.write(
                self.style.SUCCESS(
                    f"{email} is now a superuser."
                )
            )

        else:
            self.stdout.write(
                self.style.ERROR(
                    f"No account found with email {email}. "
                    "Please register this account first."
                )
            )
