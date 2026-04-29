import random
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from college_app.models import Specialty, Group, Student, Subject, Attendance, Grade

FIRST_NAMES = [
    'Алия','Дамир','Айгерим','Нурлан','Зарина','Арман','Мадина','Серик',
    'Камила','Азамат','Диана','Бекзат','Жания','Тимур','Салтанат','Ернар',
    'Гульнара','Асель','Максат','Ольга','Виктор','Санжар','Айша','Руслан',
    'Назгуль','Алибек','Акерке','Данияр','Меруерт','Ерлан','Айдар','Сания',
    'Бауыржан','Жанар','Нурай','Ислам','Динара','Адиль','Гаухар','Болат',
]
LAST_NAMES = [
    'Алиев','Сейткали','Нурмагамбетов','Жаксыбеков','Асанов','Бекова',
    'Омаров','Касымов','Дюсенов','Иванов','Петров','Ахметов',
    'Байжанов','Мусин','Карибаев','Смагулов','Темиров','Жумабеков','Кали',
    'Абенов','Кожахметов','Сулейменов','Тасбулатов','Нурланов','Сагинтаев',
]


class Command(BaseCommand):
    help = 'Заполняет базу данных тестовыми данными INTC (500 записей оценок)'

    def handle(self, *args, **options):
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@intc.kz', 'admin123')
            self.stdout.write(self.style.SUCCESS('Создан суперпользователь: admin / admin123'))

        Attendance.objects.all().delete()
        Grade.objects.all().delete()
        Student.objects.all().delete()
        Group.objects.all().delete()
        Subject.objects.all().delete()
        Specialty.objects.all().delete()

        specialties_data = [
            ('Разработка программного обеспечения', 'РПО'),
            ('Информационные системы', 'ИС'),
            ('Сетевые и вычислительные системы', 'НВС'),
            ('Дизайн (по отраслям)', 'ДИЗ'),
        ]
        specialties = {}
        for name, code in specialties_data:
            sp = Specialty.objects.create(name=name, code=code)
            specialties[code] = sp
        self.stdout.write(self.style.SUCCESS(f'Создано специальностей: {len(specialties)}'))

        groups_data = [
            ('РПО', 'РПО6-24Р', 2, 2),
            ('РПО', 'РПО5-23Р', 3, 1),
            ('ИС',  'ИС6-24Р',  2, 1),
            ('ИС',  'ИС5-23Р',  3, 2),
            ('НВС', 'НВС6-24Р', 2, 1),
            ('ДИЗ', 'ДИЗ6-24Р', 2, 2),
        ]
        groups = []
        for sp_code, name, year, shift in groups_data:
            g = Group.objects.create(specialty=specialties[sp_code], name=name, year_of_study=year, shift=shift)
            groups.append(g)
        self.stdout.write(self.style.SUCCESS(f'Создано групп: {len(groups)}'))

        subjects_data = [
            ('Базы данных', 72),
            ('Математика', 90),
            ('Английский язык', 60),
            ('Алгоритмы и структуры данных', 72),
            ('Веб-разработка', 80),
            ('Операционные системы', 60),
            ('Сетевые технологии', 64),
            ('Python-программирование', 80),
        ]
        subjects = [Subject.objects.create(name=n, hours_total=h) for n, h in subjects_data]
        self.stdout.write(self.style.SUCCESS(f'Создано предметов: {len(subjects)}'))

        students = []
        used_emails = set()
        for g in groups:
            for i in range(15):
                fn = random.choice(FIRST_NAMES)
                ln = random.choice(LAST_NAMES)
                bd = date(2003, 1, 1) + timedelta(days=random.randint(0, 729))
                base_email = f'{fn.lower()}.{ln.lower()}{len(students)}'
                email = f'{base_email}@college.kz'
                while email in used_emails:
                    email = f'{base_email}{random.randint(1,99)}@college.kz'
                used_emails.add(email)
                st = Student.objects.create(group=g, first_name=fn, last_name=ln, birth_date=bd, email=email)
                students.append(st)
        self.stdout.write(self.style.SUCCESS(f'Создано студентов: {len(students)}'))

        lesson_days = []
        d = date(2024, 1, 8)
        while d <= date(2024, 6, 30):
            if d.weekday() < 5:
                lesson_days.append(d)
            d += timedelta(days=1)

        statuses = ['present', 'present', 'present', 'absent', 'late']
        att_records = []
        for st in students:
            for sub in random.sample(subjects, 3):
                for _ in range(6):
                    ld = random.choice(lesson_days)
                    status = random.choice(statuses)
                    att_records.append(Attendance(student=st, subject=sub, lesson_date=ld, status=status))
        Attendance.objects.bulk_create(att_records, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(f'Создано записей посещаемости: {len(att_records)}'))

        grade_records = []
        for st in students:
            for sub in random.sample(subjects, min(4, len(subjects))):
                for etype, date_base, spread, min_val in [
                    ('midterm', date(2024, 3, 1), 30, 55),
                    ('final',   date(2024, 5, 15), 30, 50),
                    ('quiz',    date(2024, 2, 1), 60, 40),
                ]:
                    gval = round(random.uniform(min_val, 100), 2)
                    gdate = date_base + timedelta(days=random.randint(0, spread))
                    grade_records.append(Grade(student=st, subject=sub, grade_value=gval, exam_type=etype, grade_date=gdate))

        random.shuffle(grade_records)
        grade_records = grade_records[:500]
        Grade.objects.bulk_create(grade_records)
        self.stdout.write(self.style.SUCCESS(f'Создано оценок: {len(grade_records)}'))
        self.stdout.write(self.style.SUCCESS('База данных INTC успешно заполнена!'))
