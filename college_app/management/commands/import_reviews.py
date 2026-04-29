import csv
import os
from datetime import datetime
from django.core.management.base import BaseCommand
from django.conf import settings
from college_app.models import Review


class Command(BaseCommand):
    help = 'Импортирует отзывы из itk_reviews.csv'

    def handle(self, *args, **options):
        csv_path = os.path.join(settings.BASE_DIR, 'itk_reviews.csv')

        if not os.path.exists(csv_path):
            self.stdout.write(self.style.ERROR(f'Файл не найден: {csv_path}'))
            return

        Review.objects.all().delete()
        created = 0

        with open(csv_path, encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                try:
                    date_str = (row.get('date') or '').strip()[:10]
                    if not date_str or date_str == 'NaT':
                        continue
                    review_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                    rid = str(row.get('id', '')).strip()
                    if not rid:
                        rid = f"auto_{created}"
                    Review.objects.update_or_create(
                        review_id=rid,
                        defaults=dict(
                            user_name=(row.get('user_name') or 'Аноним').strip()[:200],
                            rating=max(1, min(5, int(float(row.get('rating', 3) or 3)))),
                            text=(row.get('text') or '').strip(),
                            review_date=review_date,
                            likes=int(float(row.get('likes', 0) or 0)),
                            comments_count=int(float(row.get('comments_count', 0) or 0)),
                            is_verified=str(row.get('is_verified', 'False')).lower() == 'true',
                        )
                    )
                    created += 1
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f'  Пропущена строка: {e}'))

        self.stdout.write(self.style.SUCCESS(f'Импортировано {created} отзывов'))
