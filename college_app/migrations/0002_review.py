from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('college_app', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Review',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('review_id', models.CharField(max_length=50, unique=True, verbose_name='ID на 2ГИС')),
                ('user_name', models.CharField(default='Аноним', max_length=200, verbose_name='Автор')),
                ('rating', models.IntegerField(choices=[(1, '1★'), (2, '2★'), (3, '3★'), (4, '4★'), (5, '5★')], verbose_name='Рейтинг')),
                ('text', models.TextField(blank=True, verbose_name='Текст отзыва')),
                ('review_date', models.DateField(verbose_name='Дата отзыва')),
                ('likes', models.IntegerField(default=0, verbose_name='Лайки')),
                ('comments_count', models.IntegerField(default=0, verbose_name='Комментарии')),
                ('is_verified', models.BooleanField(default=False, verbose_name='Подтверждён')),
            ],
            options={
                'verbose_name': 'Отзыв',
                'verbose_name_plural': 'Отзывы',
                'ordering': ['-review_date'],
            },
        ),
    ]
