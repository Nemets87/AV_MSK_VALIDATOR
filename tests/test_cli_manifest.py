"""
CLI: --images-manifest как альтернатива папке.

Зачем: фото на S3, правда о них — манифест. Тащить 2.2 ГБ на диск ради
сравнения имён незачем (замер 2026-12-15: клон 59–136 с).

Подписи обязаны быть честными: в режиме манифеста нельзя писать «на диске».
Мы уже обожглись на «Yandex Disk upload failed» в S3-пути.
"""

import json

from av_msk_validator.cli import main

FEED = "<root><item><image>a.jpg</image></item></root>"


def _manifest(tmp_path, names):
    mf = tmp_path / "manifest.json"
    mf.write_text(json.dumps({n: {"url": f"https://x/{n}"} for n in names}), encoding="utf-8")
    return mf


def test_cli_manifest_success(make_feed, tmp_path, capsys):
    feed = make_feed(FEED)
    mf = _manifest(tmp_path, ["a.jpg"])
    code = main(["--feed", str(feed), "--images-manifest", str(mf)])
    out = capsys.readouterr().out
    assert code == 0
    assert "Манифест изображений" in out
    # защита от вакуума: фид обязан дать одну ссылку
    assert "Упоминаний изображений в XML: 1" in out


def test_cli_manifest_missing_image(make_feed, tmp_path, capsys):
    feed = make_feed(FEED)
    mf = _manifest(tmp_path, [])
    code = main(["--feed", str(feed), "--images-manifest", str(mf)])
    out = capsys.readouterr().out
    assert code == 1
    assert "в хранилище" in out
    assert "на диске" not in out


def test_cli_manifest_not_found(make_feed, tmp_path, capsys):
    feed = make_feed(FEED)
    code = main(["--feed", str(feed), "--images-manifest", str(tmp_path / "нет.json")])
    out = capsys.readouterr().out
    assert code == 1
    assert "не найден" in out


def test_cli_manifest_bad_json(make_feed, tmp_path, capsys):
    feed = make_feed(FEED)
    mf = tmp_path / "битый.json"
    mf.write_text("{не json", encoding="utf-8")
    code = main(["--feed", str(feed), "--images-manifest", str(mf)])
    out = capsys.readouterr().out
    assert code == 1
    assert "JSON" in out


def test_cli_manifest_wins_over_directory(make_feed, make_images, tmp_path, capsys):
    """Пустая папка не должна испортить результат, если задан манифест."""
    feed = make_feed(FEED)
    empty = make_images([])
    mf = _manifest(tmp_path, ["a.jpg"])
    code = main(["--feed", str(feed), "--images", str(empty), "--images-manifest", str(mf)])
    assert code == 0


def test_cli_directory_mode_unchanged(make_feed, make_images, capsys):
    feed = make_feed(FEED)
    images = make_images(["a.jpg"])
    code = main(["--feed", str(feed), "--images", str(images)])
    out = capsys.readouterr().out
    assert code == 0
    assert "Папка изображений" in out
    assert "Файлов изображений на диске: 1" in out
