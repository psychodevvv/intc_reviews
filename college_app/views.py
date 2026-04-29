from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Avg, Q
from django.db.models.functions import TruncMonth
from django.core.paginator import Paginator
import json
import re
from collections import Counter

from .models import Specialty, Group, Student, Subject, Attendance, Grade, Review


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('dashboard')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login_page')


@login_required
def dashboard(request):
    total_students = Student.objects.count()
    total_groups = Group.objects.count()
    total_subjects = Subject.objects.count()

    total_att = Attendance.objects.count()
    present_count = Attendance.objects.filter(status='present').count()
    absent_count = Attendance.objects.filter(status='absent').count()
    late_count = Attendance.objects.filter(status='late').count()
    attendance_pct = round(present_count / total_att * 100, 1) if total_att else 0

    avg_grade = Grade.objects.aggregate(avg=Avg('grade_value'))['avg']
    avg_grade = round(float(avg_grade), 1) if avg_grade else 0

    monthly_att = (
        Attendance.objects
        .annotate(month=TruncMonth('lesson_date'))
        .values('month')
        .annotate(
            total=Count('id'),
            present=Count('id', filter=Q(status='present')),
        )
        .order_by('month')
    )
    chart_labels = []
    chart_present = []
    chart_absent = []
    for item in monthly_att:
        if item['month']:
            chart_labels.append(item['month'].strftime('%b %Y'))
            chart_present.append(item['present'])
            chart_absent.append(item['total'] - item['present'])

    groups_stats = (
        Group.objects
        .annotate(
            student_count=Count('students'),
            present=Count('students__attendance', filter=Q(students__attendance__status='present')),
            total_att=Count('students__attendance'),
        )
        .select_related('specialty')
        .order_by('name')
    )

    top_absent = (
        Student.objects
        .annotate(absent_count=Count('attendance', filter=Q(attendance__status='absent')))
        .filter(absent_count__gt=0)
        .select_related('group')
        .order_by('-absent_count')[:10]
    )

    recent_grades = Grade.objects.select_related('student', 'subject', 'student__group').order_by('-grade_date')[:10]

    grade_by_subject = (
        Subject.objects
        .annotate(avg=Avg('grades__grade_value'))
        .filter(avg__isnull=False)
        .order_by('-avg')
    )
    subj_labels = [s.name for s in grade_by_subject]
    subj_avgs = [round(float(s.avg), 1) for s in grade_by_subject]

    context = {
        'total_students': total_students,
        'total_groups': total_groups,
        'total_subjects': total_subjects,
        'attendance_pct': attendance_pct,
        'avg_grade': avg_grade,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'chart_labels': json.dumps(chart_labels),
        'chart_present': json.dumps(chart_present),
        'chart_absent': json.dumps(chart_absent),
        'groups_stats': groups_stats,
        'top_absent': top_absent,
        'recent_grades': recent_grades,
        'subj_labels': json.dumps(subj_labels),
        'subj_avgs': json.dumps(subj_avgs),
    }
    return render(request, 'dashboard.html', context)


@login_required
def students_list(request):
    qs = Student.objects.select_related('group', 'group__specialty').annotate(
        avg_grade=Avg('grades__grade_value'),
        absent_count=Count('attendance', filter=Q(attendance__status='absent')),
        present_count=Count('attendance', filter=Q(attendance__status='present')),
        total_att=Count('attendance'),
    )
    search = request.GET.get('q', '').strip()
    group_filter = request.GET.get('group', '')
    if search:
        qs = qs.filter(Q(last_name__icontains=search) | Q(first_name__icontains=search))
    if group_filter:
        qs = qs.filter(group__name=group_filter)
    qs = qs.order_by('last_name', 'first_name')
    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    groups = Group.objects.all().order_by('name')
    return render(request, 'students.html', {'page_obj': page_obj, 'search': search, 'group_filter': group_filter, 'groups': groups})


