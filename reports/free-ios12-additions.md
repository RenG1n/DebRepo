# Бесплатные приложения для iOS 12.5.8 (rootful, arm64)

Добавлены в `pool/` только бесплатные пакеты, которые разрешено распространять
(свободные лицензии, официальные релизы авторов).

## Добавлено

| Пакет | Package | Версия | Архитектура | Зависимости | Лицензия | Источник |
|---|---|---|---|---|---|---|
| Senko | `com.senko.daemon` | 4.5.0-stable | all (armv7 + arm64 + arm64e) | firmware (>= 4.3) | GPL-2.0 | https://github.com/sqmrak/senko/releases/tag/v4.5.0-stable |
| Kodi-iOS (64-bit) | `org.xbmc.kodi-ios64` | 18.9-0 | iphoneos-arm | firmware (>= 9.0) | GPL-2.0 | https://mirrors.kodi.tv/releases/darwin/ios-arm64/org.xbmc.kodi-ios_18.9-0_iphoneos-arm64.deb |

Оба пакета совместимы с iOS 12.5.8 (arm64). `postinst` Senko сам определяет
rootful-окружение (unc0ver/Chimera) и кладёт приложение в `/Applications`,
а бинарники — в `/usr/bin`.

## Уже было в репозитории

- **VLESS Core App** (`com.vlesscore.app`, 0.6.6-1, iphoneos-arm) — файл
  `pool/com.vlesscore.app_iphoneos-arm.deb` совпадает с официальным релизом
  https://github.com/notfence/vless-core-app/releases/tag/v0.6.6 (sha256
  совпадает). Поддерживает iOS 5–14, rootful.

## Пропущено

- **Shadowrocket** — платное приложение App Store, распространять нельзя.
- **LegacyRay** — бесплатный (GPL-2.0), но собран только для armv7 / iOS 4–7.x
  (https://github.com/LR-Vensuki/LegacyRay), на arm64 iOS 12.5.8 не работает.
- **AppStore++** (`com.cokepokes.appstoreplusplus`) — бесплатный, но
  проприетарный и не предназначен для перепаковки/зеркалирования; официальный
  источник: https://cokepokes.github.io/
- **AppSync Unified** — заменён на официальную rootful-сборку
  `ai.akemi.appsyncunified` 116.0 `iphoneos-arm` из релиза
  https://github.com/akemin-dayo/AppSync/releases/tag/116.0
  (Depends: firmware >= 5.0, <= 18.2; файлы в `/Library/MobileSubstrate` и
  `/usr/bin`). Подходит для iPhone 6 / iOS 12.5.8 (rootful).
