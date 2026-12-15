# Changelog

Все заметные изменения в этом проекте документируются в этом файле.

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/),
проект придерживается [Semantic Versioning](https://semver.org/lang/ru/).

## [Unreleased]

## [1.0.3] - 2026-12-15

### Added
- `validate(..., image_names=...)`: имена изображений можно брать из манифеста
  хранилища, а не только из папки на диске. Логика сверки множеств не изменилась.
- CLI `--images-manifest PATH`: JSON-манифест, ключи — имена файлов. Побеждает `--images`.
- 12 новых тестов (эквивалентность папки и манифеста, приоритет, ошибки чтения).

### Changed
- Сообщения называют источник честно: «в хранилище» против «на диске».

### Fixed
- Версия в `pyproject.toml` приведена к тегу. Release падал на страже версии
  для v1.0.1 и v1.0.2 — теперь совпадают.


## [1.0.0] - 2026-11-16

### Added
- Ядро валидатора: проверка XML-фида и целостности связей «запись → изображение».
- CLI-интерфейс: команда `av-msk-validate` с параметрами `--feed`, `--images`, `--strict`.
- Публичное API: `from av_msk_validator import validate, ValidationResult`.
- 11 тестов (unit + CLI), покрытие 93%.
- GitHub Actions CI: lint (ruff) + tests на Python 3.10/3.11/3.12 + сборка пакета.
- GitHub Actions Release: публикация при пуше semver-тега.
- Composite Action `action.yml` для использования в CI других проектов.
- Документация в README.

### Changed
- Версия зафиксирована на `ruff==0.17.5` для воспроизводимости.
- Явный `select` в `[tool.ruff.lint]`: `["E", "F", "I", "UP", "RUF"]`.

[Unreleased]: https://github.com/Nemets87/AV_MSK_VALIDATOR/compare/v1.0.3...HEAD
[1.0.3]: https://github.com/Nemets87/AV_MSK_VALIDATOR/releases/tag/v1.0.3
[1.0.0]: https://github.com/Nemets87/AV_MSK_VALIDATOR/releases/tag/v1.0.0
