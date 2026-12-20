from aiops.anonymize import Anonymizer


def test_masks_personal_and_secret_data_but_keeps_pids():
    anon = Anonymizer()
    text = "2026-12-20 [4242] app=odoo-87 user jane.doe@example.com from 203.0.113.7 password=hunter2 pid 4242"
    out = anon(text)
    assert "jane.doe@example.com" not in out
    assert "203.0.113.7" not in out
    assert "hunter2" not in out
    assert "4242" in out and "odoo-87" in out


def test_placeholders_are_deterministic():
    anon = Anonymizer()
    assert anon("a@b.io and a@b.io") == "<email-1> and <email-1>"
    assert anon("c@d.io") == "<email-2>"


def test_sql_literals_are_removed_but_structure_kept():
    out = Anonymizer()("UPDATE res_partner SET name='Jane Doe' WHERE id IN (1)")
    assert "Jane Doe" not in out
    assert out.startswith("UPDATE res_partner SET name='?'")


def test_loopback_and_dsn():
    out = Anonymizer()("connect 127.0.0.1 postgresql://odoo:secret@db:5432/erp")
    assert "127.0.0.1" in out
    assert "secret" not in out
