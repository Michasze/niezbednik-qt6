#!/bin/bash
# macOS with Xcode and Python 3.10+. Compatible with Apple's Bash 3.2.
set -euo pipefail
unset CDPATH
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"

fail() { printf 'Błąd: %s\n' "$*" >&2; exit 1; }
usage() { printf '%s\n' 'Użycie: bash tools/macos.sh [published|preview|snapshot]'; }
if [[ $# -gt 1 ]]; then usage >&2; exit 2; fi
mode=${1:-published}
config=Release
drafts=OFF
snapshot=OFF
name="Niezbędnik Harcerski"
token=""
case "$mode" in
    published) ;;
    preview)
        config=Debug
        drafts=ON
        name="Niezbędnik – szkice"
        token=${HPS_STRAPI_TOKEN:-}
        printf '%s\n' 'Uwaga! Paczka podglądowa zawiera nieopublikowane treści.'
        ;;
    snapshot) snapshot=ON; name="Niezbędnik – demo" ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
esac
unset HPS_STRAPI_TOKEN
[[ "$(uname -s)" == Darwin ]] || fail 'Potrzebny jest macOS. Na Linuksie skorzystaj z GitHub Actions.'
xcodebuild -version >/dev/null || fail 'Zainstaluj i uruchom Xcode. Sprawdź xcode-select -p.'
xcrun --sdk macosx --show-sdk-path >/dev/null || fail 'Brakuje SDK macOS w Xcode.'
python3 -c 'import sys; sys.exit(sys.version_info < (3,10))' ||
    fail 'Potrzebny Python 3.10 lub nowszy. Sprawdź python3 --version.'

qt_version=6.12.1
tools="$root/build-macos-tools"
venv="$tools/venv"
build="$root/build-macos-$mode"
dest="$root/out/macos"
mkdir -p "$tools" "$dest"
if [[ ! -x "$venv/bin/python" ]]; then
    python3 -m venv "$venv"
fi
export PATH="$venv/bin:$PATH"
if [[ ! -f "$tools/ready-v1" || ! -x "$venv/bin/cmake" || ! -x "$venv/bin/ninja" || ! -x "$venv/bin/aqt" ]]; then
    "$venv/bin/python" -m pip install --disable-pip-version-check \
        'cmake==4.1.3' 'ninja==1.13.2' 'aqtinstall==3.3.0'
    touch "$tools/ready-v1"
fi

# Fetch the official universal Qt binaries only when no existing kit is selected.
if [[ -n "${HPS_QT_DIR:-}" ]]; then
    qt=$HPS_QT_DIR
elif [[ -x "$HOME/Qt/$qt_version/macos/bin/macdeployqt" &&
        -f "$HOME/Qt/$qt_version/macos/plugins/imageformats/libqwebp.dylib" ]]; then
    qt="$HOME/Qt/$qt_version/macos"
else
    qt="$tools/Qt/$qt_version/macos"
    if [[ ! -f "$tools/qt-$qt_version.ready" || ! -x "$qt/bin/macdeployqt" ]]; then
        (cd "$tools" && "$venv/bin/python" -m aqt install-qt mac desktop "$qt_version" clang_64 \
            --modules qtimageformats --outputdir "$tools/Qt")
        touch "$tools/qt-$qt_version.ready"
    fi
fi
[[ -x "$qt/bin/macdeployqt" && -f "$qt/lib/cmake/Qt6/qt.toolchain.cmake" ]] ||
    fail "Nie znaleziono zestawu Qt dla macOS w $qt."
[[ -f "$qt/plugins/imageformats/libqwebp.dylib" ]] || fail 'Dodaj moduł Qt Image Formats (WebP).'
lipo "$qt/lib/QtCore.framework/Versions/A/QtCore" -verify_arch arm64 x86_64 ||
    fail 'Użyj uniwersalnej wersji Qt z obsługą arm64 i x86_64.'

# Configure each edition separately. Refresh the CMS on every actual build.
cmake -S "$root" -B "$build" -G Ninja \
    "-DCMAKE_TOOLCHAIN_FILE=$qt/lib/cmake/Qt6/qt.toolchain.cmake" \
    "-DCMAKE_PREFIX_PATH=$qt" "-DPython3_EXECUTABLE=$venv/bin/python" \
    '-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64' -DCMAKE_OSX_DEPLOYMENT_TARGET=14.4 \
    "-DCMAKE_BUILD_TYPE=$config" "-DHPS_PREVIEW_DRAFTS=$drafts" \
    "-DHPS_USE_SNAPSHOT=$snapshot" -DHPS_TESTS=OFF -DHPS_CMS_URL=https://hpsgrupa.pl
HPS_STRAPI_TOKEN="$token" cmake --build "$build" --target niezbednik --parallel 3
unset token

# Stage a fresh copy. Do not let macdeployqt modify the CMake output in place.
stage="$(mktemp -d "$build/stage.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
app="$stage/$name.app"
ditto "$build/niezbednik.app" "$app"
info="$app/Contents/Info.plist"
version="$(plutil -extract CFBundleShortVersionString raw -o - "$info")"
set_plist_string() {
    if plutil -extract "$1" raw -o - "$info" >/dev/null 2>&1; then
        plutil -replace "$1" -string "$2" "$info"
    else
        plutil -insert "$1" -string "$2" "$info"
    fi
}
set_plist_string LSMinimumSystemVersion 14.4

# Reuse the project's 512 px launcher icon at the native macOS sizes.
icons="$stage/Niezbednik.iconset"
mkdir "$icons"
for n in 16 32 128 256 512; do
    sips -z "$n" "$n" "$root/android/res/mipmap-nodpi/ic_launcher.png" \
        --out "$icons/icon_${n}x${n}.png" >/dev/null
done
for n in 16 128 256; do
    cp "$icons/icon_$((n*2))x$((n*2)).png" "$icons/icon_${n}x${n}@2x.png"
done
sips -z 64 64 "$root/android/res/mipmap-nodpi/ic_launcher.png" \
    --out "$icons/icon_32x32@2x.png" >/dev/null
mkdir -p "$app/Contents/Resources"
iconutil -c icns "$icons" -o "$app/Contents/Resources/Niezbednik.icns"
set_plist_string CFBundleIconFile Niezbednik.icns

"$qt/bin/macdeployqt" "$app" "-qmldir=$root/qml" -codesign=- -verbose=1
for module in QtQuick/Controls QtQuick/Controls/Basic QtQuick/Layouts; do
    [[ -f "$app/Contents/Resources/qml/$module/qmldir" ]] ||
        fail "W pakiecie brakuje modułu QML: $module"
done
for binary in MacOS/niezbednik Frameworks/QtCore.framework/Versions/A/QtCore \
        Frameworks/QtQuick.framework/Versions/A/QtQuick PlugIns/platforms/libqcocoa.dylib \
        PlugIns/imageformats/libqwebp.dylib; do
    lipo "$app/Contents/$binary" -verify_arch arm64 x86_64 ||
        fail "W pakiecie brakuje pliku lub jednej z architektur: $binary"
done
codesign --verify --deep --strict --verbose=2 "$app"
file="Niezbednik-$version-macOS-$mode-$(date -u +%Y%m%d-%H%M%S).zip"
ditto -c -k --sequesterRsrc --keepParent "$app" "$stage/$file"
unzip -tq "$stage/$file"
mv "$stage/$file" "$dest/$file"
printf '\nPaczka dla testerów: %s\n' "$dest/$file"
shasum -a 256 "$dest/$file"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    printf 'package=out/macos/%s\n' "$file" >> "$GITHUB_OUTPUT"
fi
