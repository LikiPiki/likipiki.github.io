---
title: Разблокировка загрузчика nRFMicro 1.4
date: 2021-04-01T20:52:39.000+03:00
description: Разблокировка загрузчика nRFMicro 1.4 на Linux
tags:
- Keyboard
- NRFMicro
- ZMK
- Linux
author:
- likipiki
categories:
- keyboards
ShowToc: true
cover:
  image: "/posts/nrfbootloader/nrf.jpeg"
  alt: "Плата nRFMicro 1.4"
editPost:
    URL: "https://github.com/LikiPiki/likipiki.github.io/edit/main/content"
    Text: "Предложить изменения"
    appendFilePath: true
---
## Подготовка

Я использую Linux, поэтому команды ниже привожу для этой системы. Для начала установим зависимости:

Arch Linux:
```
sudo pacman -S stlink arm-none-eabi-gdb
```

macOS:
```
brew install stlink arm-none-eabi-gdb lsusb
```
## Необходимые файлы

1. Для Black Magic (`v1.6.1-382-gf10ccfd-dirty`) — [`blackmagic_dfu.bin`](/posts/files/blackmagic_dfu.bin) и [`blackmagic.bin`](/posts/files/blackmagic.bin).
2. Для nRF52840 — [`bootloader.hex`](/posts/files/bootloader.hex) версии `0.2.11` или [`led_bootloader.hex`](/posts/files/led_bootloader.hex) версии `0.5.0-dirty`.

Во втором варианте при ресете и в режиме бутлоадера мигает синий светодиод
на плате nRFMicro. Если выбрали его, переименуйте файл в `bootloader.hex`.
Команды ниже одинаковые для обоих вариантов. Это сборки из моего примера;
совместимость со своей платой проверьте в [wiki nRFMicro](https://github.com/joric/nrfmicro/wiki/Bootloader).

Для удобства можно закинуть все файлы в одну папку, все последующие команды запускать из нее.

```bash
./nrf/
  |  bootloader.hex
  |  blackmagic_dfu.bin
  |  blackmagic.bin
```

## Делаем из BluePill Blackmagic

Подключаем ST-Link к BluePill, `boot0` ставим в положение `1`. Зашиваем два бинарника следующими командами:
```bash
st-flash write blackmagic_dfu.bin 0x08000000
st-flash write blackmagic.bin 0x08002000
```
После успешной прошивки переставляем `boot0` в положение `0` и подключаем BluePill к компьютеру по USB.

Проверим, что устройство появилось:
```
lsusb
```

Black Magic должен появиться в списке USB устройств.

```
...
Bus 001 Device 009: ID 1d50:6018 OpenMoko, Inc. Black Magic Debug Probe (Application)
...
```

## Разблокировка загрузчика nRF52840

Посмотрим порты, которые используются Black Magicом:
```bash
sudo dmesg | grep tty

[ 6813.936071] cdc_acm 1-3:1.0: ttyACM0: USB ACM device
[ 6813.941697] cdc_acm 1-3:1.2: ttyACM1: USB ACM device
```

> На macOS список последовательных портов можно посмотреть командой `ls /dev/tty.*`.

В последних подключенных устройствах мы увидим следующее:

* `ttyACM0` --- Black Magic GDB server
* `ttyACM1` --- Black Magic UART Port

Для загрузки бутлоадера в nRFMicro нам нужен только GDB server. Поэтому дальше я буду использовать `/dev/ttyACM0`.

Подключаем джамперы к `STM32F103C8T6` Black Magic. `B14` --- `SWD`, `A5` ---
`SWC`. Вторые концы джамперов соединяем с соответствующими контактами на nRFMicro.

Команда `erase_mass` стирает прежнюю прошивку и данные из флеш-памяти микроконтроллера.
Вот как выглядел мой запуск:

```bash
sudo arm-none-eabi-gdb --batch -ex "target extended-remote /dev/ttyACM0" -ex "mon swdp_scan" -ex "att 1" -ex "mon erase_mass"

Target voltage: unknown
Available Targets:
No. Att Driver
 1      Nordic nRF52 M3/M4
 2      Nordic nRF52 Access Port
0x00000a60 in ?? ()
erase..
Error erasing flash with vFlashErase packet
Can't detach process.
```

В этом логе GDB сообщил об ошибке `Error erasing flash`. Такой вывод не подтверждает
успешное стирание. Если видите эту ошибку, проверьте питание и контакты SWD
по [списку ниже](#проблемы-и-их-решения), прежде чем продолжать.

После успешного стирания зашиваем бутлоадер:

```bash
sudo arm-none-eabi-gdb --batch -ex "target extended-remote /dev/ttyACM0" -ex "mon swdp_scan" -ex "file bootloader.hex" -ex "att 1" -ex "mon erase" -ex load

Target voltage: unknown
Available Targets:
No. Att Driver
 1      Nordic nRF52 M3/M4
 2      Nordic nRF52 Access Port
0xfffffffe in ?? ()
erase..
Loading section .sec1, size 0xb00 lma 0x0
Loading section .sec2, size 0xf000 lma 0x1000
Loading section .sec3, size 0x10000 lma 0x10000
Loading section .sec4, size 0x5de8 lma 0x20000
Loading section .sec5, size 0x70c8 lma 0xf4000
Loading section .sec6, size 0x8 lma 0x10001014
Start address 0x00000000, load size 182712
Transfer rate: 27 KB/sec, 966 bytes/write.
[Inferior 1 (Remote target) detached]
```

Если все сделано правильно, то можно перевоткнуть USB-C у прожоры. После этого
на компьютере появится Mass Storage Device в который можно будет заливать
прошивку для клавиатуры.

## Проблемы и их решения

> #### 1. Модуль не прошивается

Если модуль не прошивается или не стирается бутлоадер, отключите питание и
проверьте мультиметром плату на короткое замыкание. Если замыкания нет,
подключите питание и измерьте напряжение между `GND` и `VCC` — на моей плате около 3,3 В.

Проверьте пайку контактов 37 — `SWD` (SWDIO) и 39 — `SWC` (SWCLK). Это два вывода около пина `0.09`.

![SWD пады](/posts/nrfbootloader/swdfix.png)

> #### 2. Не работает OLED дисплей

Скорее всего не допаяны пины шины `I2C`, это внутренние два пада (28, 30) на модуле.
Пройдитесь хорошо по ним паяльником с флюсом, если у вас есть тонкое жало,
можно залезть им в сквозное отверстие и хорошо прогреть.

![I2C пады](/posts/nrfbootloader/i2cfix.png)

## Ссылки
- [Сборка nRFMicro 1.4]({{< ref "nrfBuild.md" >}})
