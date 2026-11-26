import csv

from kg_common import replace_dir, sha256_file, split_list, write_csv


def test_split_list_handles_both_semicolons():
    assert split_list("a；b; c；") == ["a", "b", "c"]


def test_write_csv_uses_utf8_bom_and_empty_string(tmp_path):
    path = tmp_path / "x.csv"
    write_csv(path, [{"id": "1", "name": "胃脘胀痛", "note": ""}], ["id", "name", "note"])
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig", newline="")))
    assert rows == [{"id": "1", "name": "胃脘胀痛", "note": ""}]


def test_sha256_file_returns_64_hex(tmp_path):
    path = tmp_path / "x.txt"
    path.write_text("abc", encoding="utf-8")
    assert len(sha256_file(path)) == 64


def test_replace_dir_swaps_contents_and_removes_backup(tmp_path):
    tmp = tmp_path / "kg.tmp"
    tmp.mkdir()
    (tmp / "new.txt").write_text("new", encoding="utf-8")
    target = tmp_path / "kg"
    target.mkdir()
    (target / "old.txt").write_text("old", encoding="utf-8")

    replace_dir(tmp, target)

    assert (target / "new.txt").read_text(encoding="utf-8") == "new"
    assert not (target / "old.txt").exists()
    assert not (tmp_path / "kg.bak").exists()
