# Niezbędnik Harcerski · 0.2.0

Qt Quick, C++20 i REST API Strapi 5.36.1. Komputer pobiera treść i obrazy podczas budowania. Aplikacja pracuje później offline. Domyślna konfiguracja zawiera tylko opublikowane wpisy, również przy zwykłym budowaniu w trybie Debug. Wersja 0.2.0 dodaje opcjonalny podgląd redakcyjny.

## Wersja dla testerów macOS

[Instrukcja budowania na Macu i z Linuksa przez GitHub Actions](MACOS.md) obejmuje wersję ze szkicami i wydanie z opublikowaną treścią. Skrypt `bash tools/macos.sh` buduje na Macu aplikację dla Apple Silicon oraz Intela i pakuje ją z bibliotekami Qt. Gotowe archiwum znajdziesz w `out/macos/`.

## Podgląd szkiców z hpsgrupa.pl

Zapisz szkic w Strapi. W katalogu projektu uruchom poniższe polecenia lub w Qt Creator zaznacz **HPS_PREVIEW_DRAFTS** w konfiguracji **Debug** i odznacz **HPS_USE_SNAPSHOT**.

```sh
cmake -S . -B build-preview -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DHPS_PREVIEW_DRAFTS=ON -DHPS_USE_SNAPSHOT=OFF
cmake --build build-preview
./build-preview/niezbednik
```

W górnej części okna zobaczysz pasek **Podgląd redakcyjny**. Na ekranie startowym przycisk **Szkice** otwiera listę nowych i zmienionych pozycji, również artykułów bez kategorii. Jeśli lista jest pusta, przycisk znika. Możesz też przejść po kafelkach z etykietą **Zawiera szkice**. Oznaczenie **Szkic** wskazuje wpis bez wersji opublikowanej, a **Zmiany** wskazuje nieopublikowaną edycję znanego wpisu. Po otwarciu status pozostaje widoczny nad tytułem.