@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student.objects.select_related('group', 'group__specialty'), pk=pk)
    grades = student.grades.select_related('subject').order_by('-grade_date')
    attendance = student.attendance.select_related('subject').order_by('-lesson_date')
    avg_grade = grades.aggregate(avg=Avg('grade_value'))['avg']
    present = attendance.filter(status='present').count()
    absent = attendance.filter(status='absent').count()
    late = attendance.filter(status='late').count()
    total = attendance.count()
    att_pct = round(present / total * 100, 1) if total else 0
    return render(request, 'student_detail.html', {
        'student': student,
        'grades': grades,
        'attendance': attendance[:20],
        'avg_grade': round(float(avg_grade), 1) if avg_grade else 0,
        'present': present, 'absent': absent, 'late': late, 'att_pct': att_pct,
    })


@login_required
def groups_list(request):
    groups = (
        Group.objects
        .select_related('specialty')
        .annotate(
            student_count=Count('students'),
            avg_grade=Avg('students__grades__grade_value'),
            present=Count('students__attendance', filter=Q(students__attendance__status='present')),
            total_att=Count('students__attendance'),
        )
        .order_by('name')
    )
    return render(request, 'groups.html', {'groups': groups})


@login_required
def attendance_list(request):
    qs = Attendance.objects.select_related('student', 'subject', 'student__group').order_by('-lesson_date')
    status_filter = request.GET.get('status', '')
    group_filter = request.GET.get('group', '')
    subject_filter = request.GET.get('subject', '')
    if status_filter:
        qs = qs.filter(status=status_filter)
    if group_filter:
        qs = qs.filter(student__group__name=group_filter)
    if subject_filter:
        qs = qs.filter(subject__id=subject_filter)
    paginator = Paginator(qs, 30)
    page_obj = paginator.get_page(request.GET.get('page'))
    groups = Group.objects.all().order_by('name')
    subjects = Subject.objects.all().order_by('name')
    return render(request, 'attendance.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'group_filter': group_filter,
        'subject_filter': subject_filter,
        'groups': groups,
        'subjects': subjects,
    })


@login_required
def grades_list(request):
    qs = Grade.objects.select_related('student', 'subject', 'student__group').order_by('-grade_date')
    exam_filter = request.GET.get('exam', '')
    group_filter = request.GET.get('group', '')
    if exam_filter:
        qs = qs.filter(exam_type=exam_filter)
    if group_filter:
        qs = qs.filter(student__group__name=group_filter)
    paginator = Paginator(qs, 30)
    page_obj = paginator.get_page(request.GET.get('page'))
    groups = Group.objects.all().order_by('name')
    return render(request, 'grades.html', {
        'page_obj': page_obj,
        'exam_filter': exam_filter,
        'group_filter': group_filter,
        'groups': groups,
    })


@login_required
def subjects_list(request):
    subjects = Subject.objects.annotate(
        avg_grade=Avg('grades__grade_value'),
        total_grades=Count('grades'),
        total_att=Count('attendance'),
    ).order_by('name')
    return render(request, 'subjects.html', {'subjects': subjects})




