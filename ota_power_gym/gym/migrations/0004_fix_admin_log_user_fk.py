from django.db import migrations


def fix_admin_log_user_fk(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != 'sqlite':
        return

    with connection.cursor() as cursor:
        cursor.execute("PRAGMA foreign_key_list('django_admin_log')")
        fk_rows = cursor.fetchall()
        if not any(row[2] == 'auth_user' for row in fk_rows):
            return

        cursor.execute("PRAGMA foreign_keys=OFF")
        cursor.execute(
            """
            CREATE TABLE django_admin_log_new (
                id integer NOT NULL PRIMARY KEY AUTOINCREMENT,
                object_id text NULL,
                object_repr varchar(200) NOT NULL,
                action_flag smallint unsigned NOT NULL CHECK (action_flag >= 0),
                change_message text NOT NULL,
                content_type_id integer NULL REFERENCES django_content_type (id) DEFERRABLE INITIALLY DEFERRED,
                user_id bigint NOT NULL REFERENCES gym_user (id) DEFERRABLE INITIALLY DEFERRED,
                action_time datetime NOT NULL
            )
            """
        )
        cursor.execute(
            """
            INSERT INTO django_admin_log_new (
                id, object_id, object_repr, action_flag, change_message, content_type_id, user_id, action_time
            )
            SELECT
                id, object_id, object_repr, action_flag, change_message, content_type_id, user_id, action_time
            FROM django_admin_log
            """
        )
        cursor.execute("DROP TABLE django_admin_log")
        cursor.execute("ALTER TABLE django_admin_log_new RENAME TO django_admin_log")
        cursor.execute(
            "CREATE INDEX django_admin_log_content_type_id_c4bce8eb ON django_admin_log (content_type_id)"
        )
        cursor.execute("CREATE INDEX django_admin_log_user_id_c564eba6 ON django_admin_log (user_id)")
        cursor.execute("PRAGMA foreign_keys=ON")


class Migration(migrations.Migration):
    atomic = False

    dependencies = [
        ('admin', '0003_logentry_add_action_flag_choices'),
        ('gym', '0003_create_user_model'),
    ]

    operations = [
        migrations.RunPython(fix_admin_log_user_fk, migrations.RunPython.noop),
    ]

