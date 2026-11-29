import subprocess
import sys
import ctypes
import re
import time

# run in VM. changing mac can drop your network connection.

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

if not is_admin():
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()

RED = "\033[91m"
RESET = "\033[0m"

def get_adapters():
    # Получаем список сетевых адаптеров через wmic (работает из коробки)
    cmd = 'powershell -Command "Get-NetAdapter | Select-Object -ExpandProperty Name"'
    out = subprocess.check_output(cmd, shell=True).decode('cp866', errors='ignore')
    adapters = [line.strip() for line in out.split('\n') if line.strip() and "NetConnectionID" not in line]
    return adapters

def change_mac(adapter, new_mac):
    # Форматируем мак (без двоеточий и дефисов)
    new_mac_clean = re.sub(r'[^0-9A-Fa-f]', '', new_mac)
    if len(new_mac_clean) != 12:
        print(f"{RED}[!] Неверный формат MAC. Нужно 12 символов (например 001122334455).{RESET}")
        return

    print(f"{RED}[*] Отключаем адаптер {adapter}...{RESET}")
    subprocess.run(f'netsh interface set interface name="{adapter}" admin=disable', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)

    print(f"{RED}[*] Меняем реестр...{RESET}")
    reg_cmd = f'reg add "HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control\\Class\\{{4d36e972-e325-11ce-bfc1-08002be10318}}\\0001\\Ndi\\params\\NetworkAddress" /v default /t REG_SZ /d {new_mac_clean} /f'
    subprocess.run(reg_cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # На некоторых системах нужно пройтись по всем ключам 000X, но 0001 обычно хватает для тестов
    print(f"{RED}[*] Включаем адаптер обратно...{RESET}")
    subprocess.run(f'netsh interface set interface name="{adapter}" admin=enable', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"{RED}[+] Готово. Перезапусти сеть или ребутнись, чтобы применилось.{RESET}")

def main():
    while True:
        print(f"\n{RED}--- СМЕНА MAC-АДРЕСА ---{RESET}")
        adapters = get_adapters()
        
        if not adapters:
            print(f"{RED}[!] Адаптеры не найдены.{RESET}")
            break

        for i, ad in enumerate(adapters, 1):
            print(f" {RED}[{i}]{RESET} {ad}")
        
        print(f" {RED}[0]{RESET} Назад")
        
        choice = input(f"\n{RED}Выбери адаптер > {RESET}").strip()
        
        if choice == "0":
            break
        elif choice.isdigit() and 1 <= int(choice) <= len(adapters):
            adapter_name = adapters[int(choice)-1]
            mac_input = input(f"{RED}Введи новый MAC (например 001122334455) > {RESET}").strip()
            if mac_input:
                change_mac(adapter_name, mac_input)
            else:
                print(f"{RED}[!] Пустой ввод.{RESET}")
        else:
            print(f"{RED}[!] Неверный выбор.{RESET}")

if __name__ == "__main__":
    main()