@login_required
def reviews_dashboard(request):
    total = Review.objects.count()
    avg_rating = Review.objects.aggregate(avg=Avg('rating'))['avg']
    avg_rating = round(float(avg_rating), 2) if avg_rating else 0

    pos = Review.objects.filter(rating__gte=4).count()
    neg = Review.objects.filter(rating__lte=2).count()
    neu = Review.objects.filter(rating=3).count()

    by_rating = {str(i): Review.objects.filter(rating=i).count() for i in range(1, 6)}

    by_year = (
        Review.objects
        .annotate(yr=TruncMonth('review_date'))
        .values('yr')
        .annotate(cnt=Count('id'), avg_r=Avg('rating'))
        .order_by('yr')
    )
    monthly_labels, monthly_counts, monthly_avgs = [], [], []
    for item in by_year:
        if item['yr']:
            monthly_labels.append(item['yr'].strftime('%b %Y'))
            monthly_counts.append(item['cnt'])
            monthly_avgs.append(round(float(item['avg_r']), 2))

    yearly = {}
    for rv in Review.objects.values('review_date', 'rating'):
        y = rv['review_date'].year
        if y not in yearly:
            yearly[y] = {'pos': 0, 'neg': 0, 'neu': 0, 'count': 0, 'sum': 0}
        yearly[y]['count'] += 1
        yearly[y]['sum'] += rv['rating']
        if rv['rating'] >= 4:
            yearly[y]['pos'] += 1
        elif rv['rating'] <= 2:
            yearly[y]['neg'] += 1
        else:
            yearly[y]['neu'] += 1
    yearly_data = [
        {'year': y, 'count': d['count'],
         'avg': round(d['sum'] / d['count'], 2) if d['count'] else 0,
         'pos': d['pos'], 'neg': d['neg'], 'neu': d['neu']}
        for y, d in sorted(yearly.items()) if y > 2020
    ]

    all_text = ' '.join(rv.text for rv in Review.objects.only('text') if rv.text).lower()
    words = re.findall(r'[а-яёa-z]{4,}', all_text)
    STOPWORDS = {'что','этот','это','для','как','все','при','они','его','она','был','была','было','есть','будет','или','из','но','так','уже','тоже','если','ещё','когда','мне','мы','вы','не','на','в','и','с','по','за','от','до','со','тут','там','где','кто','здесь','даже','очень','хочу','могу','нас','нам','того','без','том','этом','просто','можно','надо','тем','чем','хотя','хорошо','только','после','много','через','потому','также','меня','вас','свой','своих','своего','были','чтобы','себя','такой','такие','такое','которые','который','которая','более','самый','хотел','всего','всем','всех','бы','ли','же','ни','то','про','под','над','либо','этих','него','ней','колледж','колледже','колледжа'}
    wc = Counter(w for w in words if w not in STOPWORDS and len(w) > 3)
    top_words = [{'word': w, 'count': c} for w, c in wc.most_common(40)]

    top_liked = list(Review.objects.order_by('-likes')[:8].values('user_name', 'rating', 'review_date', 'text', 'likes'))
    recent = list(Review.objects.order_by('-review_date')[:10].values('user_name', 'rating', 'review_date', 'text'))

    for item in top_liked:
        item['review_date'] = item['review_date'].strftime('%d.%m.%Y')
    for item in recent:
        item['review_date'] = item['review_date'].strftime('%d.%m.%Y')

    context = {
        'total': total,
        'avg_rating': avg_rating,
        'pos': pos,
        'neg': neg,
        'neu': neu,
        'by_rating': json.dumps(by_rating),
        'monthly_labels': json.dumps(monthly_labels),
        'monthly_counts': json.dumps(monthly_counts),
        'monthly_avgs': json.dumps(monthly_avgs),
        'yearly_data': json.dumps(yearly_data),
        'top_words': json.dumps(top_words),
        'top_liked': json.dumps(top_liked, default=str),
        'recent': json.dumps(recent, default=str),
    }
    return render(request, 'reviews_dashboard.html', context)


@login_required
def reviews_list(request):
    qs = Review.objects.all()
    rating_filter = request.GET.get('rating', '')
    sentiment_filter = request.GET.get('sentiment', '')
    search = request.GET.get('q', '').strip()

    if rating_filter:
        qs = qs.filter(rating=rating_filter)
    if sentiment_filter == 'positive':
        qs = qs.filter(rating__gte=4)
    elif sentiment_filter == 'negative':
        qs = qs.filter(rating__lte=2)
    elif sentiment_filter == 'neutral':
        qs = qs.filter(rating=3)
    if search:
        qs = qs.filter(Q(text__icontains=search) | Q(user_name__icontains=search))

    qs = qs.order_by('-review_date')
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'rating_filter': rating_filter,
        'sentiment_filter': sentiment_filter,
        'search': search,
        'total': Review.objects.count(),
    }
    return render(request, 'reviews_list.html', context)
