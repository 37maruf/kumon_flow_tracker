from django import forms

from .models import Student


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["full_name"]
        labels = {"full_name": "Student name"}
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control form-control-lg", "autocomplete": "off"}),
        }

    def clean_full_name(self):
        return " ".join(self.cleaned_data["full_name"].split())
