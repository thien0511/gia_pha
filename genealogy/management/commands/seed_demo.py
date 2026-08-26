from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from lunar_vn import solar_to_lunar

from genealogy.models import Account, ClanSettings, Marriage, ParentChild, Person


class Command(BaseCommand):
    help = "Tạo dữ liệu giả và hai tài khoản dùng thử."

    @transaction.atomic
    def handle(self, *args, **options):
        people_data = [
            ("Nguyễn Văn Tổ", Person.Gender.MALE, 1920, 1998, "Nam Định", True),
            ("Trần Thị Lan", Person.Gender.FEMALE, 1924, 2005, "Nam Định", False),
            ("Nguyễn Văn Minh", Person.Gender.MALE, 1950, None, "Nam Định", True),
            ("Trần Thị Hoa", Person.Gender.FEMALE, 1954, None, "Hà Nam", False),
            ("Nguyễn Văn Hùng", Person.Gender.MALE, 1978, None, "Nam Định", True),
            ("Nguyễn Thị Mai", Person.Gender.FEMALE, 1982, None, "Nam Định", True),
            ("Nguyễn Văn An", Person.Gender.MALE, 1936, 2010, "Nam Định", True),
            ("Nguyễn Văn Phúc", Person.Gender.MALE, 1942, 2018, "Nam Định", True),
        ]
        people = {}
        for name, gender, birth, death, hometown, is_member in people_data:
            person, _ = Person.objects.get_or_create(
                full_name=name,
                birth_year=birth,
                defaults={
                    "gender": gender,
                    "death_year": death,
                    "hometown": hometown,
                    "residence": "Hà Nội" if birth and birth >= 1950 else hometown,
                    "is_clan_member": is_member,
                },
            )
            people[name] = person

        today = timezone.localdate()
        for name, offset in (("Trần Thị Lan", 0), ("Nguyễn Văn An", 5), ("Nguyễn Văn Phúc", 18)):
            target = today + timedelta(days=offset)
            lunar = solar_to_lunar(target)
            person = people[name]
            person.memorial_day = lunar.day
            person.memorial_month = lunar.month
            person.memorial_calendar = Person.CalendarType.LUNAR
            person.memorial_is_leap_month = lunar.leap
            person.save()

        links = [
            ("Nguyễn Văn Tổ", "Nguyễn Văn Minh"),
            ("Trần Thị Lan", "Nguyễn Văn Minh"),
            ("Nguyễn Văn Minh", "Nguyễn Văn Hùng"),
            ("Trần Thị Hoa", "Nguyễn Văn Hùng"),
            ("Nguyễn Văn Minh", "Nguyễn Thị Mai"),
            ("Trần Thị Hoa", "Nguyễn Thị Mai"),
            ("Nguyễn Văn Tổ", "Nguyễn Văn Phúc"),
            ("Trần Thị Lan", "Nguyễn Văn Phúc"),
        ]
        for parent_name, child_name in links:
            ParentChild.objects.get_or_create(parent=people[parent_name], child=people[child_name])

        for first, second in (("Nguyễn Văn Tổ", "Trần Thị Lan"), ("Nguyễn Văn Minh", "Trần Thị Hoa")):
            Marriage.objects.get_or_create(spouse_one=people[first], spouse_two=people[second])

        settings = ClanSettings.load()
        settings.clan_name = "Gia phả họ Nguyễn"
        settings.root_person = people["Nguyễn Văn Tổ"]
        settings.save()

        viewer, _ = Account.objects.get_or_create(
            phone_number="+84912345678",
            defaults={"first_name": "Bác Minh", "role": Account.Role.VIEWER},
        )
        viewer.first_name = "Bác Minh"
        viewer.role = Account.Role.VIEWER
        viewer.linked_person = people["Nguyễn Văn Minh"]
        viewer.set_password("123456")
        viewer.save()

        admin, _ = Account.objects.get_or_create(
            phone_number="+84987000000",
            defaults={"first_name": "Quản trị viên", "role": Account.Role.ADMIN, "is_staff": True},
        )
        admin.first_name = "Quản trị viên"
        admin.role = Account.Role.ADMIN
        admin.is_staff = True
        # Mỗi hồ sơ chỉ liên kết với một tài khoản. Tách tài khoản quản trị
        # khỏi tài khoản thành viên để lệnh seed có thể chạy lặp lại an toàn.
        admin.linked_person = people["Nguyễn Văn Hùng"]
        admin.set_password("654321")
        admin.save()

        # Giữ thông báo dòng lệnh ở ASCII để chạy được cả trên Windows console
        # đang dùng code page cũ; nội dung trong cơ sở dữ liệu vẫn là Unicode.
        self.stdout.write(self.style.SUCCESS("Demo data and two accounts are ready."))
