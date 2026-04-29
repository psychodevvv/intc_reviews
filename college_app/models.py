from django.db import models


class Specialty(models.Model):
    name = models.CharField('Специальность', max_length=150)
    code = models.CharField('Код', max_length=20, unique=True)

    class Meta:
        verbose_name = 'Специальность'
        verbose_name_plural = 'Специальности'
        ordering = ['code']

    def __str__(self):
        return f'{self.code} — {self.name}'


class Group(models.Model):
    SHIFT_CHOICES = [(1, 'Первая'), (2, 'Вторая')]
    specialty = models.ForeignKey(Specialty, on_delete=models.SET_NULL, null=True, related_name='groups', verbose_name='Специальность')
    name = models.CharField('Название группы', max_length=50)
    year_of_study = models.IntegerField('Год обучения')
    shift = models.IntegerField('Смена', choices=SHIFT_CHOICES)

    class Meta:
        verbose_name = 'Группа'
        verbose_name_plural = 'Группы'
        ordering = ['name']

    def __str__(self):
        return self.name


class Student(models.Model):
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, related_name='students', verbose_name='Группа')
    first_name = models.CharField('Имя', max_length=100)
    last_name = models.CharField('Фамилия', max_length=100)
    birth_date = models.DateField('Дата рождения', null=True, blank=True)
    email = models.EmailField('Email', unique=True, blank=True, null=True)

    class Meta:
        verbose_name = 'Студент'
        verbose_name_plural = 'Студенты'
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.last_name} {self.first_name}'

    @property
    def full_name(self):
        return f'{self.last_name} {self.first_name}'


class Subject(models.Model):
    name = models.CharField('Предмет', max_length=200)
    hours_total = models.IntegerField('Всего часов', default=60)

    class Meta:
        verbose_name = 'Предмет'
        verbose_name_plural = 'Предметы'
        ordering = ['name']

    def __str__(self):
        return self.name


class Attendance(models.Model):
    STATUS_CHOICES = [
        ('present', 'Присутствовал'),
        ('absent', 'Отсутствовал'),
        ('late', 'Опоздал'),
    ]
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance', verbose_name='Студент')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='attendance', verbose_name='Предмет')
    lesson_date = models.DateField('Дата занятия')
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES)

    class Meta:
        verbose_name = 'Посещаемость'
        verbose_name_plural = 'Посещаемость'
        ordering = ['-lesson_date']

    def __str__(self):
        return f'{self.student} — {self.subject} ({self.lesson_date})'


class Grade(models.Model):
    EXAM_TYPES = [
        ('midterm', 'Рубежный контроль'),
        ('final', 'Итоговый экзамен'),
        ('quiz', 'Текущая оценка'),
    ]
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='grades', verbose_name='Студент')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='grades', verbose_name='Предмет')
    grade_value = models.DecimalField('Оценка', max_digits=5, decimal_places=2)
    exam_type = models.CharField('Тип контроля', max_length=30, choices=EXAM_TYPES)
    grade_date = models.DateField('Дата выставления')

    class Meta:
        verbose_name = 'Оценка'
        verbose_name_plural = 'Оценки'
        ordering = ['-grade_date']

    def __str__(self):
        return f'{self.student} — {self.subject}: {self.grade_value}'


class Review(models.Model):
    RATING_CHOICES = [(i, f'{i}★') for i in range(1, 6)]

    review_id = models.CharField('ID на 2ГИС', max_length=50, unique=True)
    user_name = models.CharField('Автор', max_length=200, default='Аноним')
    rating = models.IntegerField('Рейтинг', choices=RATING_CHOICES)
    text = models.TextField('Текст отзыва', blank=True)
    review_date = models.DateField('Дата отзыва')
    likes = models.IntegerField('Лайки', default=0)
    comments_count = models.IntegerField('Комментарии', default=0)
    is_verified = models.BooleanField('Подтверждён', default=False)

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-review_date']

    def __str__(self):
        return f'{self.user_name} — {self.rating}★ ({self.review_date})'

    @property
    def sentiment(self):
        if self.rating >= 4:
            return 'positive'
        elif self.rating <= 2:
            return 'negative'
        return 'neutral'

    @property
    def sentiment_label(self):
        if self.rating >= 4:
            return 'Позитивный'
        elif self.rating <= 2:
            return 'Негативный'
        return 'Нейтральный'
