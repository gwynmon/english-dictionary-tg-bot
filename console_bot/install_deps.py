from pathlib import Path
import subprocess
import sys

REQUIREMENTS_FILE = Path(__file__).parent / 'requirements.txt'
PACKAGES = {
    'requests': 'requests',
    'bs4': 'beautifulsoup4',
    'googletrans': 'googletrans==4.0.0-rc1',
}


def check_import(name: str) -> bool:
    try:
        __import__(name)
        return True
    except ImportError:
        return False


def install_requirements() -> None:
    if not REQUIREMENTS_FILE.exists():
        print(f'Файл requirements.txt не найден: {REQUIREMENTS_FILE}')
        sys.exit(1)

    print('Устанавливаем зависимости...')
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', str(REQUIREMENTS_FILE)])


def main() -> None:
    missing = []
    for module_name, package_name in PACKAGES.items():
        if not check_import(module_name):
            missing.append(package_name)

    if not missing:
        print('Все необходимые библиотеки установлены.')
        return

    print('Отсутствуют библиотеки:')
    for package in missing:
        print(f' - {package}')

    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', *missing])
        print('Установка завершена.')
    except subprocess.CalledProcessError as e:
        print('Ошибка при установке зависимостей:', e)
        print('Попробуйте запустить install_deps.py снова или установите пакеты вручную.')


if __name__ == '__main__':
    main()
