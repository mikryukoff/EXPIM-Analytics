#!/usr/bin/env bash
set -u

fail() {
    printf '\n%s\n' "$1" >&2
    if [[ -t 0 ]]; then
        read -r -p 'Нажмите Enter для выхода...' _ || true
    fi
    exit 1
}

confirm() {
    local answer
    read -r -p "$1 [y/N] " answer || return 1
    [[ "$answer" == [yY] || "$answer" == [yY][eE][sS] ]]
}

cd -- "$(dirname -- "${BASH_SOURCE[0]}")" ||
    fail 'Не удалось открыть папку проекта. Распакуйте архив полностью.'
printf 'EXPIM Analytics\n'

uv_install_dir="$HOME/.local/share/expim-analytics/uv"
if command -v uv >/dev/null 2>&1; then
    uv_exe="$(command -v uv)"
elif [[ -x "$uv_install_dir/uv" ]]; then
    uv_exe="$uv_install_dir/uv"
elif [[ -x "$HOME/.local/bin/uv" ]]; then
    uv_exe="$HOME/.local/bin/uv"
elif [[ -x "$HOME/.cargo/bin/uv" ]]; then
    uv_exe="$HOME/.cargo/bin/uv"
else
    printf 'uv не найден. Можно установить официальный uv 0.10.8 для текущего пользователя.\n'
    confirm 'Установить uv?' || fail 'Запуск отменён.'
    installer="$(mktemp)" || fail 'Не удалось создать временный файл.'
    trap 'rm -f -- "$installer"' EXIT
    if command -v curl >/dev/null 2>&1; then
        curl --fail --silent --show-error --location --connect-timeout 15 --max-time 180 --proto '=https' \
            --proto-redir '=https' https://astral.sh/uv/0.10.8/install.sh \
            --output "$installer" || fail 'Не удалось скачать uv. Проверьте интернет.'
    elif command -v wget >/dev/null 2>&1; then
        wget --https-only --timeout=30 --tries=2 -O "$installer" https://astral.sh/uv/0.10.8/install.sh ||
            fail 'Не удалось скачать uv. Проверьте интернет.'
    else
        fail 'Для скачивания uv необходим curl или wget.'
    fi
    UV_UNMANAGED_INSTALL="$uv_install_dir" sh "$installer" ||
        fail 'Не удалось установить uv. Проверьте сообщения выше.'
    uv_exe="$uv_install_dir/uv"
fi

"$uv_exe" --version || fail 'Не удалось запустить uv.'
export UV_PROJECT_ENVIRONMENT=.venv
export UV_PYTHON_DOWNLOADS=never
if ! "$uv_exe" python find --no-python-downloads 3.13 >/dev/null 2>&1; then
    printf 'Python 3.13 не найден. uv может скачать его для текущего пользователя.\n'
    confirm 'Установить Python 3.13?' || fail 'Запуск отменён.'
    export UV_PYTHON_DOWNLOADS=automatic
fi

printf 'Проверяем зависимости по uv.lock. При первом запуске нужен интернет.\n'
"$uv_exe" sync --locked --no-dev --inexact --python 3.13 ||
    fail 'Не удалось подготовить Python 3.13 или зависимости. Проверьте сообщения выше.'
printf 'Запускаем приложение. Для остановки нажмите Ctrl+C.\n'
.venv/bin/python main.py "$@" || fail 'EXPIM Analytics завершился с ошибкой.'
