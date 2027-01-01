---
title: "QMK. Сборка и прошивка"
date: 2021-04-29T09:54:44+03:00
description: "Сборка и прошивка QMK для Corne (crkbd) на Pro Micro: раскладки, avrdude и настройка левой и правой половинок через EEPROM."
summary: "Собираем QMK для Corne, прошиваем Pro Micro и разбираемся, как клавиатура отличает левую половинку от правой."
categories:
- keyboards
tags:
- keyboard
- QMK
author:
- likipiki
ShowToc: true
TocOpen: false
draft: false
---
## Сборка из официального репозитория

> Примеры и вывод команд в этом посте относятся к **QMK 0.12.41** и Pro Micro на ATmega32U4.
> В актуальном репозитории уже нет раскладки `edvorakjp` для `crkbd`, поэтому ниже я указал версию из примера.
> Для новой установки начните с [актуальной документации QMK](https://docs.qmk.fm/newbs_getting_started).

Для начала вам понадобится установить несколько утилит:
- `git` --- для работы с репозиторием QMK
- `make` --- утилита для сборки `QMK` прошивки
- `avrdude` --- утилита для прошивки микроконтроллеров `Atmel`

Пример установки для операционной системы Arch Linux и пакетного менеджера
pacman:

```bash
sudo pacman -S git make avrdude
```

Если вы используете другую операционную систему или пакетный менеджер, то
процесс установки будет отличаться.

## Шаг 1. Клонируем репозиторий QMK

```
git clone --branch 0.12.41 https://github.com/qmk/qmk_firmware.git
cd qmk_firmware
```

## Шаг 2. Устанавливаем подмодули
```
git submodule update --init --recursive
```

## Шаг 3. Устанавливаем зависимости

В 2021 году я устанавливал зависимости через `bash ./util/qmk_install.sh`.
В [скрипте для Arch Linux из этой версии](https://github.com/qmk/qmk_firmware/blob/0.12.41/util/install/arch.sh)
жёстко задан старый `avr-gcc 8.3.0`, а `pacman` запускается без подтверждения.
На современной системе лучше [настроить окружение по инструкции QMK](https://docs.qmk.fm/newbs_getting_started)
и не запускать старый установщик поверх него.

## Шаг 4. Сборка прошивки для клавиатуры
### Структура файлов

В папке [keyboards](https://github.com/qmk/qmk_firmware/tree/0.12.41/keyboards)
лежат файлы клавиатур, доступных для сборки. Вот как устроена папка с
раскладками у [crkbd](https://github.com/qmk/qmk_firmware/tree/0.12.41/keyboards/crkbd/keymaps):

```bash
keyboards/crkbd/keymaps/
  default/
    |  config.h
    |  rules.mk
    |  keymap.c
```

В каждом кеймапе содержатся настройки и раскладка `keymap.c`.

### Сборка
Для сборки используется команда `make`. В общем виде это можно записать так:
```bash
make клавиатура:раскладка
```
Если не указывать раскладку то соберется с раскладкой `default`. А вот так можно
собрать прошивку для клавиатуры `crkbd` с раскладкой `edvorakjp`.

```bash
make crkbd:edvorakjp
```

```
QMK Firmware 0.12.41
Making crkbd/rev1/legacy with keymap edvorakjp
...
Creating load file for flashing: .build/crkbd_rev1_legacy_edvorakjp.hex  [OK]
Copying crkbd_rev1_legacy_edvorakjp.hex to qmk_firmware folder           [OK]
Checking file size of crkbd_rev1_legacy_edvorakjp.hex                    [OK]
 * The firmware size is fine - 24770/28672 (86%, 3902 bytes free)
```

В результате сборки мы получим файл `crkbd_rev1_legacy_edvorakjp.hex` в
директории `.build`. Копия появится в корне `qmk_firmware`.

## Шаг 5. Прошивка

В обоих случаях подключаем промикру к компьютеру по USB. Когда нажимать
ресет, зависит от способа прошивки.

### Способ 1

Собираем (keymap default) и сразу прошиваем:
```
make crkbd:default:flash
```

```bash
QMK Firmware 0.12.41
Making crkbd/rev1/legacy with keymap default and target flash

avr-gcc (GCC) 8.3.0
Copyright (C) 2018 Free Software Foundation, Inc.
This is free software; see the source for copying conditions.  There is NO
warranty; not even for MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

Size before:
   text	   data	    bss	    dec	    hex	filename
      0	  21766	      0	  21766	   5506	.build/crkbd_rev1_legacy_default.hex

Copying crkbd_rev1_legacy_default.hex to qmk_firmware folder         [OK]
Checking file size of crkbd_rev1_legacy_default.hex                  [OK]
 * The firmware size is fine - 21766/28672 (75%, 6906 bytes free)
Detecting USB port, reset your controller now........
```
Теперь нужно только нажать ресет на промикре и подождать пока прошивка
загрузится.

### Способ 2
Если хотите залить готовый файл через `avrdude`, сначала соберите нужную
раскладку. Для примера ниже это `make crkbd:default`. Проверяем подключение:

```
lsusb
```

В списке устройств должна появиться наша подключенная промикра:

```
...
Bus 001 Device 004: ID 2341:0037 Arduino SA Arduino Micro
...
```

Посмотрим на каком порту она находится с помощью команды:

```
sudo dmesg | grep tt
```

Вводим пароль от `sudo` и в самом конце вывода (последнее подключенное в USB
устройство) получаем что-то наподобие такого:
```bash
[ 5154.894321] cdc_acm 1-3:1.0: ttyACM0: USB ACM device
```

У меня загрузчик промикры появился на порту `/dev/ttyACM0`. У вас порт
может быть другим. После ресета на запуск `avrdude` есть всего несколько секунд.

Прошиваем (обязательно жмем ресет на промикре перед этим).
```bash
avrdude -p atmega32u4 -P /dev/ttyACM0 -c avr109  -e -U flash:w:crkbd_rev1_legacy_default.hex
```

### Сплит клавиатуры

Этот шаг нужен, только если клавиатура определяет сторону по данным в EEPROM
([`EE_HANDS`](https://docs.qmk.fm/features/split_keyboard#handedness-by-eeprom)).
В [конфигурации `crkbd:default` из примера](https://github.com/qmk/qmk_firmware/blob/0.12.41/keyboards/crkbd/keymaps/default/config.h)
по умолчанию выбран `MASTER_LEFT`. Для варианта с EEPROM вместо `MASTER_LEFT`
включите `EE_HANDS`, пересоберите прошивку и залейте её на обе половинки.

Теперь запишем в EEPROM каждой промикры, с какой стороны она стоит.
Файлы [eeprom-lefthand.eep](https://github.com/qmk/qmk_firmware/blob/0.12.41/quantum/split_common/eeprom-lefthand.eep)
и [eeprom-righthand.eep](https://github.com/qmk/qmk_firmware/blob/0.12.41/quantum/split_common/eeprom-righthand.eep)
уже есть в репозитории. Команды запускаем из корня `qmk_firmware`.
Подключаем половинки по одной, перед каждой записью проверяем порт и нажимаем ресет.

Прошиваем (EEPROM) левой половинки:
```
avrdude -p atmega32u4 -P /dev/ttyACM0 -c avr109 -U eeprom:w:quantum/split_common/eeprom-lefthand.eep
```

Прошиваем (EEPROM) правой половинки:
```
avrdude -p atmega32u4 -P /dev/ttyACM0 -c avr109 -U eeprom:w:quantum/split_common/eeprom-righthand.eep
```

## Ссылки
- [Официальный репозиторий QMK](https://github.com/qmk/qmk_firmware)
