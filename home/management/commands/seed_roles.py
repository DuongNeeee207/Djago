from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from home.models import UserProfile


class Command(BaseCommand):
    help = "Tạo tài khoản mẫu cho 4 phân quyền: Admin, ThuKho, Sale, Customer"

    def handle(self, *args, **options):
        accounts = [
            ('admin_ql', 'admin123', 'ADMIN', 'Quản trị viên Hệ thống', True, True),
            ('thukho', '123456', 'THUKHO', 'Nhân viên Thủ kho', True, False),
            ('sale', '123456', 'SALE', 'Nhân viên Bán hàng (Sale)', True, False),
            ('customer', '123456', 'CUSTOMER', 'Khách hàng Mẫu', False, False),
        ]

        for username, password, role, full_name, is_staff, is_superuser in accounts:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={'first_name': full_name}
            )
            user.first_name = full_name
            user.is_staff = is_staff
            user.is_superuser = is_superuser
            user.set_password(password)
            user.save()

            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.role = role
            profile.save()

            status = "Đã tạo" if created else "Đã cập nhật"
            self.stdout.write(self.style.SUCCESS(f"{status}: {username} / {password} -> {role}"))