Po każdej zmianie zapisz ją w Strapi, wykonaj ponownie `cmake --build build-preview` i uruchom nową wersję. Na Androidzie przebuduj i zainstaluj APK. Zainstalowana aplikacja nie odświeża treści przez sieć. [Szczegóły działania eksportera](docs/strapi.md#podgląd-redakcyjny) opisują również opcjonalny token.

**Pakiet podglądowy zawiera szkice i obrazy.** Udostępniaj go tylko redaktorom. Do wydania publicznego użyj oddzielnego katalogu z domyślnymi opcjami.

```sh
cmake -S . -B build-release -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DHPS_PREVIEW_DRAFTS=OFF -DHPS_USE_SNAPSHOT=OFF
cmake --build build-release
```

W generatorach jednokonfiguracyjnych próba włączenia szkiców poza Debug zatrzymuje konfigurację. W generatorach wielokonfiguracyjnych tylko `--config Debug` przekazuje eksporterowi opcję podglądu. Konfiguracje mają osobne katalogi zasobów. Migawki i podgląd wzajemnie się wykluczają.

## Przykładowa edycja dołączona do źródeł

Migawka z 21 grudnia 2026 w katalogu `snapshot/` zawiera wyłącznie opublikowane treści. Włącz tryb samolotowy przed uruchomieniem. Wybierz **Historia → Postacie → Robert Baden-Powell**, a potem wróć do Historii i otwórz artykuł o Harcerstwie Związku Narodowego Polskiego. W każdej z trzech kart jest zdjęcie z podpisem. W **Pomysły na zbiórki → Harcerska geoskrytka** sprawdzisz mieszane bloki. W **Cytatach** wybierz „Losuj cytat” lub nazwisko autora.

<p>
<img src="docs/screens/home.png" alt="Strona główna" width="220">
<img src="docs/screens/article.png" alt="Artykuł z kartami" width="220">
<img src="docs/screens/quotes.png" alt="Cytaty" width="220">
</p>

Zrzuty pochodzą z działającej aplikacji na Linuksie w oknie o wymiarach telefonu. Więcej przykładów jest w [docs/screens](docs/screens). [Instrukcja dla redaktora i opis API](docs/strapi.md) obejmują też pola potrzebne do zmiany kolejności.

## Linux i Emacs

Wymagane są Qt 6.9 lub nowsze z modułami Quick, Quick Controls 2, SVG i obsługą JPEG oraz WebP (Qt Image Formats), kompilator C++20, CMake od 3.22 oraz Python od 3.10. Przykłady używają Ninja. Eksporter korzysta tylko z biblioteki standardowej Pythona. Wersja sprawdzona przy budowaniu projektu to Qt 6.12.1.

Na Arch Linux pakiety deweloperskie i narzędzia można zainstalować poleceniem

```sh
sudo pacman -S --needed base-devel cmake ninja python qt6-base qt6-declarative qt6-svg qt6-imageformats
```

Po rozpakowaniu przejdź do katalogu `niezbednik`. Pierwszy wariant pobiera aktualne dane z [hpsgrupa.pl](https://hpsgrupa.pl) przy każdym budowaniu aplikacji.

```sh
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build build
./build/niezbednik
```

Jeżeli używasz osobnej instalacji Qt, zastąp początkowe `cmake -S` przez `"$HOME/Qt/6.12.1/gcc_64/bin/qt-cmake" -S`. W Emacsie wystarczy polecenie `M-x compile` z `cmake --build build`. Dla clangd projekt generuje `build/compile_commands.json`.

**Szybkie iteracje bez serwera** · W tym wariancie kompilacja nie łączy się ze Strapi. Wykorzystuje katalog `snapshot/` z dołączonym eksportem demonstracyjnym.

```sh
cmake -S . -B build-demo -G Ninja -DHPS_USE_SNAPSHOT=ON
cmake --build build-demo
./build-demo/niezbednik
```

Opcje CMake pozostają w pamięci konfiguracji danego katalogu. Możesz wrócić do bieżących treści przez `cmake -S . -B build-demo -DHPS_USE_SNAPSHOT=OFF` i ponowne zbudowanie. W trybie domyślnym błąd pobierania zatrzymuje budowanie, więc nie wydasz przez przypadek nieaktualnej kopii.

## Android ARM64

Pakiet `pl.hpsgrupa.niezbednik` ma minimum API 29 (Android 10) i target API 36 (Android 16). Orientacja jest swobodna. Karty można zmieniać przesunięciem na Androidzie i przyciskami na obu platformach. W szerokim oknie pojawia się pasek zakładek. Na komputerze do cofania służą również Esc i Alt+←.

Sprawdzony zestaw narzędzi obejmuje Qt 6.12.1 dla hosta i Android ARM64, JDK 21, NDK r30, platformę SDK 36, Build Tools 36.0.0 i platform-tools. Ustaw ścieżki zgodnie ze swoją instalacją. W obu wariantach kompilacji pierwsze uruchomienie Gradle może wymagać pobrania zależności. Telefon nie potrzebuje dostępu do sieci.

```sh
export QT_HOST_PATH="$HOME/Qt/6.12.1/gcc_64"
export QT_ANDROID="$HOME/Qt/6.12.1/android_arm64_v8a"
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_NDK_ROOT="$ANDROID_HOME/ndk/30.0.16248370"
export JAVA_HOME="/usr/lib/jvm/java-21-openjdk"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$PATH"

"$QT_ANDROID/bin/qt-cmake" -S . -B build-android -G Ninja \
  -DQT_HOST_PATH="$QT_HOST_PATH" -DCMAKE_BUILD_TYPE=Debug \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29
cmake --build build-android --target apk
adb install -r build-android/android-build/niezbednik.apk
```

Aby budować z dołączonej kopii, dodaj `-DHPS_USE_SNAPSHOT=ON` do konfiguracji. W przypadku innego układu katalogów znajdź APK poleceniem `find build-android -name '*.apk'`. Manifest w `android/` celowo pomija automatyczne dodawanie uprawnień Qt. Gotową paczkę można sprawdzić poleceniem

```sh
"$ANDROID_HOME/build-tools/36.0.0/aapt" dump badging build-android/android-build/niezbednik.apk
```

### Android z podglądem

Po ustawieniu zmiennych z poprzedniego przykładu wykonaj

```sh
"$QT_ANDROID/bin/qt-cmake" -S . -B build-android-preview -G Ninja \
  -DQT_HOST_PATH="$QT_HOST_PATH" -DCMAKE_BUILD_TYPE=Debug \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29 \
  -DHPS_PREVIEW_DRAFTS=ON -DHPS_USE_SNAPSHOT=OFF
cmake --build build-android-preview --target apk
adb install -r build-android-preview/android-build/niezbednik.apk
```

Wersja **Niezbędnik – szkice** ma osobny identyfikator `pl.hpsgrupa.niezbednik.preview`, więc może działać obok zwykłej aplikacji. Gotowy pakiet ma podpis debug. Lokalny klucz debug będzie inny. W razie konfliktu podpisów przy przejściu na własną kompilację wystarczy odinstalować sam podgląd. Archiwum źródeł nie zawiera kluczy podpisujących.

## Testy i granice weryfikacji

```sh
cmake -S . -B build-tests -G Ninja -DHPS_USE_SNAPSHOT=ON -DHPS_TESTS=ON
cmake --build build-tests
ctest --test-dir build-tests --output-on-failure
cmake --build build-tests --target niezbednik_qmllint
```

Test C++ steruje rzeczywistym oknem Qt przez Qt Test. Przy migawce sprawdza stałą trasę. W podglądzie sprawdza pasek, listę oraz pierwszą dostępną pozycję. Aby uruchomić go z danymi serwera, dodaj `-DHPS_TESTS=ON` do konfiguracji podglądu na komputerze, przebuduj i wykonaj `ctest --test-dir build-preview --output-on-failure`. Testy Pythona używają danych przykładowych i działają bez sieci. Uruchom je przez `python3 -B -m unittest discover -s tests -v`.

Na Linuksie sprawdzono renderowanie obrazów, zmianę rozmiaru okna z 390 × 844 na 844 × 390, przejścia między stronami, powrót, zmianę kart i losowanie. Sprawdzono kompilację i podpis APK, manifest, ABI oraz obecność katalogu i wszystkich obrazów w bibliotece ARM64. Testów na urządzeniu ani w emulatorze Androida nie wykonano. Szczególnie warto sprawdzić systemowe cofanie, paski systemowe w obu orientacjach i przewijanie kart gestem.

## Mapa kodu

| Plik | Odpowiedzialność |
|---|---|
| `tools/strapi.py` | REST, paginacja, relacje, cytaty, pobieranie plików |
| `tools/preview.py` | Porównanie wersji Strapi, oznaczenia, lista pozycji redakcyjnych |
| `qml/DraftBadge.qml` | Etykiety szkiców, zmian i zawierających je działów |
| `tools/blocks.py` | Zamiana komponentów, HTML i Strapi Blocks na bloki interfejsu |
| `tools/export.py` | Weryfikacja edycji i uruchomienie Qt Resource Compiler |
| `src/main.cpp` | Wczytanie katalogu z zasobów i start QML |
| `src/Pictures.cpp` | Dekodowanie lokalnych obrazów, kontrast SVG i rogi |
| `qml/Main.qml`, `Home.qml`, `Folder.qml` | Nawigacja, kafelki, listy i losowanie |
| `qml/Article.qml`, `BlockView.qml` | Karty, widok przewijany i wybór rodzaju bloku |
| `qml/Theme.qml` | Kolory, typografia i wymiary |

## Pochodzenie i licencja

To oddzielny szkielet Qt 6. Kod demonstratora udostępniono na GPL-2.0-or-later, tekst GPL v2 jest w [LICENSE](LICENSE). Ikona startowa pochodzi z [projektu HPS](https://github.com/Michasze/niezbednik-harcerski/blob/406820f93967e5d19d747b5709aaaef0891cbc29/icon.png). Szablon manifestu pochodzi z Qt 6.12.1 i został dostosowany do wersji offline. Teksty, cytaty, ilustracje i zdjęcia z CMS oraz przedstawiające je zrzuty pozostają w gestii właściwych autorów. Przed publicznym udostępnieniem źródeł ustal zakres zgód na materiały w `snapshot/` i `docs/screens/`.

Dokumentacja narzędzi znajduje się w [Qt for Android](https://doc.qt.io/qt-6/android-getting-started.html) oraz [Supported Platforms](https://doc.qt.io/qt-6/supported-platforms.html).
