#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAZE HWID SPOOFER (Safe Python Wrapper)
"""
import os
import sys
import time
import random
import re
import subprocess
import ctypes
import json
import winreg

# ==========================================
# ОПРЕДЕЛЕНИЕ ПУТЕЙ (ДЛЯ EXE)
# ==========================================
# Если запущен как .exe (PyInstaller), берем папку, где лежит .exe
# Если запущен как .py, берем папку, где лежит скрипт
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

EXE_HDD_SERIAL = os.path.join(BASE_DIR, "Диски - HWID", "HardDiskSerialNumberChanger.exe")
EXE_NEOS07     = os.path.join(BASE_DIR, "Диски - HWID", "HWID Changer By Neos07.exe")
EXE_VOLUME_ID  = os.path.join(BASE_DIR, "Диски - HWID", "Volumeid.exe")
EXE_CCTOOL     = os.path.join(BASE_DIR, "CCtool 6.5", "CCtools.exe")

BANNER = r"""
 _  .-')     ('-.       .-') _   ('-.        
( \( -O )   ( OO ).-.  (  OO) )_(  OO)       
 ,------.   / . --. /,(_)----.(,------.      
 |   /`. '  | \-.  \ |       | |  .---'      
 |  /  | |.-'-'  |  |'--.   /  |  |          
 |  |_.' | \| |_.'  |(_/   /  (|  '--.       
 |  .  '.'  |  .-.  | /   /___ |  .--'       
 |  |\  \   |  | |  ||        ||  `---.      
 `--' '--'  `--' `--'`--------'`------'      
            @created by @PULSE5rp
"""

class C:
    R = "\033[91m"  # Красный
    G = "\033[92m"  # Зелёный
    Y = "\033[93m"  # Жёлтый
    W = "\033[0m"   # Сброс

# ==========================================
# СИСТЕМНЫЕ УТИЛИТЫ
# ==========================================

def setup_utf8():
    if os.name == 'nt':
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        ctypes.windll.kernel32.SetConsoleCP(65001)
        os.environ["PYTHONIOENCODING"] = "utf-8"
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass

def clear():
    os.system("cls" if os.name == "nt" else "clear")

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False

def run_as_admin():
    if not is_admin():
        print(f"{C.R}[!]{C.W} Требуются права Администратора. Запрос UAC...")
        time.sleep(1)
        params = " ".join(f'"{arg}"' if " " in arg else arg for arg in sys.argv)
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
        sys.exit(0)

def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd], capture_output=True, text=True)

# ==========================================
# БЭКЕНД MAC-АДРЕСА
# ==========================================

def get_adapters():
    cmd = "Get-NetAdapter | Where-Object { $_.Virtual -eq $false } | Select-Object Name, MacAddress, InterfaceGuid | ConvertTo-Json -Compress"
    r = ps(cmd)
    out = (r.stdout or "").strip()
    if not out: return []
    try:
        data = json.loads(out)
        return [data] if isinstance(data, dict) else data
    except Exception:
        return []

def validate_mac(mac):
    return bool(re.fullmatch(r"([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}", mac))

def random_mac():
    first = (random.randint(0, 255) | 0x02) & 0xFE
    rest = [random.randint(0, 255) for _ in range(5)]
    return ":".join(f"{b:02x}" for b in [first] + rest)

def change_mac(adapter_name, new_mac):
    adapters = get_adapters()
    adapter = next((a for a in adapters if a.get("Name") == adapter_name), None)
    if not adapter:
        print(f"{C.R}[!]{C.W} Адаптер не найден.")
        return False

    base_key = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e972-E325-11CE-BFC1-08002BE10318}"
    guid = adapter["InterfaceGuid"].strip("{}").lower()
    target_key = None

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base_key) as k:
            for i in range(100):
                try:
                    sub = winreg.EnumKey(k, i)
                    if not sub.isdigit(): continue
                    
                    with winreg.OpenKey(k, sub) as sk:
                        try:
                            nc = winreg.QueryValueEx(sk, "NetCfgInstanceId")[0]
                            if nc.strip("{}").lower() == guid:
                                target_key = f"{base_key}\\{sub}"
                                break
                        except FileNotFoundError:
                            pass
                except OSError:
                    break
    except Exception as e:
        print(f"{C.R}[!]{C.W} Ошибка реестра: {e}")
        return False

    if not target_key:
        print(f"{C.R}[!]{C.W} Ключ реестра для адаптера не найден.")
        return False

    mac_hex = new_mac.replace(":", "").upper()
    print(f"{C.Y}[*]{C.W} Запись нового MAC в реестр...")
    
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, target_key, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "NetworkAddress", 0, winreg.REG_SZ, mac_hex)
    except PermissionError:
        print(f"{C.R}[!]{C.W} Нет прав для записи в реестр. Запустите от админа.")
        return False

    print(f"{C.Y}[*]{C.W} Перезапуск сетевого адаптера (займет пару секунд)...")
    safe_name = adapter_name.replace("'", "''")
    ps(f"Restart-NetAdapter -Name '{safe_name}' -Confirm:$false")
    time.sleep(2)
    return True

# ==========================================
# МЕНЮ И ЛОГИКА
# ==========================================

def menu_mac_changer():
    clear()
    print(C.R + "--- СМЕНА MAC-АДРЕСА ---" + C.W)
    adapters = get_adapters()
    
    if not adapters:
        print(f"{C.R}[!]{C.W} Сетевые адаптеры не найдены.")
        input("\nНажмите Enter...")
        return

    for i, a in enumerate(adapters, 1):
        print(f"[{i}] {a.get('Name')} (Текущий MAC: {a.get('MacAddress')})")
    print("[0] Назад")

    choice = input(f"\n{C.Y}Выбери адаптер > {C.W}").strip()
    if not choice.isdigit() or int(choice) == 0 or int(choice) > len(adapters):
        return

    selected_adapter = adapters[int(choice) - 1]["Name"]
    
    print(f"\n1. Сгенерировать случайный MAC")
    print(f"2. Ввести вручную")
    mac_choice = input(f"{C.Y}Выбор > {C.W}").strip()

    new_mac = ""
    if mac_choice == "1":
        new_mac = random_mac()
        print(f"{C.Y}[*]{C.W} Сгенерирован MAC: {new_mac}")
    elif mac_choice == "2":
        new_mac = input("Введите MAC (xx:xx:xx:xx:xx:xx): ").strip().lower()
        if not validate_mac(new_mac):
            print(f"{C.R}[!]{C.W} Неверный формат MAC.")
            input("\nНажмите Enter...")
            return
    else:
        return

    if change_mac(selected_adapter, new_mac):
        print(f"{C.G}[+]{C.W} MAC успешно изменен на {new_mac}!")
    else:
        print(f"{C.R}[!]{C.W} Не удалось изменить MAC.")
    
    input("\nНажмите Enter для возврата...")

def launch_exe(path):
    """Запуск exe по абсолютному пути"""
    if os.path.exists(path):
        print(f"{C.Y}[*]{C.W} Запуск {os.path.basename(path)}...")
        try:
            # cwd=os.path.dirname(path) нужен, чтобы старые программы видели свои конфиги рядом с собой
            subprocess.Popen([path], cwd=os.path.dirname(path))
            time.sleep(1)
        except Exception as e:
            print(f"{C.R}[!]{C.W} Ошибка запуска: {e}")
            print(f"{C.Y}[i]{C.W} Файл не запустился. Возможно, его блокирует Защитник Windows.")
    else:
        print(f"{C.R}[!]{C.W} Файл не найден!")
        print(f"{C.Y}[i]{C.W} Проверьте, что по пути '{path}' есть файл.")
    
    input("\nНажмите Enter для возврата в меню...")

def main_menu():
    while True:
        clear()
        print(C.R + BANNER + C.W)
        print(C.R + "--- RAZE HWID SPOOFER ---" + C.W)
        print("[1] Сменить MAC (через скрипт)")
        print("[2] HardDiskSerialNumberChanger")
        print("[3] HWID Changer (Neos07)")
        print("[4] VolumeID")
        print("[5] CCtool 6.5")
        print("[0] Выход\n")

        choice = input(f"{C.Y}Выбор > {C.W}").strip()

        if choice == "1":
            menu_mac_changer()
        elif choice == "2":
            launch_exe(EXE_HDD_SERIAL)
        elif choice == "3":
            launch_exe(EXE_NEOS07)
        elif choice == "4":
            launch_exe(EXE_VOLUME_ID)
        elif choice == "5":
            launch_exe(EXE_CCTOOL)
        elif choice == "0":
            sys.exit(0)

if __name__ == "__main__":
    setup_utf8()
    run_as_admin()
    try:
        main_menu()
    except KeyboardInterrupt:
        sys.exit(0)