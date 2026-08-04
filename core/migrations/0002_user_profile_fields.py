from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies=[("core","0001_initial")]
    operations=[
        migrations.AddField(model_name="user",name="date_of_birth",field=models.DateField(blank=True,null=True)),
        migrations.AddField(model_name="user",name="gender",field=models.CharField(blank=True,choices=[("MALE","Nam"),("FEMALE","Nữ"),("OTHER","Khác")],max_length=10)),
    ]
