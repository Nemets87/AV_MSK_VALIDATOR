"""
Источник имён изображений: папка ИЛИ манифест.

Зачем: фото живут на S3, правда о загруженном — манифест. Тащить 2.2 ГБ
ради сравнения имён незачем. Замер 2026-12-15: клон data-репо 59–136 с,
размер 2 219 563 КБ, 5685 файлов.

Сердце набора — тест эквивалентности. Если он зелёный, замена доказана
честной, а не «вроде работает».
"""

from av_msk_validator import validate

FEED = "<root><item><image>a.jpg</image></item><item><image>b.png</image></item></root>"


def test_manifest_equals_directory(make_feed, make_images):
    feed = make_feed(FEED)
    images = make_images(["a.jpg", "b.png"])
    from_dir = validate(feed, images)
    from_manifest = validate(feed, image_names={"a.jpg", "b.png"})
    # защита от вакуума: фид обязан дать ДВЕ ссылки, иначе сравнение пустое
    assert from_dir.stats["image_refs_in_xml"] == 2
    assert from_manifest.ok == from_dir.ok
    assert from_manifest.errors == from_dir.errors
    assert from_manifest.warnings == from_dir.warnings
    assert from_manifest.stats == from_dir.stats


def test_manifest_missing_image_is_error(make_feed):
    r = validate(make_feed(FEED), image_names={"a.jpg"})
    assert r.ok is False
    assert any("отсутствуют" in e for e in r.errors)


def test_manifest_extra_image_is_warning(make_feed):
    r = validate(make_feed(FEED), image_names={"a.jpg", "b.png", "orphan.jpg"})
    assert r.ok is True
    assert any("не упомянуты" in w for w in r.warnings)


def test_manifest_message_says_store_not_disk(make_feed):
    r = validate(make_feed(FEED), image_names=set())
    assert r.ok is False
    assert any("в хранилище" in e for e in r.errors)
    assert not any("на диске" in e for e in r.errors)


def test_no_source_is_error(make_feed):
    r = validate(make_feed(FEED))
    assert r.ok is False
    assert any("источник" in e.lower() for e in r.errors)


def test_directory_call_still_works(make_feed, make_images):
    r = validate(make_feed(FEED), make_images(["a.jpg", "b.png"]))
    assert r.ok is True
    assert r.stats["image_files_on_disk"] == 2
