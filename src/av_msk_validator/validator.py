r"""
Ядро валидатора AV_MSK.

Проверяет целостность XML-фида и связей «запись → изображение».
Не зависит от конкретных путей — всё передаётся аргументами.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

IMAGE_EXTENSIONS: frozenset[str] = frozenset(
    {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg", ".bmp"}
)


@dataclass
class ValidationResult:
    """Результат валидации: успех/неуспех + человекочитаемые сообщения."""

    ok: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict[str, object] = field(default_factory=dict)


def _is_image_reference(value: str) -> bool:
    value_lower = value.lower()
    return any(ext in value_lower for ext in IMAGE_EXTENSIONS)


def _normalize_path(value: str) -> str:
    """
    Имя файла из ссылки.

    Подписанные ссылки Яндекс Диска несут имя в query, а не в пути:
        .../disk/<hash>/<ts>/<sig>?...&filename=a.jpg&...
    Отрезание query давало подпись вместо имени, и валидатор браковал все
    фото. Замерено 2026-12-08 на живом фиде.
    """
    value = value.strip()
    match = re.search(r"[?&]filename=([^&]+)", value)
    if match:
        return unquote(match.group(1))
    return Path(value.split("?")[0]).name


def _collect_image_references(root: ET.Element) -> set[str]:
    refs: set[str] = set()
    for elem in root.iter():
        for attr_value in elem.attrib.values():
            if _is_image_reference(attr_value):
                refs.add(_normalize_path(attr_value))
        if elem.text and _is_image_reference(elem.text):
            refs.add(_normalize_path(elem.text))
    return refs


def validate(
    feed_path: Path,
    images_dir: Path | None = None,
    *,
    image_names: set[str] | None = None,
) -> ValidationResult:
    """
    Проверяет фид и известные имена изображений.

    Источник имён — папка (images_dir) ИЛИ манифест хранилища (image_names).
    Логика сверки одна и та же: множества имён. Когда фото живут в S3,
    тащить 2.2 ГБ на диск ради сравнения имён незачем — замер 2026-12-15:
    клон data-репо 59–136 с.
    """
    result = ValidationResult()

    # 1. Фид существует и не пустой
    if not feed_path.exists():
        result.ok = False
        result.errors.append(f"Файл фида не найден: {feed_path}")
        return result
    if feed_path.stat().st_size == 0:
        result.ok = False
        result.errors.append(f"Файл фида пустой: {feed_path}")
        return result

    # 2. XML парсится
    try:
        tree = ET.parse(feed_path)
        root = tree.getroot()
    except ET.ParseError as exc:
        result.ok = False
        result.errors.append(f"Ошибка парсинга XML: {exc}")
        return result

    # 3. Статистика по тегам
    tag_counter = Counter(elem.tag for elem in root.iter())
    result.stats["total_elements"] = sum(tag_counter.values())
    result.stats["top_tags"] = tag_counter.most_common(5)

    # 4. Ссылки на изображения из XML
    xml_refs = _collect_image_references(root)
    result.stats["image_refs_in_xml"] = len(xml_refs)

    # 5. Известные имена: папка ИЛИ манифест хранилища
    from_manifest = image_names is not None
    if from_manifest:
        known = set(image_names)
    else:
        if images_dir is None:
            result.ok = False
            result.errors.append("Не указан источник изображений: ни папка, ни манифест")
            return result
        if not images_dir.exists():
            result.ok = False
            result.errors.append(f"Папка с изображениями не найдена: {images_dir}")
            return result
        known = {
            f.name
            for f in images_dir.iterdir()
            if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS
        }
    # ключ stats сохранён для обратной совместимости с CLI и тестами
    result.stats["image_files_on_disk"] = len(known)

    # 6. Сравнение множеств — не зависит от источника имён
    where = "в хранилище" if from_manifest else "на диске"
    place = "В хранилище" if from_manifest else "На диске"
    missing = xml_refs - known
    unused = known - xml_refs

    if missing:
        result.ok = False
        result.errors.append(f"В XML упомянуты, но отсутствуют {where}: {len(missing)}")
        for name in sorted(missing)[:10]:
            result.errors.append(f"  - {name}")
        if len(missing) > 10:
            result.errors.append(f"  ... и ещё {len(missing) - 10}")

    if unused:
        result.warnings.append(f"{place} есть, но не упомянуты в XML: {len(unused)}")
        for name in sorted(unused)[:5]:
            result.warnings.append(f"  - {name}")

    return result
