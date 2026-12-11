from django.core.management.base import BaseCommand
from django.db import transaction

from students.models import Student

# Real students (Sheet1, "Student's Full Name"). 81 names.
STUDENT_NAMES = [
    'Farisha Alam Chowdhury',
    'Tajrian kayra',
    'Ayman Bhuiyan',
    'Tawhid Bari Toah',
    'FABIHA AFAF ISLAM',
    'Tasnim hossain Aporna',
    'Mashahid Mubeen',
    'Chiroshman Barua Bornil',
    'Aylan Mahmud',
    'NUJHAT NABA',
    'ADNAN NAFI',
    'wasinat Hasan',
    'Ruwayef Hasan',
    'Mahera Mahnoor Alishba',
    'Warisha Anjum Rafa',
    'Wajihah Zareen Ifra',
    'Faizul Shikder Faraz',
    'Abdullah al araf',
    'Tasmia Tahira',
    'Ayan Noor',
    'Ahyan Audrik Chowdhuri',
    'Rabeya Boshree',
    'Izaan Yeasin',
    'Binyamin seen',
    'Simra Shaheen Sheza',
    'Huzaimah Ahammed Mahrusah',
    'Syed Rwito Lubdhak Neo',
    'Razeen Ibn Zobaer',
    'Abdullah Al Saifan',
    'Tazkia Islam Arisha',
    'Ahnaf Islam',
    'Ahdia Islam Manha',
    'MEDHA RANI GHOSH',
    'Sawda Khondoker Afra',
    'Trihan Kabbo Chowhan',
    'Arisha Rahman',
    'Saifan Zahin Anas',
    'Arhaam Bin Siddike',
    'Ayman Sabib',
    'Samaira Soha',
    'Sabrina Zaman Arisha',
    'Zayan Sazil',
    'Tanjila Islam sadia',
    'Avroneel Paul',
    'Wajiha Nawal',
    'Airi Tsukao',
    'Yuria Tsukao',
    'Fatama Jannat Sinha',
    'Ariba Tazmin',
    'Aqeel Tazwar',
    'Anas Ahmad',
    'MD Samiul Islam',
    'ESRAT JAHAN SHOAIBA',
    'MD.SHOAIBUR RAHMAN',
    'Fawzia Afia Islam Bohnni',
    'Md. Zarif Raiyan',
    'Mohammad Isa Masroor',
    'Adira Mahmud',
    'USHANA ZAMAN',
    'Ruhab',
    'Rushdi',
    'INDREEMA BHATTACHARJEE',
    'INDREEKA BHATTACHARJEE',
    'shah makhdoom araaf',
    'Abrar',
    'Adnan Bin Hasan',
    'Jabran',
    'Shampurna Das',
    'Zarin islam',
    'Awsaf Ahmed Taraz',
    'Kazi Ifraz Ahmed',
    'Kazi Mahin Ahmed',
    'Abdulla Al Kafi',
    'Jubaida Khatun Hafsa',
    'Sidratul Muntaha',
    'Ramisa Fariha',
    'Samaira mobashira Sarah',
    'Misaam Ahmed Sian',
    'Ihtishaam Khandaker Rahman',
    'raeid afzal',
    'Rao afzal',
]


class Command(BaseCommand):
    help = "Add the real students listed in this file (by name). Skips names already on the site; safe to re-run."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only show what would be added.")

    def handle(self, *args, **options):
        existing = {n.lower() for n in Student.objects.filter(is_active=True).values_list("full_name", flat=True)}
        to_add = [n for n in STUDENT_NAMES if n.lower() not in existing]
        skipped = len(STUDENT_NAMES) - len(to_add)

        for i, n in enumerate(to_add, 1):
            self.stdout.write(f"  {i:>3}. {n}")
        if skipped:
            self.stdout.write(f"Skipped {skipped} already on the site.")
        if not to_add:
            self.stdout.write(self.style.SUCCESS("Nothing new to add."))
            return
        if options["dry_run"]:
            self.stdout.write(self.style.WARNING(f"Dry run: {len(to_add)} would be added. Nothing changed."))
            return
        with transaction.atomic():
            Student.objects.bulk_create([Student(full_name=n) for n in to_add])
        self.stdout.write(self.style.SUCCESS(f"Added {len(to_add)} student(s)."))
