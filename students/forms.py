from django import forms

from .models import Student


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["full_name", "level", "enrolled_subjects"]
        labels = {
            "full_name": "Student name",
            "level": "Level",
            "enrolled_subjects": "Subject enrolled",
        }
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control form-control-lg", "autocomplete": "off"}),
            "level": forms.TextInput(
                attrs={"class": "form-control form-control-lg", "autocomplete": "off", "placeholder": "e.g. 4A"}
            ),
            "enrolled_subjects": forms.RadioSelect(attrs={"class": "btn-check"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # No blank "---------" choice: one of Math / EFL / Both must be picked.
        self.fields["enrolled_subjects"].choices = Student.SUBJECT_CHOICES

    def clean_full_name(self):
        return " ".join(self.cleaned_data["full_name"].split())

    def clean_level(self):
        return self.cleaned_data["level"].strip()
